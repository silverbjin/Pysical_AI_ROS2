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
    expected_upload = r"C:\Users\Public\Documents\ESTsoft\CreatorTemp\sentinelx-uploads"
    expected_config = str(p.parent / "config.yaml")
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
        if not mark:
            raise
        lines = text.splitlines(keepends=True)
        idx = mark.line
        if idx >= len(lines):
            raise
        line = lines[idx]
        tops = [
            (i, re.match(r"^([A-Za-z_][A-Za-z_0-9]*)\s*:", x))
            for i, x in enumerate(lines[:idx+1])
        ]
        top = next((m.group(1) for _,m in reversed(tops) if m), "UNKNOWN")
        # Only known schema names are printed; never echo raw config values.
        known = {"agent","exec","allowed_commands","services","locations","playbooks",
                 "hub_url","upload_base","log","security","file_ops","local_apis",
                 "disabled_ops","exec_strict","exec_mode"}
        print("YAML_TOP_LEVEL_KEY="+(top if top in known else "OTHER"))
        print("YAML_ERROR_KIND="+("INVALID_ESCAPE" if escape_error else "OTHER_SYNTAX"))
        if not escape_error:
            raise
        seq = re.fullmatch(r'([ \t]+-[ \t]+(?:path:[ \t]+)?)"([^"\r\n]+)"([ \t]*(?:#[^\r\n]*)?)(\r?\n)?', line)
        scalar = re.fullmatch(r'((?:upload_base|[ \t]+path):[ \t]+)"([^"\r\n]+)"([ \t]*(?:#[^\r\n]*)?)(\r?\n)?', line)
        m = seq or scalar
        if not m or "\\" not in m.group(2):
            print("AUTO_REPAIR_NOT_STANDALONE_PATH")
            raise
        raw = m.group(2)
        # The only repairs admitted: the requested evidence root and the two
        # exact paths already independently advertised by this active agent.
        if top=="file_ops" and seq and norm(raw)==norm(root):
            kind="EVIDENCE_ROOT"
        elif top=="upload_base" and scalar and scalar.group(1).startswith("upload_base:") and norm(raw)==norm(expected_upload):
            kind="ADVERTISED_UPLOAD_BASE"
        elif top=="locations" and scalar and norm(raw)==norm(expected_config):
            kind="ADVERTISED_CONFIG_LOCATION"
        else:
            print("AUTO_REPAIR_UNVERIFIED_VALUE_OR_FIELD")
            raise
        lines[idx] = m.group(1) + "'" + raw.replace("'", "''") + "'" + m.group(3) + (m.group(4) or "")
        obj = parse("".join(lines))
        # Confirm the value landed at precisely the intended schema location.
        if kind=="ADVERTISED_UPLOAD_BASE":
            if obj.get("upload_base")!=raw: raise Reject("REPAIR_SCHEMA_MISMATCH")
        elif kind=="ADVERTISED_CONFIG_LOCATION":
            if (obj.get("locations") or {}).get("config",{}).get("path")!=raw:
                raise Reject("REPAIR_SCHEMA_MISMATCH")
        else:
            policy = Policy.from_dict(obj)
            if not any(norm(x.path)==norm(root) for x in policy.file_ops_paths):
                raise Reject("REPAIR_SCHEMA_MISMATCH")
        print("EXACT_PATH_QUOTING_REPAIRED_IN_MEMORY kind=%s line=%d" % (kind,idx+1))
        return obj, True

def check_live_baseline(cfg, root):
    # Current independently observed capabilities for this specific owner PC.
    # Do not revive old commands/services or unrelated roots when repairing
    # an invalid on-disk config that the agent may have ignored.
    policy = Policy.from_dict(cfg)
    if (policy.allowed_commands or policy.services or policy.playbooks
        or policy.local_apis or policy.disabled_ops or policy.exec_strict
        or policy.effective_exec_mode!="allowlist" or policy.trusted_fetch_hosts
        or policy.exec_timeout_default!=60 or policy.exec_timeout_max!=600
        or policy.file_url_timeout_seconds!=15
        or policy.file_ops_max_read_bytes!=65536
        or policy.file_ops_max_list_entries!=1000
        or policy.file_ops_max_search_results!=200):
        raise Reject("LIVE_POLICY_MISMATCH_REVIEW_REQUIRED")
    if any(norm(x.path)!=norm(root) or x.access!="r" for x in policy.file_ops_paths):
        raise Reject("LIVE_PATH_POLICY_MISMATCH_REVIEW_REQUIRED")
    want = r"C:\Users\Public\Documents\ESTsoft\CreatorTemp\sentinelx-uploads"
    if norm(str(policy.upload_base))!=norm(want):
        raise Reject("LIVE_UPLOAD_BASE_MISMATCH_REVIEW_REQUIRED")
    print("LIVE_BASELINE_SCOPE_PASS")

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
def prepare(cfg_path, root, candidate, live):
    cfg, repaired = read_original(cfg_path, root)
    if live: check_live_baseline(cfg, root)
    updated = patch(cfg, root)
    if live: check_live_baseline(updated, root)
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
    prepare(pathlib.Path(cfg), root, pathlib.Path(candidate), len(sys.argv)>4 and sys.argv[4]=='live')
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

        $mode = if ($TestOnly) { 'fixture' } else { 'live' }
        $result = $patch | & $py - $cfg $root $candidate $mode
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
        $dir = Join-Path $env:TEMP ('bookqa-sx-r04-'+[Guid]::NewGuid().ToString('N'))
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
            @{Name='target_bad_rw';Text=('file_ops:'+[char]10+'  paths:'+[char]10+'    - path: "'+$root+'"'+[char]10+'      access: rw');RC=2},
            @{Name='upload_exact';Text='upload_base: "C:\Users\Public\Documents\ESTsoft\CreatorTemp\sentinelx-uploads"';RC=0},
            @{Name='upload_unknown';Text='upload_base: "C:\Unknown\folder"';RC=3},
            @{Name='command_escape';Text='allowed_commands: ["C:\Windows\System32\wsl.exe"]';RC=3},
            @{Name='nested_wrong_location';Text=('locations:'+[char]10+'  other:'+[char]10+'    path: "'+(Join-Path $dir 'config.yaml')+'"');RC=2},
            @{Name='config_location_exact';Text=('locations:'+[char]10+'  config:'+[char]10+'    path: "'+(Join-Path $dir 'config.yaml')+'"');RC=0}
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
        $liveCases = @(
            @{Name='live_valid';Extra='';RC=0},
            @{Name='live_old_commands';Extra='allowed_commands: [whoami]';RC=2},
            @{Name='live_old_root';Extra='file_ops: {paths: [C:/other]}';RC=2},
            @{Name='live_old_service';Extra='services: {example: {actions: [status]}}';RC=2}
        )
        foreach ($x in $liveCases) {
            $cfg = Join-Path $dir ($x.Name+'.yaml')
            $candidate = "$cfg.candidate"
            $body = 'upload_base: ''C:\Users\Public\Documents\ESTsoft\CreatorTemp\sentinelx-uploads''' + [char]10 + $x.Extra
            [IO.File]::WriteAllText($cfg,$body,(New-Object Text.UTF8Encoding($false)))
            $before = (Get-FileHash -LiteralPath $cfg).Hash
            $patch | & $py - $cfg $root $candidate live
            if ($LASTEXITCODE -ne $x.RC -or (Get-FileHash -LiteralPath $cfg).Hash -ne $before) { throw "LIVE_FIXTURE_FAIL=$($x.Name)" }
            Write-Host "LIVE_FIXTURE_PASS=$($x.Name)"
        }
        Write-Host "LIVE_FIXTURES_PASS=$($liveCases.Count)/$($liveCases.Count)"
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
    Write-Host 'OWNER_READONLY_SETUP_R04_COMPLETE'
    Write-Host 'HUB_POLICY_RECHECK_REQUIRED'
}
