& {
    param([switch]$TestOnly)
    $ErrorActionPreference = 'Stop'
    $PSNativeCommandUseErrorActionPreference = $false

    $base = Join-Path $env:LOCALAPPDATA 'SentinelX'
    $py = Join-Path $base '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $py -PathType Leaf)) {
        throw 'SentinelX Python not found'
    }

    $patch = @'
import sys, pathlib, ntpath, copy, logging, yaml
from dataclasses import fields
from sentinelx_core.policy import Policy, read_config_text
logging.disable(logging.CRITICAL)

class Reject(Exception): pass
class Unique(yaml.SafeLoader): pass
def mapping(loader, node):
    loader.flatten_mapping(node)
    out = {}
    for k, v in node.value:
        key = loader.construct_object(k)
        if key in out:
            raise Reject("DUPLICATE_YAML_KEY line=%d" % (k.start_mark.line+1))
        out[key] = loader.construct_object(v)
    return out
Unique.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, mapping)

def norm(p):
    return ntpath.normcase(ntpath.normpath(p))
def parse(text):
    obj = yaml.load(text, Loader=Unique)
    if obj is None: obj = {}
    if not isinstance(obj, dict): raise Reject("CONFIG_NOT_MAPPING")
    return obj

def load(p):
    return parse(read_config_text(p))

def read_original(p, root):
    import re
    text = read_config_text(p)
    try:
        return parse(text), False
    except yaml.MarkedYAMLError as e:
        mark = e.problem_mark
        problem = e.problem or ""
        escape_error = (
            "unknown escape character" in problem
            or ("escape sequence" in problem and "hexadecimal" in problem)
        )
        print("YAML_PARSE_PHASE=ORIGINAL")
        if not mark or not escape_error:
            print("AUTO_REPAIR_NOT_APPLICABLE")
            raise
        lines = text.splitlines(keepends=True)
        idx = mark.line
        if idx >= len(lines):
            raise
        line = lines[idx]
        # Only a single complete sequence entry under the top-level file_ops block.
        # No other values, tokens, paths, or YAML syntax are rewritten.
        preceding = [x for x in lines[:idx] if re.match(r"^[A-Za-z_][A-Za-z_0-9]*\s*:", x)]
        if not preceding or not re.match(r"^file_ops\s*:\s*(?:#.*)?$", preceding[-1].rstrip("\r\n")):
            print("AUTO_REPAIR_OUTSIDE_FILE_OPS")
            raise
        m = re.fullmatch(r'([ \t]+-[ \t]+(?:path:[ \t]+)?)"([^"\r\n]+)"([ \t]*(?:#[^\r\n]*)?)(\r?\n)?', line)
        if not m or "\\" not in m.group(2) or norm(m.group(2)) != norm(root):
            print("AUTO_REPAIR_NOT_EXACT_TARGET_ENTRY")
            raise
        lines[idx] = m.group(1) + "'" + m.group(2).replace("'", "''") + "'" + m.group(3) + (m.group(4) or "")
        corrected = "".join(lines)
        # Reparse entire document before any writes; other malformed syntax fails closed.
        obj = parse(corrected)
        print("EXACT_TARGET_PATH_QUOTING_REPAIRED_IN_MEMORY line=%d" % (idx+1))
        return obj, True
def patch(cfg, root):
    old = Policy.from_dict(cfg)
    updated = copy.deepcopy(cfg)
    ops = updated.get("file_ops")
    if ops is None: ops = {}
    if not isinstance(ops, dict): raise Reject("FILE_OPS_NOT_MAPPING")
    ops = dict(ops)
    updated["file_ops"] = ops
    paths = ops.get("paths")
    legacy = ops.get("allowed_read_paths")
    if paths is not None and not isinstance(paths,list):
        raise Reject("PATHS_NOT_LIST")
    if legacy is not None and not isinstance(legacy,list):
        raise Reject("LEGACY_NOT_LIST")
    matches = [x for x in old.file_ops_paths if norm(x.path)==norm(root)]
    if len(matches)>1 or any(x.access!="r" for x in matches):
        raise Reject("TARGET_ACCESS_CONFLICT")
    if not matches:
        if paths:
            paths = list(paths)
        else:
            paths = [{"path":x.path,"access":x.access} for x in old.file_ops_paths]
        paths.append({"path":root,"access":"r"})
        ops["paths"] = paths
    else:
        updated = cfg
    new = Policy.from_dict(updated)
    want = [(x.path,x.access) for x in old.file_ops_paths]
    if not matches: want.append((root,"r"))
    if [(x.path,x.access) for x in new.file_ops_paths] != want:
        raise Reject("EXISTING_PATH_POLICY_CHANGED")
    for field in fields(Policy):
        if field.name!="file_ops_paths" and getattr(old,field.name)!=getattr(new,field.name):
            raise Reject("OTHER_POLICY_CHANGED")
    if new.resolve_path(root) is None or new.resolve_path(root,need_write=True) is not None:
        raise Reject("READONLY_EFFECTIVE_CHECK_FAILED")
    return updated
def prepare(cfg_path, root, candidate):
    cfg, repaired = read_original(cfg_path, root)
    updated = patch(cfg, root)
    if updated==cfg and not repaired:
        print("ALREADY_CONFIGURED")
        return
    rendered = yaml.safe_dump(updated, sort_keys=False, allow_unicode=True)
    with candidate.open("x",encoding="utf-8",newline="\n") as f: f.write(rendered)
    print("YAML_PARSE_PHASE=CANDIDATE")
    if load(candidate)!=updated:
        raise Reject("ROUNDTRIP_FAILED")
    patch(load(candidate),root)
    print("CANDIDATE_POLICY_PASS")

try:
    cfg, root, candidate = sys.argv[1:4]
    prepare(pathlib.Path(cfg), root, pathlib.Path(candidate))
except Reject as e:
    print("CONFIG_REJECTED "+str(e));sys.exit(2)
except yaml.MarkedYAMLError as e:
    m=e.problem_mark
    print("YAML_PARSE_ERROR line=%s column=%s" % (m.line+1,m.column+1) if m else "YAML_PARSE_ERROR")
    sys.exit(3)
except Exception as e:
    print("CONFIG_ERROR_TYPE="+type(e).__name__);sys.exit(4)
'@

    function Set-ReadRoot([string]$cfg, [string]$root) {
        $stamp = [Guid]::NewGuid().ToString('N')
        $candidate = "$cfg.candidate-$stamp"
        $backup = "$cfg.backup-$stamp"
        $before = (Get-FileHash -LiteralPath $cfg -Algorithm SHA256).Hash

        $result = $patch | & $py - $cfg $root $candidate
        $rc = $LASTEXITCODE
        $result | ForEach-Object { Write-Host $_ }

        if ($rc -ne 0) {
            if (Test-Path -LiteralPath $candidate) {
                Remove-Item -LiteralPath $candidate
            }
            return $rc
        }
        if ((Get-FileHash -LiteralPath $cfg -Algorithm SHA256).Hash -ne $before) {
            throw 'Concurrent config change detected; no replacement'
        }
        if (Test-Path -LiteralPath $candidate) {
            [IO.File]::Replace($candidate, $cfg, $backup)
            if ((Get-FileHash -LiteralPath $backup -Algorithm SHA256).Hash -ne $before) {
                throw 'Backup hash mismatch; inspect backup before restart'
            }
            Write-Host "BACKUP=$backup"
            Write-Host 'CONFIG_UPDATED'
        }
        return 0
    }

    if ($TestOnly) {
        $dir = Join-Path $env:TEMP ('bookqa-sx-r03-'+[Guid]::NewGuid().ToString('N'))
        New-Item -ItemType Directory -Path $dir | Out-Null
        $root = Join-Path $dir 'evidence'
        New-Item -ItemType Directory -Path $root | Out-Null
        $fixtures = @(
            @{Name='null_ops';Text='file_ops: null';RC=0},
            @{Name='null_paths';Text='file_ops: {paths: null}';RC=0},
            @{Name='empty';Text='file_ops: {}';RC=0},
            @{Name='bare';Text='file_ops: {paths: [C:/fixture-other]}';RC=0},
            @{Name='missing_access';Text='file_ops: {paths: [{path: C:/fixture-other}]}';RC=0},
            @{Name='legacy';Text='file_ops: {allowed_read_paths: [C:/fixture-other]}';RC=0},
            @{Name='legacy_empty';Text='file_ops: {paths: [], allowed_read_paths: [C:/fixture-other]}';RC=0},
            @{Name='both';Text='file_ops: {paths: [C:/fixture-other], allowed_read_paths: [C:/ignored]}';RC=0},
            @{Name='duplicate';Text=('file_ops: {}'+[char]10+'file_ops: {}');RC=2},
            @{Name='invalid';Text='file_ops: [';RC=3},
            @{Name='wrong_shape';Text='file_ops: {paths: invalid}';RC=2},
            @{Name='rw';Text="file_ops: {paths: [{path: '$root', access: rw}]}";RC=2},
            @{Name='ancestor_rw';Text="file_ops: {paths: [{path: '$dir', access: rw}]}";RC=2},
            @{Name='target_bad_doublequote';Text=('file_ops:'+[char]10+'  paths:'+[char]10+'    - path: "'+$root+'"'+[char]10+'      access: r');RC=0},
            @{Name='target_bad_bare';Text=('file_ops:'+[char]10+'  paths:'+[char]10+'    - "'+$root+'"');RC=0},
            @{Name='unrelated_bad_path';Text=('file_ops:'+[char]10+'  paths:'+[char]10+'    - path: "'+$dir+'"');RC=3},
            @{Name='outside_file_ops';Text=('locations:'+[char]10+'  paths:'+[char]10+'    - path: "'+$root+'"');RC=3},
            @{Name='target_bad_and_other';Text=('file_ops:'+[char]10+'  paths:'+[char]10+'    - path: "'+$root+'"'+[char]10+'      access: r'+[char]10+'services: [');RC=3},
            @{Name='target_bad_rw';Text=('file_ops:'+[char]10+'  paths:'+[char]10+'    - path: "'+$root+'"'+[char]10+'      access: rw');RC=2}
        )
        foreach ($x in $fixtures) {
            $cfg = Join-Path $dir ($x.Name+'.yaml')
            [IO.File]::WriteAllText($cfg,$x.Text,(New-Object Text.UTF8Encoding($false)))
            $before = (Get-FileHash -LiteralPath $cfg).Hash
            $rc = Set-ReadRoot $cfg $root
            if ($rc -ne $x.RC) { throw "FIXTURE_FAIL=$($x.Name)" }
            if ($rc -eq 0) {
                $after = (Get-FileHash -LiteralPath $cfg).Hash
                if ((Set-ReadRoot $cfg $root) -ne 0) { throw 'Idempotence failed' }
                if ((Get-FileHash -LiteralPath $cfg).Hash -ne $after) { throw 'Idempotence hash failed' }
            } elseif ((Get-FileHash -LiteralPath $cfg).Hash -ne $before) {
                throw 'Rejected original changed'
            }
            Write-Host "FIXTURE_PASS=$($x.Name)"
        }
        Write-Host "FIXTURES_PASS=$($fixtures.Count)/$($fixtures.Count)"
        Write-Host 'TEST_ONLY_NO_ACTIVE_CONFIG_OR_TASK_CHANGE'
        return
    }

    $cfg = Join-Path $base 'config.yaml'
    $root = Join-Path $env:LOCALAPPDATA 'BookWSL2OwnerEvidence'
    if (-not (Test-Path -LiteralPath $cfg -PathType Leaf)) {
        throw 'Active config.yaml not found'
    }
    $task = Get-ScheduledTask -TaskName 'SentinelX' -TaskPath '\'
    $matched = @($task.Actions | Where-Object {
        $_.Arguments -and
        $_.Arguments.IndexOf($cfg,[StringComparison]::OrdinalIgnoreCase) -ge 0
    })
    if ($matched.Count -ne 1) { throw 'Scheduled Task config mismatch' }

    if (-not (Test-Path -LiteralPath $root)) {
        New-Item -ItemType Directory -Path $root | Out-Null
    }
    $item = Get-Item -LiteralPath $root
    if (-not $item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'Evidence root is not a regular directory'
    }
    $rc = Set-ReadRoot $cfg $root
    if ($rc -ne 0) { throw "CONFIG_VALIDATION_FAILED_RC=$rc; original unchanged" }

    if ($task.State -eq 'Running') {
        Stop-ScheduledTask -TaskName 'SentinelX' -TaskPath '\'
    }
    for ($i=0; $i -lt 20; $i++) {
        $state = (Get-ScheduledTask -TaskName 'SentinelX' -TaskPath '\').State
        if ($state -ne 'Running') { break }
        Start-Sleep -Milliseconds 500
    }
    if ($state -eq 'Running') { throw 'Task did not stop; backup retained' }

    Start-ScheduledTask -TaskName 'SentinelX' -TaskPath '\'
    Start-Sleep -Seconds 5
    $state = (Get-ScheduledTask -TaskName 'SentinelX' -TaskPath '\').State
    Write-Host "TASK_STATE=$state"
    if ($state -ne 'Running') { throw 'Task restart failed; backup retained' }
    Write-Host 'OWNER_READONLY_SETUP_R03_COMPLETE'
    Write-Host 'HUB_POLICY_RECHECK_REQUIRED'
}
