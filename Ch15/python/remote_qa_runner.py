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

DISTRO = "Ubuntu-24.04"
IMAGE = "ros@sha256:5147d3ae250ce754afd399f6bfec15b33dd4e473ca357e30432a3182031bfad6"
CANDIDATE_PIN = "0816a5d116063fd0816c3de50d3a00a4fe0043cb"
CANDIDATE_SHA256 = "6f4eb849209178be00ace6e0958a80b8d5fae6ebd08d35bd56c186bfdeb89cda"
UNIT = "/usr/lib/systemd/system/systemd-timesyncd.service"
DROP = UNIT + ".d/wsl.conf"
MAX_OUTPUT = 1024 * 1024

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
        "package_owners": w("/usr/bin/dpkg-query", "-S", "/lib/systemd/system/systemd-timesyncd.service", "/lib/systemd/system/systemd-timesyncd.service.d/wsl.conf"),
        "package_verify": w("/usr/bin/dpkg", "-V", "systemd-timesyncd", "wsl-setup"),
        "unit_hashes": w("/usr/bin/sha256sum", UNIT, DROP),
        "unit_stat": w("/usr/bin/stat", "-c", "%a %u %g %F %n", UNIT, DROP),
        "install_links": w("/usr/bin/find", "/etc/systemd/system", "-type", "l", "-lname", "*systemd-timesyncd.service", "-printf", "%p -> %l\n"),
        "runtime_links": w("/usr/bin/find", "/run/systemd/system", "-type", "l", "-lname", "*systemd-timesyncd.service", "-printf", "%p -> %l\n"),
        "guest_time": w("/usr/bin/timedatectl", "status"),
        "docker_version": w("/usr/bin/docker", "version"),
        "docker_running": w("/usr/bin/docker", "ps", "-q"),
        "ros_image": w("/usr/bin/docker", "image", "inspect", "--format", "{{.Id}}", IMAGE),
        "windows_time": p(ps, "& $env:SystemRoot\System32\w32tm.exe /query /status; exit $LASTEXITCODE"),
    }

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

def parse_args(argv=None):
    p = argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument("operation", choices=("host-profile", "inventory"))
    return p.parse_args(argv)

def main(argv=None):
    args = parse_args(argv)
    if os.name != "nt":
        print("RQA_WINDOWS_REQUIRED", file=sys.stderr)
        return 2
    system = Path(os.environ["SystemRoot"]) / "System32"
    ps = str(system / "WindowsPowerShell/v1.0/powershell.exe")
    wsl = str(system / "wsl.exe")
    pwsh = str(Path(os.environ["ProgramFiles"]) / "PowerShell/7/pwsh.exe")
    commands = inventory_commands(wsl, ps, pwsh)
    if args.operation == "host-profile":
        # Native profile deliberately does not launch WSL on hosted runners.
        commands = {k: commands[k] for k in ("windows_locale", "wsl_version", "wsl_list")}
    results = {name: run_fixed(cmd, 30) for name, cmd in commands.items()}
    # Native QPC via Python perf_counter_ns. This is a presence witness, not sustained clock evidence.
    q0 = time.perf_counter_ns()
    time.sleep(0.02)
    q1 = time.perf_counter_ns()
    receipt = make_receipt(args.operation, results, hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    receipt["windows_build"] = sys.getwindowsversion().build
    receipt["qpc_delta_ns"] = q1 - q0
    root = Path(os.environ["LOCALAPPDATA"]) / "SentinelX/workspace/ch15-rqa"
    path = write_evidence(root, receipt)
    print(json.dumps({"decision": "HOLD", "collection": receipt["collection"], "evidence_path": str(path)}))
    # Host-profile records missing WSL capability as data; inventory must fail on missing required queries.
    return int(q1 <= q0 or (args.operation == "inventory" and bool(receipt["failed_queries"])))

if __name__ == "__main__":
    sys.exit(main())
