"""Offline packet evidence analysis: PCAPNG, no network, no clock writes.
A matching NTP response is a protocol candidate, not W32Time acceptance.
"""
import argparse, collections, hashlib, ipaddress, json, pathlib, struct, zipfile
MAX_BYTES = 64 * 1024 * 1024

def pcap_frames(data):
    if len(data) > MAX_BYTES:
        raise ValueError("capture too large")
    at=0; endian=None; interfaces=[]; stats=collections.Counter()
    while at < len(data):
        if at+12 > len(data): raise ValueError("truncated block header")
        if data[at:at+4] == b"\x0a\x0d\x0d\x0a":
            bom=data[at+8:at+12]
            endian={b"\x4d\x3c\x2b\x1a":"<",b"\x1a\x2b\x3c\x4d":">"}.get(bom)
            if endian is None: raise ValueError("invalid byte order")
            interfaces=[]
        if endian is None: raise ValueError("section missing")
        typ,n=struct.unpack_from(endian+"II",data,at)
        if n<12 or n%4 or at+n>len(data) or struct.unpack_from(endian+"I",data,at+n-4)[0]!=n:
            raise ValueError("invalid PCAPNG block size")
        body=data[at+8:at+n-4]
        if typ==0x0A0D0D0A:
            if len(body)<16: raise ValueError("short section")
        elif typ==1:
            if len(body)<8: raise ValueError("short interface")
            interfaces.append(struct.unpack_from(endian+"H",body)[0])
        elif typ==6:
            if len(body)<20: raise ValueError("short EPB")
            idx,hi,lo,cap,orig=struct.unpack_from(endian+"IIIII",body)
            if idx>=len(interfaces) or cap>orig or 20+((cap+3)//4)*4>len(body):
                raise ValueError("invalid EPB")
            stats["epb"]+=1
            yield interfaces[idx],body[20:20+cap],orig,stats
        elif typ in (2,3):
            stats["unsupported_packet_blocks"]+=1
        at+=n
    if endian is None: raise ValueError('section missing')
    # Emit stats even for a valid empty trace.
    yield None,b"",0,stats

def udp_packet(link,frame):
    """Return tuple and payload or reason. No IP fragment reassembly."""
    if link==1:
        if len(frame)<14: return None,"short_ethernet"
        et=int.from_bytes(frame[12:14],"big"); p=14
        for _ in range(4):
            if et not in (0x8100,0x88a8,0x9100): break
            if len(frame)<p+4:return None,"short_vlan"
            et=int.from_bytes(frame[p+2:p+4],"big");p+=4
        if et not in (0x0800,0x86dd):return None,"non_ip"
        b=frame[p:]
    elif link in (101,228,229):b=frame
    else:return None,"unsupported_linktype"
    if not b:return None,"short_ip"
    version=b[0]>>4
    if version==4:
        if len(b)<20:return None,"short_ipv4"
        h=(b[0]&15)*4; total=int.from_bytes(b[2:4],"big")
        if h<20 or total<h+8 or len(b)<h:return None,"invalid_ipv4"
        if int.from_bytes(b[6:8],"big")&0x3fff:return None,"ipv4_fragment"
        if b[9]!=17:return None,"non_udp"
        src=str(ipaddress.ip_address(b[12:16]));dst=str(ipaddress.ip_address(b[16:20]))
        end=total
    elif version==6:
        if len(b)<40:return None,"short_ipv6"
        end=40+int.from_bytes(b[4:6],"big"); proto=b[6];h=40
        src=str(ipaddress.ip_address(b[8:24]));dst=str(ipaddress.ip_address(b[24:40]))
        for _ in range(8):
            if proto==17:break
            if proto==44:return None,"ipv6_fragment"
            if proto not in (0,43,60,51):return None,"unsupported_ipv6_next_header"
            if len(b)<h+2:return None,"short_ipv6_extension"
            nex=b[h]; size=(b[h+1]+2)*4 if proto==51 else (b[h+1]+1)*8
            h+=size;proto=nex
        if proto!=17:return None,"unsupported_ipv6_chain"
    else:return None,"unknown_ip"
    if end<h+8 or len(b)<h+8:return None,"short_udp"
    sp,dp,n,_=struct.unpack_from("!HHHH",b,h)
    if n<8 or h+n>end:return None,"invalid_udp_length"
    # Need only the fixed NTP header; extensions may be truncated intentionally.
    payload=b[h+8:min(h+n,len(b))]
    return (src,dst,sp,dp,payload,n-8),None

def analyze(data, local_ips=(), peer_ips=()):
    local={str(ipaddress.ip_address(x.split("%")[0])) for x in local_ips}
    peers={str(ipaddress.ip_address(x.split("%")[0])) for x in peer_ips}
    counts=collections.Counter(); req={}; responses=[]; unique=set(); capture={}
    for link,frame,orig,stats in pcap_frames(data):
        capture=dict(stats)
        if link is None:continue
        u,reason=udp_packet(link,frame)
        if reason:counts[reason]+=1;continue
        src,dst,sp,dp,p,n=u
        if 123 not in (sp,dp):counts["outside_udp123"]+=1;continue
        if sp!=123 or dp!=123:counts["ephemeral_or_other_port"]+=1;continue
        if len(p)<48 or n<48:counts["short_ntp"]+=1;continue
        li=p[0]>>6; vn=(p[0]>>3)&7; mode=p[0]&7; st=p[1]
        origin=p[24:32].hex(); receive=p[32:40].hex(); tx=p[40:48].hex()
        direction="request" if src in local and dst not in local and mode==3 else "response" if dst in local and src not in local and mode==4 else "other"
        key=(src,dst,sp,dp,p[:48])
        if key in unique:counts["duplicate_header"]+=1;continue
        unique.add(key)
        counts[direction]+=1
        entry={"packet_index":capture.get("epb"),"src":src,"dst":dst,"version":vn,"mode":mode,"li":li,"stratum":st,
               "origin":origin,"receive":receive,"transmit":tx,"peer_dns_match":(dst if direction=="request" else src) in peers}
        if direction=="request":
            if vn not in (3,4) or tx=="0"*16:counts["invalid_request"]+=1;continue
            req[(src,dst,tx)]=entry
        elif direction=="response":
            reasons=[]
            if vn not in (3,4):reasons.append("version")
            if li==3:reasons.append("unsynchronized_server")
            if st==0:reasons.append("kiss_of_death_or_unspecified")
            elif st>15:reasons.append("invalid_stratum")
            if receive=="0"*16 or tx=="0"*16:reasons.append("zero_timestamp")
            match=req.get((dst,src,origin))
            if match is None:reasons.append("no_prior_matching_request")
            elif vn!=match["version"]:reasons.append("version_mismatch")
            entry.update(matched_request=match is not None,valid_fixed_header_candidate=not reasons,reasons=reasons)
            responses.append(entry)
    matched=[x for x in responses if x["matched_request"]]
    valid=[x for x in matched if x["valid_fixed_header_candidate"]]
    boundary=("MATCHED_VALID_HEADER_RESPONSE_OBSERVED" if valid else
              "MATCHED_RESPONSE_INVALID_HEADER" if matched else
              "REQUEST_OBSERVED_NO_MATCHED_RESPONSE" if req else
              "NO_VALID_REQUEST_OBSERVED")
    return {"boundary":boundary,"capture_blocks":capture,"counts":dict(counts),
            "requests":list(req.values()),"responses":responses,"valid_header_candidates":len(valid),
            "limitations":["NIC-level observation, not PID attribution or W32Time acceptance",
              "absence is not proof of absence: capture loss/rotation/unsupported framing/other components possible",
              "header checks only, no authentication, checksum validation or full NTP selection policy",
              "duplicate header suppression; packet order used, no wall-clock RTT inference"],
            "owner_environment_acceptance":False}

def verify_archive(path):
    path=pathlib.Path(path)
    if hashlib.sha256(path.read_bytes()).hexdigest()!=path.with_suffix(path.suffix+".sha256").read_text(encoding="utf-8-sig").split()[0]:
        raise ValueError("outer hash mismatch")
    with zipfile.ZipFile(path) as z:
        infos=[x for x in z.infolist() if not x.is_dir()]
        names=[x.filename for x in infos]
        if len(names)!=len(set(names)) or any(x.file_size>MAX_BYTES for x in infos):raise ValueError("archive size/duplicate")
        entries=[x.split("  ",1) for x in z.read("manifest.sha256").decode("utf-8-sig").splitlines()]
        if len(entries)!=len({n for _,n in entries}) or set(names)!={n for _,n in entries}|{"manifest.sha256"}:raise ValueError("manifest coverage")
        for h,n in entries:
            if hashlib.sha256(z.read(n)).hexdigest()!=h:raise ValueError("manifest hash: "+n)
        def read(n):return json.loads(z.read(n).decode("utf-8-sig"))
        s=read("status.json"); r=read("source-receipt.json")
        if hashlib.sha256(z.read("executed-source.ps1")).hexdigest()!=r["sha256"] or r["sha256"]!=s["source_sha256"] or r["pin"]!=s["source_pin"]:raise ValueError("source mismatch")
        if "ntp.pcapng" not in names:return {"status":s,"boundary":"CAPTURE_NOT_AVAILABLE","manifest_count":len(entries)}
        def arr(x):return x if isinstance(x,list) else [x] if x else []
        local=[x["IPAddress"] for x in arr(read("local-addresses.json"))]
        peers=[x["IPAddress"] for x in arr(read("peer-dns.json"))]
        result=analyze(z.read("ntp.pcapng"),local,peers)
        result.update(status=s,manifest_count=len(entries),capture_sha256=hashlib.sha256(z.read("ntp.pcapng")).hexdigest())
        return result

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("archive",type=pathlib.Path);a=p.parse_args()
    print(json.dumps(verify_archive(a.archive),indent=2,ensure_ascii=True))
