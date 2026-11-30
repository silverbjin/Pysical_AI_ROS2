"""Native precise UTC/QPC capture and actual hosted Linux anchor schema tests."""
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"python"))
import remote_qa_windows_capture as capture
import remote_qa_clock_anchor as guest
import remote_qa_guest_gate as gate
import remote_qa_guest_ownership as ownership

RID="a"*32
INSTANCE={"boot_id":"12345678-1234-1234-1234-123456789abc","pid1_start_ticks":"10"}
WSL=r"C:\Windows\System32\wsl.exe"


def fixture_anchor():
    t=time.perf_counter_ns()
    reads={k:{"m0":t,"m1":t+1,"value_ns":time.time_ns() if k=="realtime" else t}
           for k in ("realtime","boottime","monotonic_raw")}
    return {"scope":"RQA_GUEST_CLOCK_ANCHOR_V1","request_id":RID,"instance":INSTANCE,
            "sample":{"scope":"wsl_host","sim_time":None,"monotonic_ns":t+2,"reads":reads}}


class CaptureTest(unittest.TestCase):
    def test_fixed_anchor_transport_and_schema(self):
        seen=[]
        obj=fixture_anchor()
        def transport(argv,timeout):
            seen.append((argv,timeout))
            return {"returncode":0,"timed_out":False,"truncated":False,
                    "stdout":gate.canonical(obj).decode("ascii"),"stderr":""}
        result=capture.fixed_anchor(WSL,"b"*40,"c"*64,RID,transport)
        self.assertEqual(result,obj)
        self.assertEqual(seen,[(capture.anchor_argv(WSL,"b"*40,"c"*64,RID),5)])
        self.assertEqual(seen[0][0][1:6],["--distribution","Ubuntu-24.04","--user","root","--exec"])
        self.assertEqual(capture.validate_guest_anchor(result,RID,INSTANCE),obj["sample"])
        with self.assertRaises(ValueError):capture.anchor_argv(WSL,"main","c"*64,RID)
        with self.assertRaises(ValueError):capture.validate_guest_anchor(result,"d"*32,INSTANCE)
        invalid=fixture_anchor();invalid["sample"]["reads"]["monotonic_raw"]["m1"]+=10_000_000
        with self.assertRaises(ValueError):capture.validate_guest_anchor(invalid,RID,INSTANCE)

    @unittest.skipUnless(sys.platform=="linux","actual Linux clock anchor")
    def test_actual_linux_anchor(self):
        obj=guest.sample(RID)
        row=capture.validate_guest_anchor(obj,RID,ownership.guest_instance())
        self.assertGreater(row["reads"]["realtime"]["value_ns"],0)
        self.assertGreater(row["reads"]["monotonic_raw"]["value_ns"],0)
        print("RQA_ACTUAL_LINUX_CLOCK_ANCHOR_PASS actual_clocks=true read_only=true owner=false")

    def test_short_native_capture_is_not_qualification(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"idle";p.mkdir()
            read=capture.windows_utc_reader() if os.name=="nt" else time.time_ns
            with patch.object(capture,"windows_utc_reader",return_value=read):
                cap=capture.WindowsPhaseCapture(p,RID,INSTANCE,fixture_anchor,lambda:True)
                cap.start()
                try:
                    time.sleep(1.15)
                    cap.assert_live()
                    result=cap.finish()
                finally:
                    if cap.window.thread.is_alive():cap.abort()
            self.assertFalse(result["coverage_candidate"])
            self.assertFalse(result["owner_environment_acceptance"])
            rows=[json.loads(line) for line in (p/"windows.jsonl").read_text().splitlines()]
            self.assertGreaterEqual(len(rows),10)
            self.assertEqual(len(rows),result["samples"]["samples"])
            self.assertGreater(result["samples"]["duration_ns"],500_000_000)
            self.assertTrue(all(a["monotonic_ns"]<b["monotonic_ns"] for a,b in zip(rows,rows[1:])))
            self.assertEqual(len((p/"anchors.jsonl").read_text().splitlines()),10)
            self.assertFalse(cap.window.thread.is_alive())
            with self.assertRaises(ValueError):cap.start()
            if os.name=="nt":
                a=time.time_ns();v=read();b=time.time_ns()
                self.assertTrue(a-100_000_000<=v<=b+100_000_000)
                print("RQA_ACTUAL_WINDOWS_PRECISE_CLOCK_PASS samples="+str(len(rows))+" short_not_qualified=true owner=false")

    def test_guard_loss_stops_owned_thread_without_completion(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"docker";p.mkdir()
            active=[True]
            with patch.object(capture,"windows_utc_reader",return_value=time.time_ns):
                cap=capture.WindowsPhaseCapture(p,RID,INSTANCE,fixture_anchor,lambda:active[0])
                cap.start()
                active[0]=False
                with self.assertRaisesRegex(ValueError,"WINDOWS_PHASE_GUARD"):cap.finish()
                self.assertFalse(cap.window.thread.is_alive())
                self.assertFalse((p/"windows-capture.json").exists())


if __name__=="__main__":
    unittest.main()
