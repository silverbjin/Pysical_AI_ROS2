"""Eight manuscript/spec fixture classes; none is an actual robot observation."""
import csv
import tempfile
import unittest
from pathlib import Path
from analyze_performance import FIELDS,load,summarize

def r(i,**kw):
    a=dict(run_id=str(i),profile='MOCK_NORMAL',started='1',result='COMPLETED',
           duration_s='2',evidence_valid='1',scenario_id='fixture',seed='0',
           expected_outcome='COMPLETED',verdict='PASS',source_sha='a'*40,reason='')
    a.update(kw);return a

class KPI(unittest.TestCase):
    def analyze(self,rows):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'attempts.csv'
            with p.open('w',newline='') as f:
                w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader();w.writerows(rows)
            return summarize(load(p))
    def test_normal(self):
        v=self.analyze([r(1,duration_s='1'),r(2,duration_s='3')])['normal']
        self.assertEqual((v['success'],v['started'],v['success_rate_pct']),(2,2,100))
        for key,value in [('mean',2),('p50',2),('p95',2.9),('iqr',1),('std',2**.5)]:
            self.assertAlmostEqual(v['cycle'][key],value,places=9)
        self.assertAlmostEqual(v['wilson95_pct'][0],34.23802275,places=6)
    def test_failure_separation(self):
        a=self.analyze([r(1,result='ABORTED',verdict='FAIL'),r(2,profile='MOCK_FAULT',
                        result='ABORTED',expected_outcome='ABORTED')])
        self.assertEqual(a['normal']['success_rate_pct'],0)
        self.assertEqual(a['fault']['pass_rate_pct'],100)
        self.assertEqual(a['normal']['failed_duration']['n'],1)
    def test_timeout(self):
        a=self.analyze([r(1,result='TIMEOUT',duration_s='',evidence_valid='0',verdict='FAIL')])['normal']
        self.assertEqual((a['started'],a['success'],a['failed_duration_missing']),(1,0,1))
    def test_boot_failure(self):
        a=self.analyze([r(1,started='0',result='BOOT_FAILED',duration_s='',evidence_valid='0',verdict='FAIL')])['normal']
        self.assertEqual((a['boot_failed'],a['started']),(1,0))
        self.assertIsNone(a['success_rate_pct'])
    def test_missing(self):
        a=self.analyze([r(1,evidence_valid='0',verdict='INCONCLUSIVE'),r(2,started='',result='UNKNOWN',
                        evidence_valid='0',duration_s='',verdict='INCONCLUSIVE',reason='unknown admission')])['normal']
        self.assertEqual((a['success'],a['evidence_missing'],a['unknown_start']),(0,1,1))
        self.assertTrue(a['incomplete'])
        with self.assertRaisesRegex(ValueError,'successful duration'):
            self.analyze([r(1,duration_s='')])
        with self.assertRaisesRegex(ValueError,'empty attempt'):
            self.analyze([])
    def test_zero_denominator(self):
        a=self.analyze([r(1,profile='MOCK_FAULT',expected_outcome='COMPLETED')])
        self.assertIsNone(a['normal']['success_rate_pct'])
        self.assertIsNone(a['normal']['wilson95_pct'])
        self.assertIsNone(a['normal']['cycle']['mean'])
    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError,'duplicate run_id'):
            self.analyze([r(1),r(1)])
    def test_nonfinite(self):
        for v in ('nan','inf','-inf','-1'):
            with self.subTest(v=v),self.assertRaisesRegex(ValueError,'invalid duration'):
                self.analyze([r(1,duration_s=v)])

if __name__=='__main__':unittest.main()
