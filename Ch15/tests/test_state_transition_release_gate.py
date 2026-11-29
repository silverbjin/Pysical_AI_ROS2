import copy,pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"python"))
from state_transition_release_gate import evaluate,retention,GATES
def receipt():
    return {"schema":"ch15.state-transition-release.v1","candidate_pin":"a"*40,"candidate_sha256":"b"*64,"gates":{g:{"status":"PASS","evidence":"unit fixture only"} for g in GATES}}
def hdr(buf=16777216,maxsize=64,written=3,events=0,lost=0):
    return f"[MSNT_SystemTrace] Event: Header, BufferSize: {buf}, MaxFileSize: {maxsize}, BuffersWritten: {written}, EventsLost: {events}, BuffersLost: {lost}"
class TestGate(unittest.TestCase):
    def test_all_pass(self):self.assertEqual(evaluate(receipt())["decision"],"RELEASE_READY")
    def test_every_nonpass_blocks(self):
        for g in GATES:
            for st in ("FAIL","NOT_RUN","HOLD","BLOCKED"):
                r=receipt();r["gates"][g]["status"]=st
                self.assertEqual(evaluate(r)["blocked"],[g])
    def test_missing(self):
        r=receipt();del r["gates"]["RG08"]
        with self.assertRaises(ValueError):evaluate(r)
    def test_unknown(self):
        r=receipt();r["gates"]["RG08"]["status"]="SKIPPED"
        with self.assertRaises(ValueError):evaluate(r)
    def test_missing_evidence(self):
        r=receipt();r["gates"]["RG05"]["evidence"]=""
        with self.assertRaises(ValueError):evaluate(r)
    def test_pin(self):
        r=receipt();r["candidate_sha256"]="x"
        with self.assertRaises(ValueError):evaluate(r)
    def test_retention_positive(self):self.assertEqual(retention(hdr())["BuffersWritten"],3)
    def test_16mib_witness_blocks(self):
        with self.assertRaisesRegex(ValueError,"CIRCULAR"):retention(hdr(maxsize=16,written=2))
    def test_capacity_equal_blocks(self):
        with self.assertRaisesRegex(ValueError,"CIRCULAR"):retention(hdr(written=4))
    def test_loss_blocks(self):
        for a,b in [(1,0),(0,1)]:
            with self.assertRaisesRegex(ValueError,"LOSS"):retention(hdr(events=a,lost=b))
    def test_no_header(self):
        with self.assertRaises(ValueError):retention("")
if __name__=="__main__":unittest.main()
