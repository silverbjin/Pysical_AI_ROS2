"""Fixed non-root container sampler behind the shared load barrier."""
import os
from pathlib import Path
import sys


def main():
    if len(sys.argv)!=4 or not sys.flags.isolated or not sys.dont_write_bytecode:
        raise ValueError("CONTAINER_SAMPLE_ARGUMENTS")
    role,duration,rid=sys.argv[1:]
    if role not in ("plain","ros") or duration!="620" or Path(__file__).resolve()!=Path("/diag/remote_qa_container_sample.py"):
        raise ValueError("CONTAINER_SAMPLE_PLAN")
    sys.path.insert(0,"/diag")
    import remote_qa_load_barrier as barrier
    out=Path("/out")
    if any(out.iterdir()):raise ValueError("CONTAINER_SAMPLE_OUTPUT_NOT_EMPTY")
    barrier.wait(Path("/barrier"),out,rid,role)
    argv=["/usr/bin/python3","-I","-B","/diag/clock_diag.py","--scope","container_idle",
          "--out","/out/data","--duration","620"]
    if role=="ros":argv.append("--ros")
    # Keep sourced ROS paths: clock_diag imports rclpy via ROS setup.
    # -I would discard PYTHONPATH, so ROS alone uses -B after the fixed
    # protected bash setup; no user site or current working directory.
    if role=="ros":argv[1:2]=["-P","-s"]
    os.chdir("/")
    os.execv(argv[0],argv)


if __name__=="__main__":
    main()
