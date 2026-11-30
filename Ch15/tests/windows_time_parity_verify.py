"""Verify exact diagnostic archive and emit comparable evidence; no execution of archived files."""
import hashlib, json, pathlib, sys, zipfile
def sha(data): return hashlib.sha256(data).hexdigest()
def verify(path):
    path=pathlib.Path(path)
    side=path.with_suffix(path.suffix+".sha256")
    assert sha(path.read_bytes()) == side.read_text(encoding="utf-8-sig").split()[0], "outer SHA mismatch"
    with zipfile.ZipFile(path) as z:
        names=[x.filename for x in z.infolist() if not x.is_dir()]
        assert len(names)==len(set(names)), "duplicate archive member"
        entries=[x.split("  ",1) for x in z.read("manifest.sha256").decode("utf-8-sig").splitlines()]
        assert len(entries)==len({n for _,n in entries}), "duplicate manifest member"
        assert set(names)=={n for _,n in entries}|{"manifest.sha256"}, "member coverage"
        for h,n in entries: assert sha(z.read(n))==h, n
        def read(n): return json.loads(z.read(n).decode("utf-8-sig"))
        s=read("status.json"); e=read("environment.json"); r=read("source-receipt.json")
        assert sha(z.read("executed-source.ps1"))==r["sha256"]==s["source_sha256"]
        assert r["pin"]==s["source_pin"] and r["read_only"] is True
        assert s["mutations_attempted"]==0 and s["owner_environment_acceptance"] is False
        assert s["acceptance_status"]=="NOT_EVALUATED"
        assert s["execution_status"] in ("COMPLETE","PARTIAL"), s
        before=read("before-decision.json"); after=read("after-decision.json"); timeline=read("timeline.json")
        assert len(timeline)==s["samples"] and all(b["qpc_s"]>=a["qpc_s"] for a,b in zip(timeline,timeline[1:]))
        if s["execution_status"]=="COMPLETE":
            assert s["coverage_complete"] and s["observed_s"]>=s["requested_observation_s"]
        for n in ("scm","boot","time-service","task-operational","network-operational"):
            assert isinstance(read(n+".json"),dict), n
        return {"archive":path.name,"sha256":sha(path.read_bytes()),"members":len(entries),
                "pin":r["pin"],"source_sha256":r["sha256"],"environment":e,
                "os":read("os.json")["data"],"status":s,"before":before,"after":after,
                "service_states":[x["service"] for x in timeline],
                "udp123_counts":[x["udp_count"] for x in timeline]}
if __name__=="__main__":
    paths=[]
    for arg in sys.argv[1:]:
        p=pathlib.Path(arg)
        paths.extend(sorted(p.glob("*.zip")) if p.is_dir() else [p])
    assert paths,"no archive"
    print(json.dumps([verify(p) for p in paths],ensure_ascii=True,indent=2))
