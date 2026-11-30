"""Ch15 fixed, non-mutating remote QA inventory; never a release receipt.

Install only in an operator-controlled directory, not an agent-writable path.
No arbitrary shell, command, output path, source download or service changes.
"""
import argparse
import hashlib
import json
import locale
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import uuid
import zipfile

DISTRO = "Ubuntu-24.04"
IMAGE = "ros@sha256:5147d3ae250ce754afd399f6bfec15b33dd4e473ca357e30432a3182031bfad6"
CANDIDATE_PIN = "0816a5d116063fd0816c3de50d3a00a4fe0043cb"
CANDIDATE_SHA256 = "6f4eb849209178be00ace6e0958a80b8d5fae6ebd08d35bd56c186bfdeb89cda"
UNIT = "/usr/lib/systemd/system/systemd-timesyncd.service"
DROP = UNIT + ".d/wsl.conf"
MAX_OUTPUT = 1024 * 1024
BUNDLE_MANIFEST_SHA256 = "631dc66d8a72446bdeabb8035d5436cd5f168d7f2c53ebca309b27e906b53213"
VENDOR_HASHES = ("f7e5b08e61f52c3fd8fc9d3f96668cc12109499a3e4eb74f0e91cf068e7e063a", "39adb1108fa7eb579fde48980ec5af63e20d9a41290b5909cf70d370007e75a6")

def decode_output(data):
    if not data:
        return ""
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16", errors="replace")
    if len(data) % 2 == 0 and data.count(b"\x00") > len(data) / 5:
        return data.decode("utf-16-le", errors="replace")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode(locale.getpreferredencoding(False), errors="replace")

def run_fixed(argv, timeout):
    """Internal helper; no argv is accepted from CLI or remote request data."""
    start = time.perf_counter_ns()
    try:
        p = subprocess.run(argv, shell=False, capture_output=True, timeout=timeout,
                           stdin=subprocess.DEVNULL)
        out, err = p.stdout, p.stderr
        rc, timed_out = p.returncode, False
    except subprocess.TimeoutExpired as exc:
        out, err = exc.stdout or b"", exc.stderr or b""
        rc, timed_out = None, True
    except OSError as exc:
        out, err = b"", str(exc).encode("utf-8", errors="replace")
        rc, timed_out = None, False
    truncated = len(out) > MAX_OUTPUT or len(err) > MAX_OUTPUT
    return {"returncode": rc, "timed_out": timed_out, "truncated": truncated,
            "stdout": decode_output(out[:MAX_OUTPUT]), "stderr": decode_output(err[:MAX_OUTPUT]),
            "duration_ns": time.perf_counter_ns() - start}

def inventory_commands(wsl, ps, pwsh):
    def w(*args):
        return [wsl, "-d", DISTRO, "--exec", *args]
    def p(exe, script):
        return [exe, "-NoProfile", "-NonInteractive", "-Command", script]
    return {
        "windows_locale": p(ps, "(Get-Culture).Name"),
        "powershell_version": p(pwsh, "$PSVersionTable.PSVersion.ToString()"),
        "wsl_version": [wsl, "--version"],
        "wsl_list": [wsl, "--list", "--verbose"],
        "normal_id": w("/usr/bin/id"),
        "root_id": [wsl, "-d", DISTRO, "-u", "root", "--exec", "/usr/bin/id"],
        "kernel": w("/usr/bin/uname", "-r"),
        "pid1": w("/usr/bin/ps", "-p", "1", "-o", "comm="),
        "ubuntu": w("/usr/bin/lsb_release", "-ds"),
        "service": w("/usr/bin/systemctl", "show", "systemd-timesyncd.service", "--no-pager",
                     "-p", "LoadState", "-p", "ActiveState", "-p", "SubState",
                     "-p", "UnitFileState", "-p", "FragmentPath", "-p", "DropInPaths",
                     "-p", "NeedDaemonReload"),
        "packages": w("/usr/bin/dpkg-query", "-W", "systemd-timesyncd", "wsl-setup"),
        # Composite query: main dispatches collect_package_owners for all fixed aliases.
        "package_owners": w("/usr/bin/env", "LC_ALL=C", "/usr/bin/dpkg-query", "-S", UNIT),
        "package_verify": w("/usr/bin/dpkg", "-V", "systemd-timesyncd", "wsl-setup"),
        "unit_hashes": w("/usr/bin/sha256sum", UNIT, DROP),
        "unit_stat": w("/usr/bin/stat", "-c", "%a %u %g %F %n", UNIT, DROP),
        "install_links": w("/usr/bin/find", "/etc/systemd/system", "-type", "l", "-lname", "*systemd-timesyncd.service", "-printf", "%p -> %l\n"),
        "runtime_links": w("/usr/bin/find", "/run/systemd/system", "-type", "l", "-lname", "*systemd-timesyncd.service", "-printf", "%p -> %l\n"),
        "guest_time": w("/usr/bin/timedatectl", "status"),
        "docker_version": w("/usr/bin/docker", "version"),
        "docker_running": w("/usr/bin/docker", "ps", "-q"),
        "ros_image": w("/usr/bin/docker", "image", "inspect", "--format", "{{.Id}}", IMAGE),
        "windows_time": p(ps, "& (Join-Path $env:SystemRoot 'System32\\w32tm.exe') /query /status; exit $LASTEXITCODE"),
    }


def owner_paths():
    return {
        UNIT: "systemd-timesyncd",
        UNIT.removeprefix("/usr"): "systemd-timesyncd",
        DROP: "wsl-setup",
        DROP.removeprefix("/usr"): "wsl-setup",
    }

def owner_provenance_valid(result):
    """Require at least one exact database owner for each effective file.

    A missing alias is normal under merged-/usr; a wrong/ambiguous owner,
    query error, timeout, truncation, or missing file owner is never normal.
    Preserve every original query result.
    """
    queries = result.get("alias_queries")
    paths = owner_paths()
    if not isinstance(queries, dict) or set(queries) != set(paths):
        return False
    matched = set()
    for path, expected in paths.items():
        q = queries[path]
        if not isinstance(q, dict) or q.get("timed_out") is not False or q.get("truncated") is not False:
            return False
        out, err = q.get("stdout"), q.get("stderr")
        if not isinstance(out, str) or not isinstance(err, str):
            return False
        rc = q.get("returncode")
        if rc == 1 and not out.strip() and err.strip() == "dpkg-query: no path found matching pattern " + path:
            continue
        if rc != 0 or err.strip():
            return False
        if out.strip() not in (expected + ": " + path, expected + ":amd64: " + path):
            return False
        matched.add(expected)
    return matched == {"systemd-timesyncd", "wsl-setup"}

def collect_package_owners(wsl):
    queries = {
        path: run_fixed([wsl, "-d", DISTRO, "--exec", "/usr/bin/env", "LC_ALL=C",
                         "/usr/bin/dpkg-query", "-S", path], 30)
        for path in owner_paths()
    }
    result = {
        "alias_queries": queries,
        "timed_out": any(q.get("timed_out") for q in queries.values()),
        "truncated": any(q.get("truncated") for q in queries.values()),
        "stdout": "".join(q.get("stdout", "") for q in queries.values()),
        "stderr": "".join(q.get("stderr", "") for q in queries.values()),
        "duration_ns": sum(q.get("duration_ns", 0) for q in queries.values()),
    }
    result["returncode"] = 0 if owner_provenance_valid(result) else 1
    return result


def verify_files(root, mapping):
    root = Path(root).resolve(strict=True)
    for name, expected in mapping.items():
        relative = Path(name)
        if relative.is_absolute() or ".." in relative.parts or not re.fullmatch(r"[0-9a-f]{64}", expected):
            raise ValueError("INVALID_MANIFEST_ENTRY")
        p = root / relative
        try:
            resolved = p.resolve(strict=True)
            resolved.relative_to(root)
            if resolved != p or not p.is_file() or p.is_symlink():
                raise ValueError("NON_CANONICAL_FILE")
            actual = hashlib.sha256(p.read_bytes()).hexdigest()
        except (OSError, ValueError) as exc:
            raise ValueError("MANIFEST_PATH: " + name) from exc
        if actual != expected:
            raise ValueError("HASH_MISMATCH: " + name)

def make_receipt(operation, results, runner_hash):
    errors = [k for k, v in results.items() if v.get("returncode") != 0 or v.get("timed_out") or v.get("truncated")]
    return {"schema": "ch15.remote-qa-inventory.v1", "scope": "OWNER_REMOTE_QA_DIAGNOSTIC_ONLY",
            "operation": operation, "candidate_pin": CANDIDATE_PIN, "candidate_sha256": CANDIDATE_SHA256,
            "runner_sha256": runner_hash, "capture_time_ns": time.time_ns(),
            "collection": "INCOMPLETE" if errors else "COLLECTED_REVIEW_REQUIRED",
            "failed_queries": errors, "results": results, "decision": "HOLD",
            "owner_environment_acceptance": False, "main_merge_authorized": False,
            "actual_lab_verified": False, "release_entrypoint_verified": False}

def write_evidence(root, receipt):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    path = root / uuid.uuid4().hex
    path.mkdir(exist_ok=False)
    receipt_bytes = (json.dumps(receipt, indent=2, ensure_ascii=True) + "\n").encode("utf-8")
    (path / "receipt.json").write_bytes(receipt_bytes)
    manifest = {"receipt.json": hashlib.sha256(receipt_bytes).hexdigest()}
    (path / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    verify_files(path, manifest)
    return path


def verify_pinned_bundle(root, manifest):
    raw = Path(manifest).read_bytes()
    if hashlib.sha256(raw).hexdigest() != BUNDLE_MANIFEST_SHA256:
        raise ValueError("PINNED_MANIFEST_HASH_MISMATCH")
    m = json.loads(raw)
    if m.get("candidate_pin") != CANDIDATE_PIN or m.get("schema") != "ch15.remote-qa-pinned-bundle.v1":
        raise ValueError("PINNED_MANIFEST_SCOPE")
    entries = m["entries"]
    if len(entries) != 12:
        raise ValueError("PINNED_MANIFEST_COUNT")
    verify_files(root, {k: v["sha256"] for k, v in entries.items()})
    for name, rec in entries.items():
        if (Path(root) / name).stat().st_size != rec["bytes"]:
            raise ValueError("PINNED_SIZE_MISMATCH")
    return len(entries)

def preflight_blockers(results, build):
    expected = set(inventory_commands("W", "P", "P7"))
    blockers = []
    if expected - results.keys():
        blockers.append("missing_queries")
    if any(x.get("returncode") != 0 or x.get("timed_out") or x.get("truncated") for x in results.values()):
        blockers.append("query_failed")
    def val(k):
        return results.get(k, {}).get("stdout", "").strip()
    if build != 19045:
        blockers.append("windows_build")
    if val("windows_locale") != "ko-KR":
        blockers.append("locale")
    if val("powershell_version") != "7.7.0":
        blockers.append("powershell_version")
    if not re.search(r"(?<![\d.])3\.0\.1\.0(?![\d.])", val("wsl_version")):
        blockers.append("wsl_version")
    if val("kernel") != "6.18.40.1-microsoft-standard-WSL2" or val("pid1") != "systemd" or not val("ubuntu").startswith("Ubuntu 24.04"):
        blockers.append("guest_profile")
    if not re.match(r"uid=[1-9]\d*\(", val("normal_id")) or not val("root_id").startswith("uid=0("):
        blockers.append("identity")
    service = dict(x.split("=", 1) for x in val("service").splitlines() if "=" in x)
    if any(service.get(k) != v for k, v in {"LoadState":"loaded", "ActiveState":"active",
            "SubState":"running","UnitFileState":"enabled","FragmentPath":UNIT,
            "DropInPaths":DROP,"NeedDaemonReload":"no"}.items()):
        blockers.append("service_profile")
    if (not all(h in val("unit_hashes") for h in VENDOR_HASHES) or val("package_verify")
            or not owner_provenance_valid(results.get("package_owners", {}))):
        blockers.append("package_provenance")
    if val("docker_running"):
        blockers.append("active_workloads")
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", val("ros_image")):
        blockers.append("pinned_ros_image")
    return blockers

def preflight_argv(pwsh, bundle, output):
    return [pwsh, "-NoProfile", "-NonInteractive", "-File",
            str(bundle / "scripts/clock_diag_windows.ps1"),
            "-Distro", DISTRO, "-Seconds", "30", "-OutputRoot", str(output),
            "-SourcePin", CANDIDATE_PIN, "-Mode", "preflight"]

def verify_collector_archive(root):
    root = Path(root)
    children = [p for p in root.iterdir() if p.is_dir()]
    if len(children) != 1 or not re.fullmatch(r"[0-9a-f]{32}", children[0].name):
        raise ValueError("COLLECTOR_RUN_DIRECTORY")
    run = children[0]
    mapping = {}
    for line in (run / "manifest.sha256").read_text(encoding="utf-8-sig").splitlines():
        sha, name = line.split("  ", 1)
        if name in mapping:
            raise ValueError("DUPLICATE_MANIFEST")
        mapping[name] = sha
    actual = {p.relative_to(run).as_posix() for p in run.rglob("*") if p.is_file()} - {"manifest.sha256"}
    if actual != set(mapping) or "status.json" not in mapping:
        raise ValueError("COLLECTOR_MANIFEST_COVERAGE")
    verify_files(run, mapping)
    archive = root / (run.name + ".zip")
    sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    sidecar = archive.with_suffix(".zip.sha256").read_text(encoding="utf-8-sig").split()[0]
    if sha != sidecar:
        raise ValueError("COLLECTOR_ARCHIVE_HASH")
    with zipfile.ZipFile(archive) as z:
        entries = [i.filename.replace("\\", "/") for i in z.infolist() if not i.is_dir()]
        if len(entries) != len(set(entries)) or set(entries) != set(mapping) | {"manifest.sha256"}:
            raise ValueError("COLLECTOR_ZIP_COVERAGE")
        for i in z.infolist():
            if i.is_dir():
                continue
            name = i.filename.replace("\\", "/")
            expected = mapping.get(name, hashlib.sha256((run / "manifest.sha256").read_bytes()).hexdigest())
            if hashlib.sha256(z.read(i)).hexdigest() != expected:
                raise ValueError("COLLECTOR_ZIP_MEMBER_HASH")
    return run, sha

def execute_preflight(results, build, pwsh, wsl, root):
    summary = {"scope":"PREFLIGHT_PLUMBING_ONLY", "pass":False,
               "guest_stability_candidate":False, "owner_environment_acceptance":False}
    blockers = preflight_blockers(results, build)
    if blockers:
        summary["blockers"] = blockers
        return summary
    base = Path(__file__).resolve().parent
    bundle = base / "bundle"
    manifest = base / "remote_qa_bundle_manifest.json"
    try:
        verify_pinned_bundle(bundle, manifest)
        expected = set(json.loads(manifest.read_bytes())["entries"])
        if {p.relative_to(bundle).as_posix() for p in bundle.rglob("*") if p.is_file()} != expected:
            raise ValueError("UNEXPECTED_BUNDLE_CONTENT")
        fingerprint_code = 'import json,pathlib; print(json.dumps({"instance":{"boot_id":pathlib.Path("/proc/sys/kernel/random/boot_id").read_text().strip(),"pid1_start_ticks":pathlib.Path("/proc/1/stat").read_text().rsplit(")",1)[1].split()[19]}}))'
        witness = run_fixed([wsl,"-d",DISTRO,"--exec","/usr/bin/python3","-c",fingerprint_code],30)
        if witness["returncode"] != 0 or witness["timed_out"] or witness["truncated"]:
            raise ValueError("INSTANCE_QUERY_FAILED")
        original = json.loads(witness["stdout"])
        if not original.get("instance", {}).get("boot_id") or not original["instance"].get("pid1_start_ticks"):
            raise ValueError("INSTANCE_QUERY_INVALID")
        running = run_fixed([wsl,"-d",DISTRO,"--exec","/usr/bin/docker","ps","-q"],30)
        if running["returncode"] != 0 or running["timed_out"] or running["truncated"] or running["stdout"].strip():
            raise ValueError("ACTIVE_WORKLOAD_OR_QUERY_FAILURE")
        work = root / uuid.uuid4().hex
        work.mkdir(exist_ok=False)
        instance = work / "original-instance.json"
        instance.write_text(json.dumps(original)+"\n",encoding="utf-8")
        output = work / "collector"
        result = run_fixed(preflight_argv(pwsh,bundle,output),420)
        summary["collector_result"] = result
        if result["returncode"] != 0 or result["timed_out"] or result["truncated"]:
            raise ValueError("COLLECTOR_INCOMPLETE_INSPECT_OWNED_CHILDREN")
        verify_pinned_bundle(bundle,manifest)
        run, sha = verify_collector_archive(output)
        decision = work / "preflight-decision.json"
        verdict = run_fixed([sys.executable,"-B",str(bundle/"python/guest_preflight_verify.py"),str(run),str(decision),str(instance)],30)
        if verdict["returncode"] != 0 or verdict["timed_out"] or verdict["truncated"]:
            raise ValueError("PREFLIGHT_VERIFIER_FAILED")
        v = json.loads(decision.read_text(encoding="utf-8"))
        if v.get("scope") != "PREFLIGHT_PLUMBING_ONLY" or v.get("pass") is not True or v.get("guest_stability_candidate") is not False or v.get("owner_environment_acceptance") is not False:
            raise ValueError("PREFLIGHT_VERIFIER_SCOPE")
        summary.update({"pass":True,"archive_sha256":sha,"checks":v["phases"],"evidence_directory":str(work)})
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, IndexError, zipfile.BadZipFile) as exc:
        summary["error"] = str(exc)
    return summary


def parse_args(argv=None):
    p = argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument("operation", choices=("host-profile", "inventory", "preflight"))
    return p.parse_args(argv)

def main(argv=None):
    args = parse_args(argv)
    if os.name != "nt":
        print("RQA_WINDOWS_REQUIRED", file=sys.stderr)
        return 2
    system = Path(os.environ["SystemRoot"]) / "System32"
    ps = str(system / "WindowsPowerShell/v1.0/powershell.exe")
    wsl = str(system / "wsl.exe")
    pwsh_path = Path(os.environ["ProgramFiles"]) / "PowerShell/7/pwsh.exe"
    if not pwsh_path.exists():
        pwsh_path = Path(os.environ["LOCALAPPDATA"]) / "Microsoft/WindowsApps/pwsh.exe"
    pwsh = str(pwsh_path)
    commands = inventory_commands(wsl, ps, pwsh)
    if args.operation == "host-profile":
        # Native profile deliberately does not launch WSL on hosted runners.
        commands = {k: commands[k] for k in ("windows_locale", "wsl_version", "wsl_list")}
    results = {name: (collect_package_owners(wsl) if name == "package_owners"
                      else run_fixed(cmd, 30)) for name, cmd in commands.items()}
    # Native QPC via Python perf_counter_ns. This is a presence witness, not sustained clock evidence.
    q0 = time.perf_counter_ns()
    time.sleep(0.02)
    q1 = time.perf_counter_ns()
    receipt = make_receipt(args.operation, results, hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    receipt["windows_build"] = sys.getwindowsversion().build
    receipt["qpc_delta_ns"] = q1 - q0
    root = Path(os.environ["LOCALAPPDATA"]) / "SentinelX/workspace/ch15-rqa"
    root.mkdir(parents=True, exist_ok=True)
    if args.operation == "preflight":
        receipt["preflight"] = execute_preflight(results, receipt["windows_build"], pwsh, wsl, root)
    path = write_evidence(root, receipt)
    print(json.dumps({"decision": "HOLD", "collection": receipt["collection"], "evidence_path": str(path)}))
    # Host-profile records missing WSL capability as data; inventory must fail on missing required queries.
    return int(q1 <= q0 or (args.operation == "inventory" and bool(receipt["failed_queries"])) or
               (args.operation == "preflight" and not receipt["preflight"]["pass"]))

if __name__ == "__main__":
    sys.exit(main())
