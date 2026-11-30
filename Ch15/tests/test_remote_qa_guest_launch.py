"""Cycle41 native immutable source and fixed argv tests; no real mutation."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

REPO=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(REPO/"Ch15/python"))
import remote_qa_guest_launch as launch


def git(*args):
    return subprocess.check_output(["git","-c","safe.directory="+str(REPO),"-C",str(REPO),*args])


def build_manifest(pin):
    entries={}
    files={}
    for name in launch.SOURCE_FILES:
        data=git("show",pin+":Ch15/"+name)
        files[name]=data
        entries[name]={"sha256":launch.hash_bytes(data),"bytes":len(data)}
    manifest=launch.validate_manifest({"schema":"ch15.rqa-production-guest.v1",
                                         "source_pin":pin,"entries":entries},pin)
    return launch.canonical(manifest),files


class FixedLaunchPlan(unittest.TestCase):
    def test_exact_fixed_argv_and_privilege_drop(self):
        for stage in launch.TRANSACTION_STAGES:
            p=launch.fixed_plan("a"*40,"b"*64,"c"*32,stage,1000,1000)
            self.assertEqual(len(launch.command_hash(p)),64)
            self.assertTrue(all("\\\\" not in arg for arg in p["argv"]))
            self.assertEqual(p["argv"][-1],"/var/lib/ch15-rqa/requests/"+"c"*32+("/postflight" if stage=="postflight" else "/guest"))
            argv=launch.service_argv(p,"d"*64)
            self.assertIn("--property=KillMode=control-group",argv)
            self.assertIn("/opt/ch15-rqa/"+"a"*40+"/python/remote_qa_guest_launch.py",argv)
            self.assertIn("--property=Delegate=no",argv)
            self.assertEqual(argv[-7:],["a"*40,"b"*64,"c"*32,stage,"1000","1000","d"*64])
            self.assertEqual(p["env"]["WSL_DISTRO_NAME"],"Ubuntu-24.04")
            self.assertNotIn("PYTHONPATH",p["env"])
            if stage=="postflight":
                self.assertEqual(p["argv"][:5],["/usr/bin/setpriv","--reuid=1000","--regid=1000","--init-groups","--no-new-privs"])
                self.assertTrue(p["argv"][-1].endswith("/postflight"))
            else:
                self.assertEqual(p["argv"][:3],["/usr/bin/python3","-I","-B"])
                self.assertTrue(p["argv"][-1].endswith("/guest"))
    def test_idle_fixed_nonroot_launch(self):
        p=launch.fixed_plan("a"*40,"b"*64,"c"*32,"idle",1000,1000)
        self.assertEqual(p["scope"],"RQA_FIXED_GUEST_IDLE_V1")
        self.assertEqual(p["timeout_s"],800)
        self.assertEqual(p["argv"][:5],["/usr/bin/setpriv","--reuid=1000","--regid=1000","--init-groups","--no-new-privs"])
        self.assertEqual(p["argv"][-4:],["/opt/ch15-rqa/"+"a"*40+"/python/remote_qa_guest_idle.py","a"*40,"b"*64,"c"*32])
        self.assertEqual(len(launch.command_hash(p)),64)

    def test_drift_unsafe_inputs_and_old_collector_refused(self):
        p=launch.fixed_plan("a"*40,"b"*64,"c"*32,"apply",1000,1000)
        for change in ({"argv":["/bin/sh"]},{"timeout_s":9999},{"env":{"PATH":"/tmp"}},
                       {"request_id":"../bad"},{"uid":0},{"gid":True},{"stage":"docker"},
                       {"source_pin":"main"},{"manifest_sha256":"x"*64}):
            with self.subTest(change=change),self.assertRaises(ValueError):
                launch.command_hash(dict(p,**change))
        with self.assertRaises(ValueError):launch.service_argv(p,"bad")


@unittest.skipUnless(sys.platform=="linux" and os.geteuid()==0,"actual root-owned CI storage required")
class ActualProtectedSource(unittest.TestCase):
    def test_actual_pinned_source_mode_and_byte_boundary(self):
        for p in (Path("/"),Path("/opt"),Path("/var"),Path("/var/lib")):
            s=p.stat();print("RQA_CI_ANCESTOR",p,s.st_uid,s.st_gid,oct(s.st_mode&0o777))
        pin=git("rev-parse","HEAD").decode().strip()
        raw,files=build_manifest(pin)
        sha=launch.hash_bytes(raw)
        with tempfile.TemporaryDirectory(prefix="ch15-rqa-ci-",dir="/var/lib") as tmp:
            Path(tmp).chmod(0o755)
            root=Path(tmp)/pin;root.mkdir()
            for name,data in files.items():
                p=root/name;p.parent.mkdir(exist_ok=True);p.write_bytes(data);p.chmod(0o644)
            (root/launch.MANIFEST).write_bytes(raw)
            with patch.object(launch,"INSTALL",Path(tmp)):
                self.assertEqual(launch.verify_bundle(pin,sha),root)
                with self.assertRaises(ValueError):launch.verify_bundle(pin,"0"*64)
                source=root/"python/remote_qa_guest_gate.py"
                original=source.read_bytes()
                source.write_bytes(original+b"# drift\n")
                with self.assertRaisesRegex(ValueError,"PRODUCTION_SOURCE_HASH"):launch.verify_bundle(pin,sha)
                source.write_bytes(original)
                source.chmod(0o666)
                with self.assertRaisesRegex(ValueError,"SOURCE_FILE_UNPROTECTED"):launch.verify_bundle(pin,sha)
                source.chmod(0o644)
                link=root/"python/extra.py";os.link(source,link)
                with self.assertRaises(ValueError):launch.verify_bundle(pin,sha)
                link.unlink()
                link.symlink_to(source)
                with self.assertRaises((OSError,ValueError)):launch.verify_bundle(pin,sha)
                link.unlink()
                (root/"python").chmod(0o777)
                with self.assertRaises(ValueError):launch.verify_bundle(pin,sha)
                (root/"python").chmod(0o755)
                self.assertEqual(launch.verify_bundle(pin,sha),root)
                # Native actual filesystem protection against non-root uid.
                probe=["/usr/bin/setpriv","--reuid=65534","--regid=65534","--clear-groups",
                       "--no-new-privs","--","/usr/bin/test"]
                self.assertEqual(subprocess.run(probe+["-r",str(source)]).returncode,0)
                self.assertEqual(subprocess.run(probe+["-w",str(source)]).returncode,1)
        print("RQA_PRODUCTION_MANIFEST="+raw.decode().strip())
        print("RQA_PRODUCTION_MANIFEST_SHA256="+sha)
        print("RQA_ACTUAL_PROTECTED_SOURCE_PASS native_root=true bytes=verified owner=false")
    def test_root_private_baseline_and_normal_postflight_separated(self):
        import pwd
        user=pwd.getpwnam("nobody")
        rid="c"*32
        with tempfile.TemporaryDirectory(prefix="ch15-rqa-state-ci-",dir="/var/lib") as tmp:
            state=Path(tmp);state.chmod(0o755)
            req=state/rid;req.mkdir(mode=0o755)
            guest=req/"guest";guest.mkdir(mode=0o700)
            raw=b"fixture baseline"
            (guest/"original.json").write_bytes(raw)
            post=req/"postflight";post.mkdir(mode=0o700);os.chown(post,user.pw_uid,user.pw_gid)
            arm={"baseline_sha256":launch.hash_bytes(raw)}
            with patch.object(launch,"STATE",state),patch.object(launch,"native_root_device",return_value=None):
                p=launch.fixed_plan("a"*40,"b"*64,rid,"postflight",user.pw_uid,user.pw_gid)
                launch.check_request(p,arm)
                probe=["/usr/bin/setpriv","--reuid="+str(user.pw_uid),"--regid="+str(user.pw_gid),
                       "--init-groups","--no-new-privs","--","/usr/bin/test"]
                self.assertEqual(subprocess.run(probe+["-r",str(guest/"original.json")]).returncode,1)
                self.assertEqual(subprocess.run(probe+["-w",str(post)]).returncode,0)
                (post/"unexpected").write_text("fixture")
                with self.assertRaisesRegex(ValueError,"POSTFLIGHT_DIRECTORY_UNSAFE"):launch.check_request(p,arm)
                (post/"unexpected").unlink()
                (guest/"original.json").write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError,"BASELINE_HASH_DRIFT"):launch.check_request(p,arm)
                (guest/"original.json").write_bytes(raw)
                p=launch.fixed_plan("a"*40,"b"*64,rid,"apply",user.pw_uid,user.pw_gid)
                (guest/"apply-attempt.json").write_text("{}")
                with self.assertRaisesRegex(ValueError,"STAGE_ALREADY_ATTEMPTED"):launch.check_request(p,arm)
        print("RQA_ACTUAL_PRIVATE_BASELINE_BOUNDARY_PASS root_baseline=true normal_postflight=true owner=false")


if __name__=="__main__":
    unittest.main()
