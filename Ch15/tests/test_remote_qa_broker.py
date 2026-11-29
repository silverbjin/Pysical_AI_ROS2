import hashlib
import json
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"python"))
try:
    import remote_qa_broker as b
except ModuleNotFoundError:
    b=None

class BrokerTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(b,"RQA broker missing")
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)
        self.inbox=self.root/"inbox"; self.inbox.mkdir()
        self.results=self.root/"results"; self.results.mkdir()
        self.state=self.root/"state"; self.state.mkdir()
        self.install=self.root/"installed"; self.install.mkdir()
        self.request_id="a"*32

    def request(self, op="host-profile", **extra):
        request={"schema":"ch15.rqa-request.v1","request_id":self.request_id,
                 "operation":op,"runner_pin":b.RUNNER_PIN}
        request.update(extra)
        p=self.inbox/(self.request_id+".json")
        p.write_text(json.dumps(request),encoding="utf-8")
        return p

    def test_request_contract(self):
        p=self.request()
        self.assertEqual(b.parse_request(p)["operation"],"host-profile")
        self.request("mutation")
        with self.assertRaises(ValueError): b.parse_request(p)
        self.request("inventory",command="whoami")
        with self.assertRaises(ValueError): b.parse_request(p)
        self.request("inventory",runner_pin="0"*40)
        with self.assertRaises(ValueError): b.parse_request(p)

    def test_repeated_request_executes_once(self):
        self.request()
        def run(op): return {"returncode":0,"stdout":"native", "stderr":""}
        self.assertEqual(b.process_one(self.inbox,self.results,self.state,run),"COMPLETE")
        p=self.results/(self.request_id+".json")
        self.assertEqual(json.loads(p.read_text(encoding="utf-8"))["status"],"COMPLETE")
        def never(op): self.fail("replayed request")
        self.assertEqual(b.process_one(self.inbox,self.results,self.state,never),"IDLE")
        self.assertFalse(json.loads(p.read_text(encoding="utf-8"))["owner_environment_acceptance"])

    def test_interrupted_claim_blocks_new_request(self):
        self.request()
        def interrupted(op): raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt): b.process_one(self.inbox,self.results,self.state,interrupted)
        self.request_id="b"*32
        self.request()
        self.assertEqual(b.process_one(self.inbox,self.results,self.state,lambda op:self.fail("unsafe replay")),"RECOVERY_REQUIRED")

    def test_failed_request_is_terminal(self):
        self.request("inventory")
        self.assertEqual(b.process_one(self.inbox,self.results,self.state,lambda op:{"returncode":1,"stdout":"","stderr":"blocked"}),"FAILED")
        self.assertEqual(b.process_one(self.inbox,self.results,self.state,lambda op:self.fail("retry")),"IDLE")

    def test_malformed_request_never_dispatches(self):
        p=self.request("preflight",seconds=620)
        self.assertEqual(b.process_one(self.inbox,self.results,self.state,lambda op:self.fail("invalid dispatch")),"REJECTED")
        self.assertTrue(p.exists())

    def test_tampered_install_refused(self):
        p=self.install/"runner.py";p.write_bytes(b"safe")
        b.verify_install(self.install,{"runner.py":hashlib.sha256(b"safe").hexdigest()})
        p.write_bytes(b"changed")
        with self.assertRaises(ValueError): b.verify_install(self.install,{"runner.py":hashlib.sha256(b"safe").hexdigest()})

    def test_fixed_argv(self):
        argv=b.runner_argv(self.install,"inventory")
        self.assertEqual(argv[1:3],["-I","-B"])
        self.assertEqual(argv[-1],"inventory")
        with self.assertRaises(ValueError): b.runner_argv(self.install,"-c evil")

if __name__=="__main__":
    unittest.main()
