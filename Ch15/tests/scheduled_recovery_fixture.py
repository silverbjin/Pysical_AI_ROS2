"""Disposable Windows Task Scheduler recovery fixture only.

This script has NO WSL transport, service writes, network, or remote entrypoint.
"""
import hashlib
import json
import pathlib
import sys
import time

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"python"))
import remote_qa_recovery_journal as journal
import remote_qa_watchdog as watchdog

REQUEST="f"*32
BASELINE=hashlib.sha256(b"active").hexdigest()

def main():
    if len(sys.argv)!=3:raise ValueError("FIXTURE_ARGS")
    mode,root=sys.argv[1],pathlib.Path(sys.argv[2])
    root=journal.safe_dir(root)
    p=root/REQUEST
    if mode=="prepare":
        p=journal.arm(root,REQUEST,BASELINE)
        watchdog.prepare_lease(p)
        (p/"fixture.bin").write_bytes(b"active")
        return
    if mode=="worker":
        with watchdog.worker_lease(p):
            watchdog.await_watchdog(p,timeout_s=30)
            journal.advance(p,"APPROVAL_CONSUMED")
            journal.advance(p,"MUTATION_POSSIBLE")
            (p/"fixture.bin").write_bytes(b"disabled")
            watchdog.marker(p,"fixture-mutation.json",{"mutated":True})
            # The actual Windows task is terminated by the CI harness.
            time.sleep(90)
        return
    if mode=="recover":
        def restore(record):
            if record["baseline_sha256"]!=BASELINE or (p/"fixture.bin").read_bytes()!=b"disabled":
                raise ValueError("FIXTURE_BASELINE")
            (p/"fixture.bin").write_bytes(b"active")
            return dict(restoration="VERIFIED",protected_preserved=True,
                baseline_sha256=BASELINE,evidence_sha256=hashlib.sha256((p/"fixture.bin").read_bytes()).hexdigest())
        result=watchdog.watch(p,restore,timeout_s=100,poll_s=.1)
        watchdog.marker(p,"fixture-recovery.json",result)
        if result["decision"]!="RESTORED_REVIEW_REQUIRED":raise RuntimeError(result["decision"])
        return
    if mode=="verify":
        r=journal.read(p)
        result=json.loads((p/"fixture-recovery.json").read_text())
        if (r["phase"]!="RESTORED" or r["restore_evidence_sha256"]!=BASELINE
            or result["decision"]!="RESTORED_REVIEW_REQUIRED" or result["owner_environment_acceptance"] is not False
            or (p/"fixture.bin").read_bytes()!=b"active"):
            raise RuntimeError("FIXTURE_RESTORATION_NOT_VERIFIED")
        print("RQA_INDEPENDENT_SCHEDULED_RECOVERY_PASS fixture_only=true")
        return
    raise ValueError("FIXTURE_MODE")

if __name__=="__main__":main()
