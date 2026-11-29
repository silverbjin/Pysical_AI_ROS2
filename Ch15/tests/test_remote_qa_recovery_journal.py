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


    def test_concurrent_reader_and_writer_share_lock(self):
        p=self.arm()
        reader_code=("import sys,time;from pathlib import Path;sys.path.insert(0,sys.argv[1]);"
            "import remote_qa_recovery_journal as j;"
            "p=Path(sys.argv[2]);exec('with j.locked(p):\\n"
            " with (p/\"state.json\").open(\"rb\") as f:\\n"
            "  (p/\"reader-ready\").write_bytes(b\"1\")\\n"
            "  until=time.monotonic()+10\\n"
            "  while not (p/\"reader-release\").exists() and time.monotonic()<until:time.sleep(.02)\\n"
            "  assert (p/\"reader-release\").exists()\\n')")
        writer_code=("import sys;from pathlib import Path;sys.path.insert(0,sys.argv[1]);"
            "import remote_qa_recovery_journal as j;p=Path(sys.argv[2]);"
            "(p/'writer-ready').write_bytes(b'1');j.advance(p,'APPROVAL_CONSUMED')")
        args=[sys.executable,"-B","-c"]
        with subprocess.Popen(args+[reader_code,str(PYTHON),str(p)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) as reader:
            try:
                deadline=time.monotonic()+5
                while not (p/"reader-ready").exists() and time.monotonic()<deadline:
                    if reader.poll() is not None:self.fail(reader.communicate()[1])
                    time.sleep(.02)
                self.assertTrue((p/"reader-ready").exists())
                with subprocess.Popen(args+[writer_code,str(PYTHON),str(p)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) as writer:
                    try:
                        deadline=time.monotonic()+3
                        while not (p/"writer-ready").exists() and time.monotonic()<deadline:
                            if writer.poll() is not None:self.fail(writer.communicate()[1])
                            time.sleep(.02)
                        self.assertTrue((p/"writer-ready").exists())
                        time.sleep(.15)
                        self.assertIsNone(writer.poll())
                        (p/"reader-release").write_bytes(b"1")
                        _,err=writer.communicate(timeout=8)
                        self.assertEqual(writer.returncode,0,err)
                    finally:
                        if writer.poll() is None:writer.kill();writer.wait()
                _,err=reader.communicate(timeout=8)
                self.assertEqual(reader.returncode,0,err)
            finally:
                if reader.poll() is None:reader.kill();reader.wait()
        self.assertEqual(j.read(p)["phase"],"APPROVAL_CONSUMED")

if __name__=="__main__":
    unittest.main()
