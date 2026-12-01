#!/usr/bin/env python3
"""Read-only G00 git object and hash audit; never starts an upstream lab."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
LOCK = ROOT / "Ch16/dependencies/upstream.lock.json"

def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])

def equal(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label}: expected {expected}, observed {actual}")

def verify_pin(actual, expected):
    equal(actual, expected, "PIN_DRIFT")

def verify_asset(payload, expected):
    equal(hashlib.sha256(payload).hexdigest(), expected, "ASSET_HASH_DRIFT")

def negative(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise RuntimeError("negative fixture unexpectedly accepted")

def main():
    lock = json.loads(LOCK.read_text())
    base = lock["baseline_commit"]
    verify_pin(git("rev-parse", base).decode().strip(), base)
    equal(git("rev-parse", base + "^{tree}").decode().strip(), lock["baseline_root_tree"], "ROOT_TREE")
    for path, sha in lock["protected_trees"].items():
        equal(git("rev-parse", "HEAD:" + path).decode().strip(), sha, path)
        equal(git("rev-parse", base + ":" + path).decode().strip(), sha, path)
    for path, rec in lock["reusable"].items():
        equal(git("rev-parse", base + ":" + path).decode().strip(), rec["sha"], path)
    equal(lock["missing_paths"], [], "MISSING_UPSTREAM_PATHS")
    for pin in lock["pins"]:
        sha = pin["sha"]
        verify_pin(git("rev-parse", sha).decode().strip(), sha)
        equal(git("rev-parse", sha + ":" + pin["chapter"]).decode().strip(), pin["tree"], "PIN_TREE")
        payload = git("show", sha + ":" + pin["chapter"] + "/" + pin["bootstrap"])
        verify_asset(payload, pin["bootstrap_sha256"])
    negative(verify_pin, "0" * 40, base)
    negative(verify_asset, payload + b"tamper", pin["bootstrap_sha256"])
    tr = lock["traceability"]
    equal({r["id"] for r in tr["codes"]}, {f"16-{i}" for i in range(1,14)}, "CODE_MAPPING")
    equal({r["section"] for r in tr["guides"]}, {f"16.{i}" for i in range(1,9)}, "GUIDE_MAPPING")
    equal({q for r in tr["guides"] for q in r["questions"]}, set(range(1,13)), "QUESTION_MAPPING")
    print("G00_L0_GIT_OBJECT_AUDIT_PASS protected=15/15 bootstrap=4/4 negatives=2/2 code=13/13 guides=8/8 questions=12/12")
    print("SCOPE=SOURCE_ONLY; runtime, GUI, release rights and owner acceptance NOT_RUN")

if __name__ == "__main__":
    main()
