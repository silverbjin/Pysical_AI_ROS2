"""Local operator-only readiness collection. No service change/restart.

Use the pinned launcher. No arguments or remote Broker entrypoint.
The authoritative snapshot remains outside the SentinelX file scope.
The exported copy is for review only, never an authorization input.
"""
import hashlib
import json
import os
from pathlib import Path
import sys
import uuid

def main():
    if os.name!="nt" or len(sys.argv)!=1:
        raise SystemExit("LOCAL_WINDOWS_ONLY")
    install=Path(os.environ["ProgramData"])/"Ch15RemoteQA"
    sys.path.insert(0,str(install))
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import remote_qa_recovery_journal as journal
    import remote_qa_wsl_backend as backend
    import remote_qa_runner as runner
    from remote_qa_watchdog import marker
    workspace=journal.safe_dir(Path(os.environ["LOCALAPPDATA"])/"SentinelX/workspace")
    export=workspace/"ch15-rqa-readiness"
    if not export.exists():export.mkdir(exist_ok=False)
    journal.safe_dir(export)
    request=uuid.uuid4().hex
    out=export/request
    out.mkdir(exist_ok=False)
    try:
        if hashlib.sha256(Path(runner.__file__).read_bytes()).hexdigest()!="638660f8f525d4bda907089d3fc52862f9da11afe87953eab09613157a112d55":
            raise ValueError("INSTALLED_RUNNER_DRIFT")
        install,root,wsl=backend.fixed_paths()
        result=backend.prepare_readonly(install,root,request,wsl,runner.run_fixed)
        # Only the metadata snapshot (hashes, paths, service state), not raw
        # config content or backup files, is copied to the review channel.
        baseline=journal.plain(root/request/"guest/original.json").read_bytes()
        if hashlib.sha256(baseline).hexdigest()!=result["baseline_sha256"]:
            raise ValueError("BASELINE_EXPORT_DRIFT")
        with (out/"original.review.json").open("xb") as f:
            f.write(baseline);f.flush();os.fsync(f.fileno())
        result["review_copy_only"]=True
    except Exception as exc:
        result={"scope":"OWNER_REMOTE_QA_READINESS_ONLY","decision":"HOLD",
            "error_type":type(exc).__name__,"error":str(exc),
            "mutation_authorized":False,"owner_environment_acceptance":False,
            "main_merge_authorized":False}
    marker(out,"receipt.json",result)
    print("RQA_READINESS_"+("COLLECTED_REVIEW_REQUIRED" if result["decision"]=="HOLD_OPERATOR_REVIEW" else "HOLD"))
    print("request_id="+request)
    if result["decision"]!="HOLD_OPERATOR_REVIEW":
        print("reason="+result["error_type"]+":"+result["error"])
    return int(result["decision"]!="HOLD_OPERATOR_REVIEW")
if __name__=="__main__":
    sys.exit(main())
