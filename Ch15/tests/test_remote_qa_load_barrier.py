"""Native fixed start barrier regression; actual Linux non-root processes."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"python"))
import remote_qa_load_barrier as b
import remote_qa_container_contract as c
import remote_qa_load_spec as s

RID="a"*32


class BarrierContract(unittest.TestCase):
    def test_fixed_read_only_mount_and_legacy_compatibility(self):
        base={"request_id":RID,"engine":"fixture-engine","all":[],"active":[],"request":[],"legacy":[]}
        spec=s.build("b"*40,"c"*64,RID,1000,1000,base,"sha256:"+"d"*64)
        for role,p in spec["plans"].items():
            self.assertIn("type=bind,src="+p["barrier"]+",dst=/barrier,readonly",c.create_argv(p))
            self.assertEqual(c.command(p)[-3:],[role,"620",RID])
        p=c.plan(RID,"plain",base["engine"],"sha256:"+"d"*64,"/diag","/out",1000,1000)
        self.assertNotIn("barrier",p)
        self.assertEqual(c.command(p)[-2:],["plain","620"])
        with self.assertRaises(ValueError):
            c.plan(RID,"plain",base["engine"],"sha256:"+"d"*64,"/diag","/out",1000,1000,barrier="/out/barrier")

    def test_release_binding_and_time(self):
        boot="12345678-1234-1234-1234-123456789abc";now=10**12
        ready={role:{"scope":"RQA_LOAD_READY_HINT_V1","request_id":RID,"role":role,
                     "boot_id":boot,"ready_ns":now-1000} for role in b.ROLES}
        rec={"scope":"RQA_LOAD_START_V1","request_id":RID,"boot_id":boot,
             "spec_sha256":"c"*64,"issued_ns":now,"start_ns":now+b.LEAD_NS,
             "duration_s":620,"ready":ready}
        self.assertEqual(b.validate_release(rec,RID,boot),rec)
        for patch in ({"start_ns":now},{"duration_s":619},{"request_id":"d"*32},{"spec_sha256":"main"}):
            with self.assertRaises(ValueError):b.validate_release(dict(rec,**patch),RID,boot)


@unittest.skipUnless(sys.platform=="linux" and os.geteuid()==0,"actual Linux root/nonroot barrier")
class ActualBarrier(unittest.TestCase):
    def test_three_normal_user_processes_wait_for_one_root_release(self):
        import pwd
        user=pwd.getpwnam("nobody");uid=user.pw_uid;gid=user.pw_gid
        with tempfile.TemporaryDirectory(prefix="ch15-rqa-barrier-ci-",dir="/var/lib") as tmp:
            root=Path(tmp);root.chmod(0o755)
            shared=root/"shared";shared.mkdir(mode=0o755)
            source=root/"remote_qa_load_barrier.py";source.write_bytes(Path(b.__file__).read_bytes());source.chmod(0o644)
            outputs={role:root/role for role in b.ROLES}
            for out in outputs.values():out.mkdir(mode=0o700);os.chown(out,uid,gid)
            child=root/"child.py"
            child.write_text("import sys,time,pathlib,json\nsys.path.insert(0,str(pathlib.Path(__file__).parent))\nimport remote_qa_load_barrier as b\nshared,out,rid,role=sys.argv[1:]\nr=b.wait(shared,out,rid,role)\np=pathlib.Path(out)/'sample-start.json'\np.write_text(json.dumps({'start_ns':time.monotonic_ns(),'target_ns':r['start_ns']}))\n")
            child.chmod(0o644)
            prefix=["/usr/bin/setpriv","--reuid="+str(uid),"--regid="+str(gid),"--clear-groups",
                    "--no-new-privs","--","/usr/bin/python3","-I","-B",str(child)]
            procs=[]
            try:
                for role,out in outputs.items():
                    procs.append(subprocess.Popen(prefix+[str(shared),str(out),RID,role],
                                                  stdout=subprocess.PIPE,stderr=subprocess.PIPE))
                deadline=time.monotonic()+10
                while not all((out/b.READY).exists() for out in outputs.values()):
                    if any(p.poll() is not None for p in procs):raise RuntimeError("child early exit")
                    if time.monotonic()>=deadline:raise TimeoutError("ready deadline")
                    time.sleep(.05)
                self.assertEqual(set(b.ready_hints(outputs,RID,uid,gid)),set(b.ROLES))
                self.assertFalse(any((out/"sample-start.json").exists() for out in outputs.values()))
                with self.assertRaisesRegex(ValueError,"BARRIER_GUARD"):
                    b.publish_release(shared,outputs,RID,"c"*64,uid,gid,lambda:False)
                self.assertFalse((shared/b.RELEASE).exists())
                release=b.publish_release(shared,outputs,RID,"c"*64,uid,gid,lambda:True)
                self.assertEqual(b.read_record(shared/b.RELEASE,0,0,0o444),release)
                with self.assertRaises(FileExistsError):
                    b.publish_release(shared,outputs,RID,"c"*64,uid,gid,lambda:True)
                # Approved normal user cannot modify the shared root-owned release.
                probe=prefix[:7]+["/usr/bin/test","-w",str(shared/b.RELEASE)]
                self.assertEqual(subprocess.run(probe,check=False).returncode,1)
                starts=[]
                import json
                for role,p in zip(outputs,procs):
                    _,err=p.communicate(timeout=15)
                    self.assertEqual(p.returncode,0,err.decode())
                    obj=json.loads((outputs[role]/"sample-start.json").read_text())
                    self.assertEqual(obj["target_ns"],release["start_ns"])
                    self.assertTrue(0<=obj["start_ns"]-release["start_ns"]<=b.MAX_LATE_NS)
                    starts.append(obj["start_ns"])
                print("RQA_ACTUAL_LOAD_BARRIER_PASS normal_users=3 root_release=true start_skew_ns="+str(max(starts)-min(starts))+" ros=false owner=false")
            finally:
                for p in procs:
                    if p.poll() is None:p.kill()
                    p.communicate(timeout=5)


if __name__=="__main__":
    unittest.main()
