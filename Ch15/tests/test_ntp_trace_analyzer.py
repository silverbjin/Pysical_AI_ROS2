import pathlib,sys,struct,unittest,ipaddress
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"python"))
from ntp_trace_analyzer import analyze,pcap_frames
LOCAL="192.0.2.2";PEER="198.51.100.1"
def ntp(mode,tx=9,origin=0,li=0,st=2,v=4,rx=8):
    b=bytearray(48);b[0]=(li<<6)|(v<<3)|mode;b[1]=st
    b[24:32]=origin.to_bytes(8,"big");b[32:40]=rx.to_bytes(8,"big");b[40:48]=tx.to_bytes(8,"big")
    return bytes(b)
def packet(src,dst,p,sp=123,dp=123,ipv6=False,vlan=False):
    u=struct.pack("!HHHH",sp,dp,8+len(p),0)+p
    if ipv6:
        ip=struct.pack("!IHBB",6<<28,len(u),17,64)+ipaddress.ip_address(src).packed+ipaddress.ip_address(dst).packed
        et=b"\x86\xdd"
    else:
        ip=struct.pack("!BBHHHBBH",0x45,0,20+len(u),0,0,64,17,0)+ipaddress.ip_address(src).packed+ipaddress.ip_address(dst).packed
        et=b"\x08\x00"
    return bytes(12)+(b"\x81\x00\x00\x01" if vlan else b"")+et+ip+u
def block(t,b,e="<"):
    b+=bytes((-len(b))%4);n=len(b)+12
    return struct.pack(e+"II",t,n)+b+struct.pack(e+"I",n)
def capture(frames,e="<",link=1):
    out=block(0x0a0d0d0a,struct.pack(e+"IHHq",0x1a2b3c4d,1,0,-1),e)+block(1,struct.pack(e+"HHI",link,0,128),e)
    for f in frames:out+=block(6,struct.pack(e+"IIIII",0,0,0,len(f),len(f))+f,e)
    return out
class TestNtp(unittest.TestCase):
    def run_frames(self,fs):return analyze(capture(fs),[LOCAL],[PEER])
    def test_valid_and_duplicates(self):
        a=packet(LOCAL,PEER,ntp(3,tx=17));b=packet(PEER,LOCAL,ntp(4,origin=17))
        r=self.run_frames([a,a,b,b]);self.assertEqual(r["valid_header_candidates"],1);self.assertEqual(r["counts"]["duplicate_header"],2)
    def test_unmatched(self):
        r=self.run_frames([packet(LOCAL,PEER,ntp(3)),packet(PEER,LOCAL,ntp(4,origin=3))]);self.assertEqual(r["boundary"],"REQUEST_OBSERVED_NO_MATCHED_RESPONSE")
    def test_invalid(self):
        for p in [ntp(4,origin=9,li=3),ntp(4,origin=9,st=0),ntp(4,origin=9,st=16),ntp(4,origin=9,rx=0),ntp(4,origin=9,v=3)]:
            r=self.run_frames([packet(LOCAL,PEER,ntp(3)),packet(PEER,LOCAL,p)]);self.assertEqual(r["boundary"],"MATCHED_RESPONSE_INVALID_HEADER")
    def test_ephemeral(self):
        r=self.run_frames([packet(LOCAL,PEER,ntp(3),sp=56789)]);self.assertEqual(r["counts"]["ephemeral_or_other_port"],1)
    def test_ipv6_vlan_big_endian(self):
        a,b="2001:db8::1","2001:db8::2"
        r=analyze(capture([packet(a,b,ntp(3),ipv6=True,vlan=True),packet(b,a,ntp(4,origin=9),ipv6=True,vlan=True)],">"),[a],[b]);self.assertEqual(r["valid_header_candidates"],1)
    def test_truncated(self):
        r=self.run_frames([packet(LOCAL,PEER,ntp(3))[:-10]]);self.assertEqual(r["counts"]["short_ntp"],1)
        with self.assertRaises(ValueError):list(pcap_frames(capture([])[:-1]))
    def test_empty(self):
        self.assertEqual(self.run_frames([])["boundary"],"NO_VALID_REQUEST_OBSERVED")
        with self.assertRaises(ValueError):list(pcap_frames(b""))
    def test_unknown_link(self):
        r=analyze(capture([b"abc"],link=147),[LOCAL],[PEER]);self.assertEqual(r["counts"]["unsupported_linktype"],1)
    def test_wrong_direction(self):
        r=self.run_frames([packet(PEER,LOCAL,ntp(3)),packet(LOCAL,PEER,ntp(4,origin=9))]);self.assertEqual(r["counts"]["other"],2)
if __name__=="__main__":unittest.main()
