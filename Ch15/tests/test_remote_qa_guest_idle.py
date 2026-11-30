"""Actual hosted Linux idle sampling/timex test; guard is explicitly fixture.

No changes to systemd-timesyncd or any clock. Short duration is never a
qualification receipt. Production main cannot select fixture guard or duration.
"""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"python"))
import remote_qa_guest_idle as idle

SOURCE=Path(__file__).resolve().parents[1]/"python"
GUARD=r"""
import json,pathlib,sys,time
out,done,mode=sys.argv[1:]
out=pathlib.Path(out);done=pathlib.Path(done)
with out.open("x",buffering=1) as f:
    while True:
        f.write(json.dumps({"monotonic_ns":time.monotonic_ns(),"mode":mode,
                            "ok":mode=="fixture","fixture":True})+"\n")
        if done.exists():break
        time.sleep(.1)
"""


@unittest.skipUnless(sys.platform=="linux","actual Linux sampler")
class ActualIdle(unittest.TestCase):
    def test_real_host_clock_and_timex_short_fixture(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);out=root/"idle";out.mkdir()
            guard=root/"guard_fixture.py";guard.write_text(GUARD)
            rec=idle._collect(out,SOURCE,3,guard,"fixture")
            self.assertEqual(rec["requested_seconds"],3)
            self.assertFalse(rec["qualification_duration_candidate"])
            self.assertFalse(rec["owner_environment_acceptance"])
            self.assertGreaterEqual(rec["host_samples"],30)
            self.assertGreaterEqual(rec["timex_samples"],2)
            samples=idle.rows(out/"host/samples.jsonl")
            timex=idle.rows(out/"timex-samples.jsonl")
            guards=idle.rows(out/"service-guard.jsonl")
            self.assertTrue(all(x["scope"]=="wsl_host" for x in samples))
            self.assertTrue(all(x["modes"]==0 for x in timex))
            self.assertTrue(all(x["fixture"] is True and x["mode"]=="fixture" for x in guards))
            self.assertLessEqual(timex[0]["monotonic_ns"],samples[0]["monotonic_ns"])
            self.assertGreaterEqual(timex[-1]["monotonic_ns"],samples[-1]["monotonic_ns"])
            self.assertEqual((out/"status.txt").read_text(),"EXIT=0\nREVIEW_REQUIRED\n")
            self.assertFalse(any(p.name.startswith(".timex-") for p in out.iterdir()))
            print("RQA_ACTUAL_IDLE_CLOCK_TIMEX_PASS samples="+str(len(samples))+" modes0=true guard=fixture short_not_qualified=true owner=false")

    def test_load_host_reuses_real_clock_and_timex_with_distinct_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);out=root/"docker-host";out.mkdir()
            guard=root/"guard_fixture.py";guard.write_text(GUARD)
            rec=idle._collect(out,SOURCE,3,guard,"fixture",phase="docker-host")
            self.assertEqual(rec["scope"],"RQA_LOAD_HOST_PHASE_EVIDENCE_ONLY")
            self.assertFalse(rec["qualification_duration_candidate"])
            self.assertFalse(rec["owner_environment_acceptance"])
            self.assertGreaterEqual(rec["host_samples"],30)
            self.assertTrue(all(x["modes"]==0 for x in idle.rows(out/"timex-samples.jsonl")))
            print("RQA_ACTUAL_LOAD_HOST_SAMPLER_PASS actual_clock=true modes0=true guard=fixture short_not_qualified=true owner=false")

    def test_guard_failure_blocks_completion(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);out=root/"idle";out.mkdir()
            guard=root/"guard_fixture.py";guard.write_text(GUARD)
            with self.assertRaisesRegex(ValueError,"IDLE_GUARD_FAILED"):
                idle._collect(out,SOURCE,3,guard,"fixture-failure")
            self.assertFalse((out/"status.txt").exists())
            self.assertFalse((out/"guest-phase.json").exists())
            self.assertFalse((out/"host").exists())
            self.assertFalse(any(p.name.startswith(".timex-") for p in out.iterdir()))


if __name__=="__main__":
    unittest.main()
