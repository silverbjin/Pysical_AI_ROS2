"""Fixed-operation broker for the Ch15 operator-installed diagnostic runner.

No shell, remote-supplied argv, remote-supplied paths, time/service mutation,
or automatic retries. The scheduler runs as the logged-in standard user.
"""
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time
import uuid

RUNNER_PIN = "a4d942e900fd4ad789f528f95b11f7c1cb0ccea1"
OPS = frozenset(("host-profile", "inventory", "preflight"))
ID = re.compile(r"[0-9a-f]{32}\Z")
MAX_REQUEST = 2048
MAX_OUTPUT = 8192

def plain(path, *, directory=False):
    p = Path(path)
    s = p.lstat()
    if p.is_symlink() or getattr(s, "st_file_attributes", 0) & 1024:
        raise ValueError("REPARSE_POINT")
    if directory and not stat.S_ISDIR(s.st_mode):
        raise ValueError("NOT_DIRECTORY")
    if not directory and not stat.S_ISREG(s.st_mode):
        raise ValueError("NOT_REGULAR_FILE")
    return p

def no_reparse_tree(path):
    p = Path(path).absolute()
    for q in reversed((p, *p.parents)):
        plain(q, directory=True)
    return p

def unique_pairs(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            raise ValueError("DUPLICATE_JSON_KEY")
        d[k] = v
    return d

def parse_request(path):
    p = plain(path)
    if not ID.fullmatch(p.stem) or p.suffix != ".json":
        raise ValueError("REQUEST_FILENAME")
    with p.open("rb") as f:
        raw = f.read(MAX_REQUEST + 1)
    if len(raw) > MAX_REQUEST:
        raise ValueError("REQUEST_TOO_LARGE")
    d = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs)
    if not isinstance(d, dict) or set(d) != {"schema", "request_id", "operation", "runner_pin"}:
        raise ValueError("REQUEST_FIELDS")
    if d["schema"] != "ch15.rqa-request.v1" or d["request_id"] != p.stem or d["runner_pin"] != RUNNER_PIN:
        raise ValueError("REQUEST_IDENTITY")
    if not isinstance(d["operation"], str) or d["operation"] not in OPS:
        raise ValueError("REQUEST_OPERATION")
    return d

def verify_install(root, mapping):
    root = no_reparse_tree(root)
    if not mapping:
        raise ValueError("EMPTY_INSTALL_MANIFEST")
    for name, expected in mapping.items():
        if not isinstance(name, str) or not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
            raise ValueError("INSTALL_MANIFEST_ENTRY")
        rel = Path(name)
        if rel.is_absolute() or ".." in rel.parts or ":" in name or "\\" in name:
            raise ValueError("INSTALL_PATH")
        p = root / rel
        no_reparse_tree(p.parent)
        plain(p)
        if hashlib.sha256(p.read_bytes()).hexdigest() != expected:
            raise ValueError("INSTALL_HASH_MISMATCH:" + name)

def runner_argv(root, operation):
    if operation not in OPS:
        raise ValueError("OPERATION")
    return [sys.executable, "-I", "-B", str(Path(root) / "remote_qa_runner.py"), operation]

def atomic_json(path, data, *, exclusive=False):
    path = Path(path)
    raw = (json.dumps(data, ensure_ascii=True, sort_keys=True) + "\n").encode("utf-8")
    if exclusive:
        with path.open("xb") as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        return
    tmp = path.with_name("." + uuid.uuid4().hex + ".tmp")
    try:
        with tmp.open("xb") as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()

@contextlib.contextmanager
def locked(state):
    p = state / "broker.lock"
    if p.exists():
        plain(p)
    with p.open("a+b") as f:
        f.seek(0, os.SEEK_END)
        if f.tell() == 0:
            f.write(b"0")
            f.flush()
        f.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            yield False
            return
        try:
            yield True
        finally:
            f.seek(0)
            if os.name == "nt":
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(f, fcntl.LOCK_UN)

def receipt(request_id, status, op=None, result=None):
    return {"schema":"ch15.rqa-broker-receipt.v1","request_id":request_id,
            "runner_pin":RUNNER_PIN,"operation":op,"status":status,
            "capture_time_ns":time.time_ns(),"decision":"HOLD",
            "owner_environment_acceptance":False,"main_merge_authorized":False,
            "result":result}

def process_one(inbox, results, state, run):
    inbox, results, state = map(no_reparse_tree, (inbox,results,state))
    with locked(state) as acquired:
        if not acquired:
            return "BUSY"
        # Durable claim survives a killed process. No further requests until
        # interrupted/uncertain work has been inspected by the operator.
        for claim in state.glob("*.claim.json"):
            request_id = claim.name.split(".")[0]
            if not ID.fullmatch(request_id):
                return "RECOVERY_REQUIRED"
            terminal = state / (request_id + ".done.json")
            if not terminal.is_file():
                return "RECOVERY_REQUIRED"
            plain(terminal)
            d = json.loads(terminal.read_text(encoding="utf-8"))
            if d.get("status") == "RECOVERY_REQUIRED":
                return "RECOVERY_REQUIRED"
        for p in sorted(inbox.glob("*.json")):
            if not ID.fullmatch(p.stem):
                continue
            request_id = p.stem
            terminal = state / (request_id + ".done.json")
            if terminal.exists():
                # Re-publish a missing result without ever re-running.
                plain(terminal)
                target = results / (request_id + ".json")
                if not target.exists():
                    atomic_json(target, json.loads(terminal.read_text(encoding="utf-8")))
                continue
            try:
                request = parse_request(p)
            except (ValueError, TypeError, OSError):
                outcome = receipt(request_id, "REJECTED")
                atomic_json(terminal, outcome, exclusive=True)
                atomic_json(results / (request_id + ".json"), outcome)
                return "REJECTED"
            op = request["operation"]
            atomic_json(state / (request_id + ".claim.json"),
                        receipt(request_id,"RUNNING",op), exclusive=True)
            # Deliberately leave the claim on BaseException or process loss.
            result = run(op)
            status = "COMPLETE" if result.get("returncode") == 0 else "FAILED"
            if result.get("timed_out") or (op == "preflight" and status == "FAILED"):
                status = "RECOVERY_REQUIRED"
            outcome = receipt(request_id,status,op,result)
            atomic_json(terminal,outcome,exclusive=True)
            atomic_json(results / (request_id + ".json"),outcome)
            return status
    return "IDLE"

def run_installed(root, op):
    start = time.monotonic()
    try:
        p = subprocess.run(runner_argv(root,op),shell=False,
            cwd=str(root),stdin=subprocess.DEVNULL,capture_output=True,timeout=1080)
        return {"returncode":p.returncode,"timed_out":False,
                "stdout":p.stdout[:MAX_OUTPUT].decode("utf-8",errors="replace"),
                "stderr":p.stderr[:MAX_OUTPUT].decode("utf-8",errors="replace"),
                "duration_s":round(time.monotonic()-start,3)}
    except subprocess.TimeoutExpired:
        return {"returncode":None,"timed_out":True,"error":"INSPECT_OWNED_CHILDREN"}
    except OSError as e:
        return {"returncode":None,"timed_out":False,"error":str(e)}

def main():
    if os.name != "nt" or len(sys.argv) != 1:
        return 2
    root = Path(__file__).resolve().parent
    # This manifest and all code reside in the admin-protected install tree.
    mapping = json.loads(plain(root/"installed-files.json").read_text(encoding="utf-8"))
    verify_install(root,mapping)
    local = Path(os.environ["LOCALAPPDATA"])
    inbox = local / "SentinelX/uploads/ch15-rqa-inbox"
    results = local / "SentinelX/workspace/ch15-rqa-control"
    state = local / "Ch15RemoteQA/state"
    outcome = process_one(inbox,results,state,lambda op:run_installed(root,op))
    print(outcome)
    return 0 if outcome in ("COMPLETE","IDLE","BUSY","REJECTED","FAILED") else 1

if __name__ == "__main__":
    sys.exit(main())
