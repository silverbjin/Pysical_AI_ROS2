import json,random,tempfile,unittest,sys
from pathlib import Path
from ch16_fault_injection.fault_injector import Queue,config
from auto_stress_test import plan
from g05_single_runner import owned
BASE=dict(delay_ms=20,drop_probability=0,queue_limit=2,seed=42,preserve_source_stamp=True)
class Contract(unittest.TestCase):
    def test_negative_configs(self):
        for patch in [dict(delay_ms=-1),dict(delay_ms=501),dict(drop_probability=float('nan')),dict(drop_probability=1.1),dict(queue_limit=0),dict(seed=-1),dict(preserve_source_stamp=False)]:
            with self.subTest(patch=patch),self.assertRaises(ValueError):config(dict(BASE,**patch))
    def test_queue(self):
        q=Queue(BASE)
        for i in range(3):q.receive(i,i,i)
        sent=[];q.drain(20_000_000,lambda x:sent.append(x) or 20_000_000)
        r=q.finish();self.assertEqual(sent,[0]);self.assertEqual(r['counts'],dict(received=3,forwarded=1,random_drop=0,overflow_drop=1,shutdown_drop=1,pending=0))
    def test_seed(self):
        self.assertEqual(plan(42,10),plan(42,10));self.assertNotEqual(plan(42,10),plan(43,10))
        q=Queue(dict(BASE,drop_probability=.5))
        for i in range(10):q.receive(i,i,i);q.drain(100_000_000,lambda x:100_000_000)
        r=q.finish();rng=random.Random(42)
        self.assertEqual([x['outcome']=='random_drop' for x in r['rows']],[rng.random()<.5 for _ in range(10)])
    def test_interrupt_and_timeout(self):
        # Owned synthetic child; no ROS, no host/global signals.
        code="import signal,time,sys;signal.signal(signal.SIGINT,lambda *a:sys.exit(0));print('ready',flush=True);time.sleep(30)"
        with tempfile.TemporaryDirectory() as t:
            for mode in ('timeout','interrupt'):
                r=owned([sys.executable,'-c',code],Path(t)/mode,1 if mode=='timeout' else 5,1 if mode=='interrupt' else None)
                self.assertEqual(r['exit_code'],0);self.assertFalse(r['forced'])
                self.assertEqual(r['timeout'],mode=='timeout');self.assertEqual(r['interrupted'],mode=='interrupt')
if __name__=='__main__':unittest.main()
