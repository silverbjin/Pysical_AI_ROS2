"""Fixed read-only WSL clock anchor; no service, Docker or time mutation."""
import os
from pathlib import Path
import re
import sys


def sample(rid):
    import remote_qa_guest_ownership as ownership
    import clock_diag
    ownership.request_id(rid)
    before=ownership.guest_instance()
    row=clock_diag.sample(scope="wsl_host")
    after=ownership.guest_instance()
    if before!=after:
        raise ValueError("ANCHOR_INSTANCE_CHANGED")
    return {"scope":"RQA_GUEST_CLOCK_ANCHOR_V1","request_id":rid,"instance":before,"sample":row}


def main():
    if len(sys.argv)!=4 or not sys.flags.isolated or not sys.dont_write_bytecode:
        raise ValueError("FIXED_ANCHOR_ARGUMENTS")
    pin,manifest_sha,rid=sys.argv[1:]
    if (not re.fullmatch(r"[0-9a-f]{40}",pin) or not re.fullmatch(r"[0-9a-f]{64}",manifest_sha)
            or not re.fullmatch(r"[0-9a-f]{32}",rid)):
        raise ValueError("FIXED_ANCHOR_IDENTITY")
    root=Path("/opt/ch15-rqa")/pin
    if Path(__file__).resolve()!=root/"python/remote_qa_clock_anchor.py":
        raise ValueError("ANCHOR_PATH")
    sys.path.insert(0,str(root/"python"))
    import remote_qa_guest_launch as launch
    import remote_qa_guest_gate as gate
    launch.check_platform()
    if os.environ.get("WSL_DISTRO_NAME")!="Ubuntu-24.04":
        raise ValueError("ANCHOR_DISTRO")
    if launch.verify_bundle(pin,manifest_sha)!=root:
        raise ValueError("ANCHOR_BUNDLE")
    for p in (root,*root.rglob("*")):
        launch.native_root_device(p)
    sys.stdout.buffer.write(gate.canonical(sample(rid)))


if __name__=="__main__":
    main()
