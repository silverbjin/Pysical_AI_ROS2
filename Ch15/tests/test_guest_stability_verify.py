"""Fail closed for the actual 600s guard, timex and cross-layer coverage."""
import json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"python"))
from guest_stability_verify import phase,run

def write(path,rows):path.parent.mkdir(parents=True,exist_ok=True);path.write_text("".join(json.dumps(r)+"\n" for r in rows))
INSTANCE={"boot_id":"fixture","pid1_start_ticks":"100"}
DISABLED={"ActiveState":"inactive","SubState":"dead","UnitFileState":"disabled","MainPID":"0"}
class Gate(unittest.TestCase):
    def fixture(self,p):
        start=10**9
        write(p/"host/samples.jsonl",[{"monotonic_ns":start},{"monotonic_ns":start+620*10**9}])
        write(p/"timex-samples.jsonl",[{"monotonic_ns":start+i*5*10**9,"modes":0,"tick_us":10000,"freq_ppm":0} for i in range(125)])
        write(p/"service-guard.jsonl",[{"monotonic_ns":i*2*10**9,"ok":True,"mode":"qualification","state":DISABLED,"instance":INSTANCE} for i in range(312)])
        (p/"status.txt").write_text("EXIT=0\nREVIEW_REQUIRED\n")
    def test_positive_and_negative(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)
            with patch("guest_stability_verify.analyze_phase",return_value={"provisional_gate":{"result":"CANDIDATE_WITHIN_REVIEW_REQUIRED"}}):
                self.fixture(p);self.assertTrue(phase(p,INSTANCE)["pass"])
                for file,key,value in [("timex-samples.jsonl","tick_us",9167),("timex-samples.jsonl","modes",1),("service-guard.jsonl","ok",False),("service-guard.jsonl","mode","preflight"),("service-guard.jsonl","instance",{"boot_id":"other"}),("service-guard.jsonl","state",{})]:
                    self.fixture(p);r=[json.loads(x) for x in (p/file).read_text().splitlines()];r[5][key]=value;write(p/file,r);self.assertFalse(phase(p,INSTANCE)["pass"],file)
                self.fixture(p);(p/"service-guard.jsonl").unlink();self.assertFalse(phase(p,INSTANCE)["pass"])
                self.fixture(p);write(p/"host/samples.jsonl",[{"monotonic_ns":10**9},{"monotonic_ns":599*10**9}]);self.assertFalse(phase(p,INSTANCE)["pass"])
                self.fixture(p);(p/"status.txt").write_text("EXIT=1\n");self.assertFalse(phase(p,INSTANCE)["pass"])
    def test_cross_layer_hold_not_pass(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);self.fixture(p)
            with patch("guest_stability_verify.analyze_phase",return_value={"provisional_gate":{"result":"DIAGNOSTIC_FAIL"}}):
                self.assertFalse(phase(p,INSTANCE)["pass"])
    def test_both_required(self):
        with patch("guest_stability_verify.phase",side_effect=[{"pass":True},{"pass":False}]):
            self.assertFalse(run(pathlib.Path("."),INSTANCE)["guest_stability_candidate"])
if __name__=="__main__":unittest.main()
