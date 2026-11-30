"""Actual hosted Linux root-only guest release fixture, no clock or Docker write."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
import uuid
from unittest.mock import patch

MODULES=str(Path(__file__).resolve().parents[1]/"python")
sys.path.insert(0,MODULES)
import remote_qa_guest_gate as gate
import remote_qa_guest_ownership as ownership
import remote_qa_guest_service as service

WORKER=r"""
import pathlib,sys,time
sys.path.insert(0,sys.argv[1])
import remote_qa_guest_gate as gate
gate.ROOT=pathlib.Path(sys.argv[2])
rid,arm,cmd,out=sys.argv[3:]
out=pathlib.Path(out)
(out/"waiting").write_text("ready")
end=time.monotonic()+60
while time.monotonic()<end:
    try:
        gate.consume(rid,"idle",arm,cmd)
        break
    except FileNotFoundError:
        time.sleep(.05)
else:
    raise RuntimeError("release timeout")
(out/"side-effect").write_text("fixture only")
try:
    gate.consume(rid,"idle",arm,cmd)
except FileExistsError:
    (out/"replay-denied").write_text("yes")
else:
    raise RuntimeError("replay accepted")
time.sleep(60)
"""


def run(args,check=True):
    return subprocess.run(args,capture_output=True,text=True,timeout=20,check=check)


def wait_until(pred,timeout=15):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        if pred():
            return
        time.sleep(.05)
    raise AssertionError("fixture timeout")


class ActualStageGate(unittest.TestCase):
    def test_actual_mainpid_one_use_release(self):
        self.assertEqual(os.geteuid(),0)
        rid=uuid.uuid4().hex
        anchor="ch15rqa"+rid+"-anchor.service"
        unit=service.unit_name(rid,"idle")
        slice_name=ownership.group_name(rid)
        with tempfile.TemporaryDirectory(prefix="ch15-rqa-ci-",dir="/run") as temp:
            root=Path(temp);out=root/"out";out.mkdir(mode=0o700)
            with patch.object(gate,"ROOT",root/"gate"):
                try:
                    run(["/usr/bin/systemd-run","--quiet","--unit="+anchor,"--slice="+slice_name,
                         "--property=Type=oneshot","--remain-after-exit","/usr/bin/true"])
                    cmd=hashlib.sha256(b"fixed fixture command").hexdigest()
                    arm=gate.prepare(rid,"idle","a"*40,"b"*64,"c"*64,cmd)
                    arm_sha=gate.digest(arm)
                    path=gate.open_gate(rid,"idle")
                    with self.assertRaises(FileExistsError):
                        gate.prepare(rid,"idle","a"*40,"b"*64,"c"*64,cmd)
                    run(["/usr/bin/systemd-run","--quiet","--unit="+unit,"--slice="+slice_name,
                         "--property=Type=exec","--property=KillMode=control-group","--property=Delegate=no",
                         "--property=TimeoutStopSec=5s","--property=RuntimeMaxSec=80s",
                         sys.executable,"-c",WORKER,MODULES,str(gate.ROOT),rid,arm_sha,cmd,str(out)])
                    wait_until(lambda:(out/"waiting").exists())
                    birth=gate.record_birth(rid,"idle",arm_sha)
                    birth_sha=gate.digest(birth)
                    self.assertFalse((out/"side-effect").exists())
                    self.assertFalse((path/"consumed.json").exists())
                    with self.assertRaises(ValueError):
                        gate.release(rid,"idle",arm_sha,"d"*64)
                    self.assertFalse((path/"release.json").exists())
                    with self.assertRaises(FileNotFoundError):
                        gate.consume(rid,"idle",arm_sha,cmd)
                    release=gate.release(rid,"idle",arm_sha,birth_sha)
                    with self.assertRaisesRegex(ValueError,"GATE_NOT_MAINPID"):
                        gate.consume(rid,"idle",arm_sha,cmd)
                    with self.assertRaises(FileExistsError):
                        gate.release(rid,"idle",arm_sha,birth_sha)
                    wait_until(lambda:(out/"replay-denied").exists())
                    self.assertTrue((out/"side-effect").exists())
                    self.assertEqual(gate.read(path,"consumed.json")["release_sha256"],gate.digest(release))
                    for name in ("armed.json","birth.json","release.json","consumed.json"):
                        self.assertEqual((path/name).stat().st_mode&0o777,0o600)
                    run(["/usr/bin/systemctl","stop",unit])
                    self.assertTrue(ownership.group_empty(birth["witness"]["group"],ownership.observe_group(rid)))
                    print("RQA_ACTUAL_GUEST_STAGE_GATE_PASS no_pre_release_effect=true mainpid_only=true replay_denied=true owner=false")
                finally:
                    for name in (unit,anchor,slice_name):
                        run(["/usr/bin/systemctl","stop",name],check=False)


if __name__=="__main__":
    unittest.main()
