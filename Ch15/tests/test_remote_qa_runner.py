import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "python"))
try:
    import remote_qa_runner as r
except ModuleNotFoundError:
    r = None

class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(r, "RQA runner not implemented")

    def test_native_process(self):
        result = r.run_fixed([sys.executable, "-c", "print('RQA_NATIVE_OK')"], 10)
        self.assertEqual(result["returncode"], 0)
        self.assertEqual(result["stdout"].strip(), "RQA_NATIVE_OK")

    def test_nonzero_and_timeout(self):
        self.assertEqual(r.run_fixed([sys.executable, "-c", "raise SystemExit(7)"], 10)["returncode"], 7)
        self.assertTrue(r.run_fixed([sys.executable, "-c", "import time; time.sleep(5)"], 0.2)["timed_out"])

    def test_wsl_decode(self):
        self.assertEqual(r.decode_output("Ubuntu-24.04\r\n".encode("utf-16-le")), "Ubuntu-24.04\r\n")
        self.assertEqual(r.decode_output(b"systemd\n"), "systemd\n")

    def test_fixed_inventory(self):
        p = r.inventory_commands("W", "P", "P7")
        self.assertEqual(p["normal_id"], ["W","-d","Ubuntu-24.04","--exec","/usr/bin/id"])
        self.assertEqual(p["root_id"], ["W","-d","Ubuntu-24.04","-u","root","--exec","/usr/bin/id"])
        self.assertTrue(all(isinstance(a,list) for a in p.values()))
        self.assertNotIn("shutdown", " ".join(sum(p.values(),[])))
        self.assertIn("sha256sum", " ".join(p["unit_hashes"]))
        self.assertIn("docker", " ".join(p["docker_running"]))
        self.assertIn("image", " ".join(p["ros_image"]))

    def test_report_never_accepts(self):
        result=r.make_receipt("inventory", {"normal_id":{"returncode":0}}, "0"*64)
        self.assertFalse(result["owner_environment_acceptance"])
        self.assertFalse(result["main_merge_authorized"])
        self.assertEqual(result["decision"],"HOLD")
        self.assertEqual(result["scope"],"OWNER_REMOTE_QA_DIAGNOSTIC_ONLY")

    def test_manifest_rejects_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            (root/"a").write_bytes(b"exact")
            mapping={"a":hashlib.sha256(b"exact").hexdigest()}
            r.verify_files(root,mapping)
            (root/"a").write_bytes(b"changed")
            with self.assertRaises(ValueError): r.verify_files(root,mapping)
            with self.assertRaises(ValueError): r.verify_files(root,{"../escape":"0"*64})

    def test_evidence_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            path=r.write_evidence(root, {"decision":"HOLD"})
            self.assertEqual(json.loads((path/"receipt.json").read_text(encoding="utf-8"))["decision"],"HOLD")
            manifest=json.loads((path/"manifest.json").read_text(encoding="utf-8"))
            r.verify_files(path,manifest)
            self.assertNotEqual(path,r.write_evidence(root,{"decision":"HOLD"}))

    def test_cli_rejects_unknown(self):
        with self.assertRaises(SystemExit): r.parse_args(["mutation"])
        with self.assertRaises(SystemExit): r.parse_args(["inventory","--command","whoami"])

    def test_preflight_fixed_contract(self):
        a=r.preflight_argv("P7", pathlib.Path("bundle"), pathlib.Path("out"))
        self.assertEqual(a[0],"P7")
        self.assertEqual(a[a.index("-Seconds")+1],"30")
        self.assertEqual(a[a.index("-Mode")+1],"preflight")
        self.assertEqual(a[a.index("-Distro")+1],"Ubuntu-24.04")
        self.assertNotIn("qualification",a)

    def test_preflight_blocks_incomplete_and_other_workloads(self):
        self.assertIn("missing_queries",r.preflight_blockers({},19045))
        results={k:{"returncode":0,"stdout":""} for k in r.inventory_commands("W","P","P7")}
        results["docker_running"]["stdout"]="unrelated-container\n"
        self.assertIn("active_workloads",r.preflight_blockers(results,19045))
        self.assertIn("windows_build",r.preflight_blockers(results,26100))

    def test_pinned_bundle_from_git_objects(self):
        import os
        candidate=os.environ.get("RQA_CANDIDATE_GIT")
        if not candidate:
            self.skipTest("candidate checkout not supplied")
        manifest=pathlib.Path(r.__file__).with_name("remote_qa_bundle_manifest.json")
        raw=manifest.read_bytes()
        print("RQA_MANIFEST_BYTES",len(raw),"CRLF",raw.count(b"\r\n"),"SHA256",hashlib.sha256(raw).hexdigest())
        entries=json.loads(raw)["entries"]
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            for dest,rec in entries.items():
                p=root/dest
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes(subprocess.check_output(["git","-C",candidate,"show","HEAD:"+rec["source"]]))
            self.assertEqual(r.verify_pinned_bundle(root,manifest),12)
            p=root/"scripts/clock_diag_windows.ps1"
            p.write_bytes(p.read_bytes()+b"\n")
            with self.assertRaises(ValueError): r.verify_pinned_bundle(root,manifest)

    def test_archive_member_and_outer_hash(self):
        import zipfile
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            run=root/("a"*32)
            run.mkdir()
            payload=b'{"mode":"preflight"}\n'
            (run/"status.json").write_bytes(payload)
            (run/"manifest.sha256").write_bytes((hashlib.sha256(payload).hexdigest()+"  status.json\n").encode())
            archive=root/(run.name+".zip")
            with zipfile.ZipFile(archive,"w") as z:
                z.write(run/"status.json","status.json")
                z.write(run/"manifest.sha256","manifest.sha256")
            sha=hashlib.sha256(archive.read_bytes()).hexdigest()
            side=archive.with_suffix(".zip.sha256")
            side.write_text(sha+"  "+archive.name,encoding="utf-8")
            self.assertEqual(r.verify_collector_archive(root),(run,sha))
            with zipfile.ZipFile(archive,"a") as z:
                z.writestr("unexpected.txt","extra")
            side.write_text(hashlib.sha256(archive.read_bytes()).hexdigest()+"  "+archive.name,encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"COLLECTOR_ZIP_COVERAGE"):
                r.verify_collector_archive(root)

    def test_blocked_preflight_never_dispatches(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            res=r.execute_preflight({},19045,"not-a-real-executable","not-a-real-wsl",root)
            self.assertFalse(res["pass"])
            self.assertFalse(res["guest_stability_candidate"])
            self.assertEqual(list(root.iterdir()),[])

    def test_owner_mixed_usr_paths(self):
        # Actual owner inventory returned wsl-setup under /lib and missed the unit.
        from unittest.mock import patch
        calls=[]
        def fake(argv,timeout):
            calls.append(argv)
            lines={
                "/usr/lib/systemd/system/systemd-timesyncd.service":("systemd-timesyncd: /usr/lib/systemd/system/systemd-timesyncd.service\n",0),
                "/lib/systemd/system/systemd-timesyncd.service":("",1),
                "/usr/lib/systemd/system/systemd-timesyncd.service.d/wsl.conf":("",1),
                "/lib/systemd/system/systemd-timesyncd.service.d/wsl.conf":("wsl-setup: /lib/systemd/system/systemd-timesyncd.service.d/wsl.conf\n",0),
            }
            out,rc=lines[argv[-1]]
            return {"returncode":rc,"stdout":out,"stderr":"" if rc==0 else "dpkg-query: no path found matching pattern "+argv[-1],"timed_out":False,"truncated":False,"duration_ns":1}
        with patch.object(r,"run_fixed",side_effect=fake):
            result=r.collect_package_owners("W")
        self.assertEqual(result["returncode"],0)
        self.assertEqual(len(calls),4)
        self.assertTrue(r.owner_provenance_valid(result))

    def test_owner_rejects_wrong_or_missing_owner(self):
        from unittest.mock import patch
        for fault in ("wrong","missing","timeout","ambiguous"):
            with self.subTest(fault=fault):
                def fake(argv,timeout):
                    path=argv[-1]
                    if path.endswith("wsl.conf"):
                        pkg="wsl-setup"
                    else:
                        pkg="systemd-timesyncd"
                    rc=0; out=pkg+": "+path+"\n"; err=""; timed=False
                    if not path.endswith("wsl.conf"):
                        if fault=="wrong": out="other-package: "+path+"\n"
                        elif fault=="missing": rc=1;out="";err="dpkg-query: no path found matching pattern "+path
                        elif fault=="timeout": rc=None;out="";timed=True
                        elif fault=="ambiguous": out=pkg+", other-package: "+path+"\n"
                    return {"returncode":rc,"stdout":out,"stderr":err,"timed_out":timed,"truncated":False,"duration_ns":1}
                with patch.object(r,"run_fixed",side_effect=fake):
                    result=r.collect_package_owners("W")
                self.assertNotEqual(result["returncode"],0)
                self.assertFalse(r.owner_provenance_valid(result))

    def test_owner_rejects_partial_fabricated_success(self):
        self.assertFalse(r.owner_provenance_valid({"returncode":0,"stdout":"systemd-timesyncd: /usr/lib/systemd/system/systemd-timesyncd.service\n"}))

    def test_native_dpkg_owner_query(self):
        import shutil
        if not shutil.which("dpkg-query"):
            self.skipTest("native Debian package database unavailable")
        a=r.run_fixed(["dpkg-query","-S","/usr/bin/dpkg-query"],10)
        self.assertEqual(a["returncode"],0)
        self.assertIn("dpkg: /usr/bin/dpkg-query",a["stdout"])

if __name__=="__main__":
    unittest.main()
