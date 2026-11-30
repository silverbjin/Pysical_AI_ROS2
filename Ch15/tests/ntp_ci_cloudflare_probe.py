"""CI-only one real, non-mutating NTP exchange from an ephemeral source port."""
import json, pathlib, socket, struct, sys, time
path=pathlib.Path(sys.argv[1])
r={"scope":"CI_REFERENCE_PROBE_NOT_W32TIME","host":"time.cloudflare.com","request_version":3}
try:
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        s.settimeout(10)
        s.connect((r["host"],123))
        r["local_ip"],r["local_port"]=s.getsockname()
        r["peer_ip"],r["peer_port"]=s.getpeername()
        ns=time.time_ns()
        tx=struct.pack("!II",(ns//10**9+2208988800)&0xffffffff,((ns%10**9)<<32)//10**9)
        packet=bytes([0x1b])+bytes(39)+tx
        r["tx"]=tx.hex();s.send(packet)
        answer=s.recv(2048);r["response_bytes"]=len(answer)
        r["response_origin"]=answer[24:32].hex()
        r["response_tx"]=answer[40:48].hex()
        r["response_mode"]=answer[0]&7 if answer else -1
        r["response_version"]=(answer[0]>>3)&7 if answer else -1
        r["matched_socket_response"]=len(answer)>=48 and answer[24:32]==tx and r["response_mode"]==4 and r["response_version"]==3
except OSError as e:r["error"]=str(e)
path.write_text(json.dumps(r,indent=2),encoding="utf-8")
print(json.dumps(r))
if not r.get("matched_socket_response"):raise SystemExit("CI_REFERENCE_RESPONSE_NOT_OBSERVED")
