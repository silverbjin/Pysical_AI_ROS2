"""Fixed normal-user 620-second WSL host portion of the Docker load phase.

The protected root launcher validates the V2 spec and one-use stage gate
before exec. This worker does not own the Docker daemon or start containers.
The complete load phase needs independently verified simultaneous container
anchors, raw evidence, and exact-ID lifecycle completion.
"""
import os
from pathlib import Path
import stat
import sys


def main():
    if len(sys.argv)!=4 or not sys.flags.isolated or not sys.dont_write_bytecode:
        raise ValueError("FIXED_LOAD_HOST_ARGUMENTS")
    import re
    pin,manifest_sha,rid=sys.argv[1:]
    if (not re.fullmatch(r"[0-9a-f]{40}",pin) or not re.fullmatch(r"[0-9a-f]{64}",manifest_sha)
            or not re.fullmatch(r"[0-9a-f]{32}",rid)):
        raise ValueError("FIXED_LOAD_HOST_IDENTITY")
    root=Path("/opt/ch15-rqa")/pin
    if Path(__file__).resolve()!=root/"python/remote_qa_guest_load_host.py":
        raise ValueError("FIXED_LOAD_HOST_PATH")
    sys.path.insert(0,str(root/"python"))
    import remote_qa_guest_launch as launch
    import remote_qa_guest_idle as sampler
    import remote_qa_load_barrier as barrier
    if sys.platform!="linux" or os.getuid()==0 or os.getgid()==0 or 0 in os.getgroups():
        raise ValueError("NORMAL_LOAD_USER_REQUIRED")
    if os.environ.get("WSL_DISTRO_NAME")!="Ubuntu-24.04" or "microsoft-standard-wsl2" not in os.uname().release.lower():
        raise ValueError("LOAD_HOST_WSL_PLATFORM")
    if launch.verify_bundle(pin,manifest_sha)!=root:
        raise ValueError("LOAD_HOST_BUNDLE")
    out=launch.STATE/rid/"docker-host"
    launch.protected_dir(out.parent)
    s=out.lstat()
    if (not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or s.st_gid!=os.getgid()
            or stat.S_IMODE(s.st_mode)!=0o700):
        raise ValueError("LOAD_HOST_OUTPUT_PERMISSIONS")
    for p in (root,*root.rglob("*"),out):launch.native_root_device(p)
    shared=launch.protected_dir(out.parent/"load-barrier")
    launch.native_root_device(shared)
    result=sampler._collect(out,root/"python",sampler.PHASE_SECONDS,
                            root/"python/guest_stability_guard.py","qualification",phase="docker-host",
                            before_start=lambda tick:barrier.wait(shared,out,rid,"host",tick))
    if result["qualification_duration_candidate"] is not True:
        raise ValueError("LOAD_HOST_DURATION_INCOMPLETE")


if __name__=="__main__":
    main()
