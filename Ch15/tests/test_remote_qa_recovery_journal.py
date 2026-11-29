"""Native crash/recovery journal tests. No real service changes."""
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
import time

PYTHON=pathlib.Path(__file__).resolve().parents[1]/"python"
sys.path.insert(0,str(PYTHON))
try:
    import remote_qa_recovery_journal as j
except ModuleNotFoundError:
    j=None

class JournalTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(j,"recovery journal missing")
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)
        self.id="d"*32
        self.baseline="a"*64
    def arm(self):
        return j.arm(self.root,self.id,self.baseline)
    def test_no_replay_and_no_skip(self):
        p=self.arm()
        with self.assertRaises(FileExistsError): self.arm()
        with self.assertRaises(ValueError): j.advance(p,"MUTATION_POSSIBLE")
        j.advance(p,"APPROVAL_CONSUMED")
        j.advance(p,"MUTATION_POSSIBLE")
        with self.assertRaises(ValueError): j.advance(p,"CLOSED")
        with self.assertRaises(ValueError): j.record_restore(p,"a"*64,False)
        j.record_restore(p,"b"*64,True)
        j.advance(p,"CLOSED")
        self.assertEqual(j.inspect(p)["decision"],"CLOSED_REVIEW_REQUIRED")
        with self.assertRaises(FileExistsError): self.arm()

    def test_partial_or_malformed_fails_closed(self):
        p=self.arm()
        (p/"state.json").write_text("{",encoding="utf-8")
        self.assertEqual(j.inspect(p)["decision"],"RECOVERY_REQUIRED")

    def test_actual_worker_kill_leaves_marker(self):
        code=("import sys,time;from pathlib import Path;sys.path.insert(0,sys.argv[1]);"
              "import remote_qa_recovery_journal as j;"
              "p=j.arm(Path(sys.argv[2]),sys.argv[3],sys.argv[4]);"
              "j.advance(p,'APPROVAL_CONSUMED');j.advance(p,'MUTATION_POSSIBLE');"
              "print('MUTATION_MARKER_DURABLE',flush=True);time.sleep(60)")
        with subprocess.Popen([sys.executable,"-B","-c",code,str(PYTHON),str(self.root),self.id,self.baseline],
                stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) as proc:
            try:
                until=time.monotonic()+10
                p=self.root/self.id
                while time.monotonic()<until:
                    if j.inspect(p).get("phase")=="MUTATION_POSSIBLE": break
                    if proc.poll() is not None: self.fail(proc.communicate()[1])
                    time.sleep(.05)
                else:self.fail("worker marker timeout")
                proc.kill()
                proc.wait(timeout=10)
                self.assertNotEqual(proc.returncode,0)
            finally:
                if proc.poll() is None:proc.kill();proc.wait()
        # New process, independent of the dead worker, reads the durable state.
        inspect_code=("import sys,json;from pathlib import Path;sys.path.insert(0,sys.argv[1]);"
                      "import remote_qa_recovery_journal as j;print(json.dumps(j.inspect(Path(sys.argv[2]))))")
        import json
        result=json.loads(subprocess.check_output([sys.executable,"-B","-c",inspect_code,str(PYTHON),str(self.root/self.id)],text=True))
        self.assertEqual(result["decision"],"RECOVERY_REQUIRED")
        self.assertFalse(result["owner_environment_acceptance"])

    def test_no_mutation_state_not_permission_to_retry(self):
        p=self.arm()
        self.assertEqual(j.inspect(p)["decision"],"HOLD_NO_RETRY")
        j.advance(p,"APPROVAL_CONSUMED")
        self.assertEqual(j.inspect(p)["decision"],"HOLD_NO_RETRY")

if __name__=="__main__":
    unittest.main()
