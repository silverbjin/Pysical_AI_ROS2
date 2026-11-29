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

if __name__=="__main__":
    unittest.main()
