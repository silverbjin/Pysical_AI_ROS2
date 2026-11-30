"""G02 bounded negative fixtures; no ROS, no new robot execution."""
import csv
import io
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from ch16_metrics.metric_logger import CsvSink, FIELDS
import validate_g02

def row(seq=1):
    r=dict.fromkeys(FIELDS,'')
    r.update(run_id='fixture',source_sha='a'*40,mission_id='fixture-mission',
             epoch=0,wall_ns=seq,receive_monotonic_ns=seq,ros_stamp_ns=seq,
             producer='mission',event_seq=seq,source_steady_ns=seq,
             event='START' if seq==1 else 'END',detail='{}')
    return r

class OverflowTest(unittest.TestCase):
    def test_bounded_queue_reports_overflow(self):
        entered=threading.Event();release=threading.Event()
        class BlockedHeader(io.StringIO):
            def write(self,text):
                if not entered.is_set():
                    entered.set()
                    if not release.wait(3):
                        raise OSError('fixture timed out')
                return super().write(text)
        with tempfile.TemporaryDirectory() as temp:
            sink=CsvSink(Path(temp)/'unused.csv',capacity=1,stream=BlockedHeader())
            try:
                self.assertTrue(entered.wait(2))
                sink.add(row(1));sink.add(row(2))
            finally:
                release.set()
                result=sink.close()
            self.assertEqual(result['verdict'],'FAIL')
            self.assertEqual(result['overflow'],1)
            self.assertEqual(result['received'],2)
            self.assertEqual(result['written'],1)
            self.assertTrue(result['flush'])

class ParityTest(unittest.TestCase):
    def test_payload_and_order_drift_rejected(self):
        # Exercise the production validator's actual comparison; mock only
        # the previously verified G01 and binary decoder boundaries.
        for drift in ('payload','order'):
            with self.subTest(drift=drift), tempfile.TemporaryDirectory() as temp:
                d=Path(temp)/'fixture';d.mkdir();(d/'executor').mkdir()
                rows=[row(1),row(2)]
                with (d/'mission_events.csv').open('x',newline='') as f:
                    w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader();w.writerows(rows)
                (d/'run_manifest.json').write_text(json.dumps(dict(observed_source_sha='a'*40)))
                events=[dict(mission_id=r['mission_id'],epoch=r['epoch'],producer=r['producer'],
                             event_seq=r['event_seq'],steady_ns=r['source_steady_ns'],
                             ros_ns=r['ros_stamp_ns'],event=r['event'],request_id=r['request_id'],
                             goal_uuid=r['goal_uuid'],detail={}) for r in rows]
                (d/'executor/mission-events.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in events))
                bag=[dict(r) for r in events]
                if drift=='payload':bag[0]['detail']={'corrupted':True}
                else:bag.reverse()
                with patch.object(validate_g02,'validate_g01',return_value={}), \
                     patch.object(validate_g02,'decode',return_value=(bag,[],{})):
                    with self.assertRaisesRegex(ValueError,'typed event order/payload mismatch'):
                        validate_g02.validate(d)

if __name__=='__main__':
    unittest.main()
