import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"python"))
from guest_preventive_handoff_gate import evaluate,GATES
def fixture():
    r={"schema":"ch15.guest-preventive-handoff.v1","candidate_pin":"a"*40,"candidate_sha256":"b"*64,
       "gates":{n:{"status":"PASS","evidence":"synthetic fixture"} for n in GATES},"release_entrypoint_verified":True}
    r["lab_receipt"]={"scope":"ACTUAL_ISOLATED_WSL2_FULL_E2E","actual_wsl2":True,"candidate_pin":r["candidate_pin"],"candidate_sha256":r["candidate_sha256"],"archive_sha256":"c"*64,"windows_build":"19045","locale":"ko-KR","powershell_version":"7.7.0","wsl_version":"3.0.1.0","kernel":"6.18.40.1-microsoft-standard-WSL2","preflight_plumbing":"PASS","guest_stability_candidate":True,"idle_coverage_s":620,"load_coverage_s":620,"step_count":0,"full_gate_pass":True,"service_restore":"VERIFIED","manifest_verified":True,"non_target_settings_preserved":True}
    return r
class GateTests(unittest.TestCase):
    def test_full_fixture(self):self.assertEqual(evaluate(fixture())["decision"],"HANDOFF_READY")
    def test_all_nonpass_block(self):
        for n in GATES:
            for st in ("FAIL","HOLD","NOT_RUN","BLOCKED"):
                r=fixture();r["gates"][n]["status"]=st;self.assertIn(n,evaluate(r)["blocked"])
    def test_no_lab(self):
        r=fixture();r["lab_receipt"]=None;self.assertEqual(evaluate(r)["blocked"],["QG07","QG08"])
    def test_lab_not_equivalent(self):
        for k,value in (("scope","NATIVE_LINUX_FIXTURE"),("actual_wsl2",False),("candidate_pin","d"*40),("candidate_sha256","d"*64),("windows_build","26100"),("locale","en-US"),("powershell_version","7.6.0"),("wsl_version","3.0.3.0"),("kernel","generic"),("preflight_plumbing","HOLD"),("idle_coverage_s",599.9),("load_coverage_s",599.9),("step_count",1),("full_gate_pass",False),("service_restore","FAILED"),("manifest_verified",False),("non_target_settings_preserved",False)):
            r=fixture();r["lab_receipt"][k]=value;self.assertEqual(evaluate(r)["decision"],"HANDOFF_HOLD",k)
    def test_entrypoint(self):
        r=fixture();r["release_entrypoint_verified"]=False;self.assertIn("QG10",evaluate(r)["blocked"])
    def test_missing_gate(self):
        r=fixture();del r["gates"]["QG01"]
        with self.assertRaises(ValueError):evaluate(r)
if __name__=="__main__":unittest.main()
