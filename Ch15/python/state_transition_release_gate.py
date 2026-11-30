"""Verify native capture artifacts and enforce a distinct fail-closed release decision."""
import argparse, hashlib, json, pathlib, re, sys, zipfile
from ntp_capture_release_gate import check_capture
from ntp_trace_analyzer import pcap_frames, udp_packet

GATES=tuple(f"RG{i:02d}" for i in range(1,11))
STATES={"PASS","FAIL","NOT_RUN","HOLD","BLOCKED"}
def read(p):return json.loads(pathlib.Path(p).read_text(encoding="utf-8-sig"))
def sha(b):return hashlib.sha256(b).hexdigest()
def require(condition,reason):
    if not condition:raise ValueError(reason)
def retention(text):
    headers=[l for l in text.splitlines() if "[MSNT_SystemTrace] Event: Header," in l]
    require(len(headers)==1,"ETL_HEADER_UNCONFIRMED")
    fields={}
    for k in ("BufferSize","MaxFileSize","BuffersWritten","EventsLost","BuffersLost"):
        x=re.findall(r"\b"+k+r":\s*([0-9]+)\b",headers[0])
        require(len(x)==1,"ETL_HEADER_FIELD_"+k)
        fields[k]=int(x[0])
    require(fields["BufferSize"]>0 and fields["MaxFileSize"]>0 and fields["BuffersWritten"]>0,"ETL_HEADER_RANGE")
    require(fields["EventsLost"]==fields["BuffersLost"]==0,"ETL_LOSS")
    require(fields["BufferSize"]*fields["BuffersWritten"] < fields["MaxFileSize"]*1024*1024,"ETL_CIRCULAR_RETENTION_UNCONFIRMED")
    return fields
def verify_zip(path):
    p=pathlib.Path(path);require(sha(p.read_bytes())==p.with_suffix(p.suffix+".sha256").read_text(encoding="utf-8-sig").split()[0],"ZIP_SHA")
    with zipfile.ZipFile(p) as z:
        names=[i.filename for i in z.infolist() if not i.is_dir()]
        require(len(names)==len(set(names)) and all(".." not in pathlib.PurePosixPath(n).parts and not n.startswith(("/", "\\")) for n in names),"ZIP_NAMES")
        rows=[l.split("  ",1) for l in z.read("manifest.sha256").decode("utf-8-sig").splitlines()]
        require(len(rows)==len({n for h,n in rows}) and set(names)=={n for h,n in rows}|{"manifest.sha256"},"MANIFEST_COVERAGE")
        for h,n in rows:require(sha(z.read(n))==h,"MANIFEST_HASH")
        status=json.loads(z.read("status.json").decode("utf-8-sig"))
        source=sha(z.read("executed-source.ps1")) if "executed-source.ps1" in names else None
        return len(rows),status,source
def verify_capture_dir(path,pin,source_sha):
    p=pathlib.Path(path);d=p/"pkt-probe"
    data=(d/"ntp.pcapng").read_bytes();r=read(d/"ci-probe.json")
    result=check_capture(data,r)
    require(result["pass"] and result["epb"]>0,"ACTUAL_MATCHED_CAPTURE")
    # Independently verify version/mode for the exact same socket exchange.
    for link,frame,_,_ in pcap_frames(data):
        if link is None:continue
        u,_=udp_packet(link,frame)
        if not u:continue
        src,dst,sp,dp,h,n=u
        if len(h)<48:continue
        if (src,dst,sp,dp)==(r["local_ip"],r["peer_ip"],r["local_port"],123) and h[40:48].hex()==r["tx"]:
            require((h[0]>>3)&7==4 and h[0]&7==3,"REQUEST_VERSION_MODE")
        if (src,dst,sp,dp)==(r["peer_ip"],r["local_ip"],123,r["local_port"]) and h[24:32].hex()==r["tx"]:
            require((h[0]>>3)&7==4 and h[0]&7==4,"RESPONSE_VERSION_MODE")
    text=(d/"ntp.txt").read_text(encoding="utf-16")
    fields=retention(text)
    events=len(re.findall(r"\[Microsoft-Windows-PktMon\] PktGroupId\b",text))
    require(events==result["epb"],"ETL_PCAP_PACKET_COUNT_MISMATCH")
    evidence=read(d/"packet-evidence.json")
    require(evidence["blocks"]["epb"]==events and evidence["counters"]["known"] and evidence["counters"]["rx"]>0 and evidence["counters"]["tx"]>0,"COUNTER_PCAP_INCONSISTENT")
    stop=read(d/"capture-stop.json")
    require(stop["exit"]==0 and ("(No events lost)" in stop["stdout"] or "(손실된 이벤트 없음)" in stop["stdout"]),"CAPTURE_LOSS_STATUS")
    require(read(d/"capture-convert.json")["exit"]==0,"CONVERTER_EXIT")
    archives=list(p.rglob("*.zip"));require(len(archives)==21,"CI_ARCHIVE_COUNT")
    members=0;actual=0;runtime=False;empty=False
    for z in archives:
        n,s,h=verify_zip(z);members+=n
        require(s["owner_environment_acceptance"] is False and s["acceptance_status"]=="HOLD","FALSE_OWNER_ACCEPTANCE")
        if h is not None:
            require(h==source_sha and s["source_pin"]==pin and s["source_sha256"]==source_sha,"ACTUAL_RAW_SOURCE")
            actual+=1
        if "owner-runtime" in z.name:
            require(s["rollback"]=="VERIFIED" and s["config_unchanged"],"RUNTIME_RESTORE");runtime=True
        if "empty-pcap" in z.name:
            require(s["packet_analysis"]=="COUNTERS_NONZERO_PCAP_EMPTY_FAIL" and s["rollback"]=="VERIFIED","EMPTY_PCAP_FALSE_PASS");empty=True
    require(actual==1 and runtime and empty,"REQUIRED_ARCHIVES_MISSING")
    return {"scope":"CI_REFERENCE_ONLY","epb":events,"request_matches":result["request_matches"],"response_matches":result["response_matches"],"retention_candidate":fields,"archives":len(archives),"manifest_members":members,"source_sha256":source_sha,"pass":True}
def evaluate(receipt):
    require(receipt.get("schema")=="ch15.state-transition-release.v1","RECEIPT_SCHEMA")
    require(re.fullmatch(r"[0-9a-f]{40}",receipt.get("candidate_pin","")) is not None and re.fullmatch(r"[0-9a-f]{64}",receipt.get("candidate_sha256","")) is not None,"PIN_HASH")
    g=receipt.get("gates",{})
    require(set(g)==set(GATES),"GATE_SET")
    for key,v in g.items():
        require(v.get("status") in STATES and isinstance(v.get("evidence"),str) and bool(v["evidence"].strip()),"GATE_ENTRY_"+key)
    blocked=[k for k in GATES if g[k]["status"]!="PASS"]
    return {"decision":"RELEASE_READY" if not blocked else "RELEASE_HOLD","blocked":blocked,"candidate_pin":receipt["candidate_pin"]}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--artifact-dir");a.add_argument("--pin");a.add_argument("--sha256");a.add_argument("--receipt");a.add_argument("--require-release",action="store_true");a.add_argument("--output")
    x=a.parse_args()
    result=verify_capture_dir(x.artifact_dir,x.pin,x.sha256) if x.artifact_dir else evaluate(read(x.receipt))
    print(json.dumps(result,indent=2,ensure_ascii=True))
    if x.output:pathlib.Path(x.output).write_text(json.dumps(result,indent=2))
    if x.require_release and result.get("decision")!="RELEASE_READY":sys.exit(1)
