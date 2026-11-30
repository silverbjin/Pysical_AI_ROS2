"""Run exact candidate plumbing verifier against independent synthetic witnesses."""
import json,pathlib,sys,tempfile,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"python"))
from guest_preflight_verify import verify
INSTANCE={"boot_id":"fixture","pid1_start_ticks":"100"}
N=10**9
def write(p,rows):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text("".join(json.dumps(x)+"\n" for x in rows))
def fixture(root):
    (root/"status.json").write_text(json.dumps({"mode":"preflight","result":"COLLECTION_COMPLETE_REVIEW_REQUIRED"}))
    for mode in ("idle","docker"):
        p=root/mode
        def samples(keys):
            return [{"monotonic_ns":t,"sim_time":False,"reads":{k:{"m0":t,"m1":t,"value_ns":t} for k in keys}} for t in range(10*N,40*N,100_000_000)]
        write(p/"host/samples.jsonl",samples(("realtime","monotonic_raw","boottime")))
        write(p/"windows.jsonl",samples(("realtime",)))
        def anchor(t,phase):return {"phase":phase,"qpc_before_ns":t,"qpc_after_ns":t+1000,"guest":{"monotonic_ns":t}}
        ar=[anchor(11*N,"before"),anchor(38*N,"after")]
        write(p/"anchors.jsonl",ar)
        if mode=="docker":
            write(p/"container/samples.jsonl",samples(("realtime","monotonic_raw","boottime")))
            write(p/"container_ros/samples.jsonl",samples(("realtime","system_time","steady_time","ros_time")))
            write(p/"container-anchors.jsonl",ar);write(p/"container_ros-anchors.jsonl",ar)
            (p/"residual-diagnostic-containers.txt").write_text("")
        write(p/"service-guard.jsonl",[{"monotonic_ns":t,"mode":"preflight","ok":True,"instance":INSTANCE} for t in range(9*N,42*N,2*N)])
        write(p/"timex-samples.jsonl",[{"modes":0} for _ in range(7)])
        (p/"status.txt").write_text("EXIT=0\nREVIEW_REQUIRED\n")
class TestPreflight(unittest.TestCase):
    def test_good_never_acceptance(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);fixture(p);r=verify(p,INSTANCE)
            self.assertTrue(r["pass"]);self.assertFalse(r["guest_stability_candidate"]);self.assertFalse(r["owner_environment_acceptance"])
    def test_all_missing_or_bad_paths(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)
            for path,body in [
                ("status.json",'{"mode":"qualification","result":"COLLECTION_COMPLETE_REVIEW_REQUIRED"}'),
                ("idle/host/samples.jsonl",'{"monotonic_ns":0}\n'),
                ("docker/container_ros/samples.jsonl",'{"monotonic_ns":0}\n'),
                ("docker/container-anchors.jsonl",""),
                ("docker/service-guard.jsonl",'{"mode":"qualification","ok":true}\n'),
                ("idle/timex-samples.jsonl",'{"modes":1}\n'),
                ("docker/residual-diagnostic-containers.txt","leftover\n"),
                ("idle/status.txt","EXIT=1\n")
            ]:
                fixture(p);(p/path).write_text(body)
                with self.subTest(path=path),self.assertRaises((RuntimeError,KeyError,ValueError,IndexError)):verify(p,INSTANCE)
    def test_wrong_instance(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);fixture(p)
            with self.assertRaisesRegex(RuntimeError,"SMOKE_SERVICE_GUARD"):verify(p,{"boot_id":"other"})
if __name__=="__main__":unittest.main()
