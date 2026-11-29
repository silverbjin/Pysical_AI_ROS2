"""Independent capture witness and release gate. No host mutation."""
import json,pathlib,sys
from ntp_trace_analyzer import pcap_frames,udp_packet
def check_capture(data,r):
    req=rep=0;stats={};rx_header_errors=[]
    for link,frame,orig,counts in pcap_frames(data):
        stats=dict(counts)
        if link is None:continue
        u,reason=udp_packet(link,frame)
        if reason:continue
        src,dst,sp,dp,p,n=u
        if len(p)<48:continue
        if (src,dst,sp,dp)==(r["local_ip"],r["peer_ip"],r["local_port"],123) and p[0]&7==3 and p[40:48].hex()==r["tx"]:req+=1
        if (src,dst,sp,dp)==(r["peer_ip"],r["local_ip"],123,r["local_port"]) and p[0]&7==4 and p[24:32].hex()==r["tx"] and p[40:48].hex()==r["response_tx"]:
            rep+=1
            if p[0]>>6==3 or not 1<=p[1]<=15 or p[32:40]==bytes(8) or p[40:48]==bytes(8):rx_header_errors.append("invalid_header")
    ok=bool(r.get("matched_socket_response") and req and rep and not rx_header_errors and stats.get("epb",0)>0 and not stats.get("unsupported_packet_blocks",0))
    return {"scope":"CI_EPHEMERAL_PORT_ONLY","epb":stats.get("epb",0),"request_matches":req,"response_matches":rep,"header_errors":rx_header_errors,"pass":ok}
if __name__=="__main__":
    data=pathlib.Path(sys.argv[1]).read_bytes();r=json.loads(pathlib.Path(sys.argv[2]).read_text())
    result=check_capture(data,r)
    print(json.dumps(result))
    pathlib.Path(sys.argv[3]).write_text(json.dumps(result,indent=2))
    if not result["pass"]:raise SystemExit("REAL_PACKET_EVIDENCE_GATE_FAIL")
