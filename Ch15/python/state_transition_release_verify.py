"""Independent native v3 capture and archived lifecycle witness. No W32Time mutation."""
import argparse, json, pathlib, re
from state_transition_release_gate import require, read, sha, retention, verify_zip
from ntp_capture_release_gate import check_capture
from ntp_trace_analyzer import pcap_frames, udp_packet

def verify_native(d, expected_version):
    d=pathlib.Path(d)
    data=(d/"ntp.pcapng").read_bytes();r=read(d/"ci-probe.json")
    result=check_capture(data,r)
    require(result["pass"] and result["epb"]>0,"ACTUAL_MATCHED_CAPTURE")
    versions={"request":set(),"response":set()}
    for link,frame,_,_ in pcap_frames(data):
        if link is None:continue
        u,_=udp_packet(link,frame)
        if not u:continue
        src,dst,sp,dp,h,n=u
        if len(h)<48:continue
        if (src,dst,sp,dp)==(r["local_ip"],r["peer_ip"],r["local_port"],123) and h[40:48].hex()==r["tx"] and h[0]&7==3:
            versions["request"].add((h[0]>>3)&7)
        if (src,dst,sp,dp)==(r["peer_ip"],r["local_ip"],123,r["local_port"]) and h[24:32].hex()==r["tx"] and h[0]&7==4:
            versions["response"].add((h[0]>>3)&7)
    require(versions["request"]==versions["response"]=={expected_version},"REQUEST_RESPONSE_VERSION_MISMATCH")
    text=(d/"ntp.txt").read_text(encoding="utf-16")
    fields=retention(text)
    events=len(re.findall(r"\[Microsoft-Windows-PktMon\] PktGroupId\b",text))
    require(events==result["epb"],"ETL_PCAP_PACKET_COUNT_MISMATCH")
    e=read(d/"packet-evidence.json")
    require(e["blocks"]["epb"]==events and e["counters"]["known"] and e["counters"]["rx"]>0 and e["counters"]["tx"]>0,"COUNTER_PCAP_INCONSISTENT")
    stop=read(d/"capture-stop.json")
    require(stop["exit"]==0 and ("(No events lost)" in stop["stdout"] or "(손실된 이벤트 없음)" in stop["stdout"]),"CAPTURE_LOSS_STATUS")
    require(read(d/"capture-convert.json")["exit"]==0,"CONVERTER_EXIT")
    plan=read(d/"capture-plan.json")
    require(plan["port"]==123 and plan["protocol"]=="UDP" and plan["packet_bytes"]==128 and plan["max_mb"]==64,"CAPTURE_SCOPE")
    return {"scope":"CI_REFERENCE_ONLY_NOT_W32TIME","version":expected_version,"epb":events,"request_matches":result["request_matches"],"response_matches":result["response_matches"],"retention_candidate":fields,"pass":True}
def verify_lifecycle(p,pin,source_sha):
    p=pathlib.Path(p);archives=list(p.rglob("*.zip"));require(len(archives)==21,"CI_ARCHIVE_COUNT")
    members=actual=0;runtime=empty=False
    for z in archives:
        n,s,h=verify_zip(z);members+=n
        require(s["owner_environment_acceptance"] is False and s["acceptance_status"]=="HOLD","FALSE_OWNER_ACCEPTANCE")
        if h is not None:
            require(h==source_sha and s["source_pin"]==pin and s["source_sha256"]==source_sha,"ACTUAL_RAW_SOURCE");actual+=1
        if "owner-runtime" in z.name:
            require(s["rollback"]=="VERIFIED" and s["config_unchanged"] and not s["external_offsets_pass"],"RUNTIME_RESTORE_OR_OFFSET_FALSE_PASS");runtime=True
        if "empty-pcap" in z.name:
            require(s["packet_analysis"]=="COUNTERS_NONZERO_PCAP_EMPTY_FAIL" and s["rollback"]=="VERIFIED","EMPTY_PCAP_FALSE_PASS");empty=True
    require(actual==1 and runtime and empty,"REQUIRED_ARCHIVES_MISSING")
    return {"scope":"REUSED_LIFECYCLE_ARTIFACTS","archives":len(archives),"manifest_members":members,"source_sha256":source_sha,"pass":True}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--native-dir");a.add_argument("--lifecycle-dir");a.add_argument("--version",type=int,choices=[3,4],default=3);a.add_argument("--pin");a.add_argument("--sha256");a.add_argument("--output")
    x=a.parse_args();r=verify_native(x.native_dir,x.version) if x.native_dir else verify_lifecycle(x.lifecycle_dir,x.pin,x.sha256)
    print(json.dumps(r,indent=2,ensure_ascii=True))
    if x.output:pathlib.Path(x.output).write_text(json.dumps(r,indent=2))
