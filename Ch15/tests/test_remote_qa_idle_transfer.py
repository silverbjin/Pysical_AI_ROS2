"""Root-sealed raw evidence transfer and native archive/chunk validation."""
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"python"))
import remote_qa_phase_export as e
import remote_qa_idle_transfer as t
import remote_qa_guest_launch as l
import remote_qa_guest_gate as g
import remote_qa_fixed_controller as c
import remote_qa_watchdog as w
from test_remote_qa_windows_capture import INSTANCE,fixture_anchor
from test_remote_qa_guest_idle import GUARD,SOURCE
import remote_qa_guest_idle as idle

RID="a"*32
WSL=r"C:\Windows\System32\wsl.exe"


class TransferContract(unittest.TestCase):
    def test_fixed_operation_schema_and_chunk_hash(self):
        plan=l.fixed_plan("a"*40,"b"*64,RID,"idle",1000,1000)
        a=c.controller_argv(WSL,plan,"idle-chunk",["c"*64,"d"*64,"e"*64,"0"])
        self.assertEqual(a[-5:],["idle-chunk","c"*64,"d"*64,"e"*64,"0"])
        for offset in ("-1","01","1","999999999","0;id"):
            with self.assertRaises(ValueError):c.controller_argv(WSL,plan,"idle-chunk",["c"*64,"d"*64,"e"*64,offset])
        with self.assertRaises(ValueError):c.controller_argv(WSL,l.fixed_plan("a"*40,"b"*64,RID,"apply",1000,1000),"seal-idle",["c"*64])
        raw=b"example"
        rec={"archive_sha256":"e"*64,"archive_bytes":len(raw)}
        part={"archive_sha256":"e"*64,"offset":0,"bytes":len(raw),"chunk_sha256":e.sha(raw),
              "data":base64.b64encode(raw).decode("ascii")}
        self.assertEqual(t.decode_chunk(part,rec,0),raw)
        for patch in ({"offset":1},{"bytes":999},{"chunk_sha256":"0"*64},{"data":"!!!"}):
            with self.assertRaises(ValueError):t.decode_chunk(dict(part,**patch),rec,0)

    def test_synthetic_full_windows_coverage_is_recomputed_from_raw_bytes(self):
        # Synthetic parser test only; no real 600-second capture.
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"idle";p.mkdir()
            first=1_000_000_000;last=first+610_000_000_000
            count=(last-first)//50_000_000+1
            rows=[]
            for i in range(count):
                q=first+i*50_000_000
                rows.append({"scope":"windows","sim_time":None,"monotonic_ns":q,
                             "reads":{"realtime":{"m0":q-2,"m1":q-1,"value_ns":q+10**18}}})
            raw=b"".join(g.canonical(row) for row in rows)
            (p/"windows.jsonl").write_bytes(raw)
            anchors=[]
            for phase,base in (("before",first+100_000_000),("after",first+605_000_000_000)):
                for i in range(5):
                    q=base+i*1_000_000
                    anchors.append({"phase":phase,"qpc_before_ns":q,"qpc_after_ns":q+1000,
                                    "guest":fixture_anchor()["sample"],"exit":0})
            anchor_raw=b"".join(g.canonical(row) for row in anchors)
            (p/"anchors.jsonl").write_bytes(anchor_raw)
            rec={"scope":"RQA_WINDOWS_PHASE_CAPTURE_ONLY","request_id":RID,"instance":INSTANCE,"phase":"idle",
                 "samples":{"samples":count,"first_qpc_ns":first,"last_qpc_ns":last,
                            "duration_ns":last-first,"gaps":0,"wide_brackets":0,"sha256":e.sha(raw)},
                 "anchor_elapsed_lower_ns":anchors[5]["qpc_before_ns"]-anchors[0]["qpc_after_ns"],
                 "anchors_sha256":e.sha(anchor_raw),"coverage_candidate":True,"owner_environment_acceptance":False}
            w.marker(p,"windows-capture.json",rec)
            self.assertEqual(t.verify_windows_capture(p,rec,RID,INSTANCE),g.digest(rec))
            (p/"windows.jsonl").write_bytes(raw[:-1])
            with self.assertRaisesRegex(ValueError,"IDLE_WINDOWS_SAMPLE_HASH"):t.verify_windows_capture(p,rec,RID,INSTANCE)

    def test_archive_extra_member_and_tamper_rejected(self):
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w") as z:z.writestr("../unsafe",b"not allowed")
        raw=buf.getvalue()
        rec={"archive_sha256":e.sha(raw),"archive_bytes":len(raw),"entries_sha256":"a"*64}
        with self.assertRaisesRegex(ValueError,"EXPORT_ARCHIVE_FILE_SET"):e.verify_archive(raw,rec)
        with self.assertRaisesRegex(ValueError,"EXPORT_ARCHIVE_HASH"):e.verify_archive(raw+b"x",rec)


@unittest.skipUnless(sys.platform=="linux" and os.geteuid()==0,"actual root seal fixture")
class ActualIdleExport(unittest.TestCase):
    def test_real_idle_raw_files_root_sealed_and_host_verified(self):
        import pwd
        user=pwd.getpwnam("nobody")
        with tempfile.TemporaryDirectory(prefix="ch15-rqa-export-ci-",dir="/var/lib") as tmp:
            root=Path(tmp);guest=root/"idle";guest.mkdir(mode=0o700)
            guard=root/"fixture.py";guard.write_text(GUARD)
            idle._collect(guest,SOURCE,3,guard,"fixture")
            # Reproduce normal user output; actual collector owner is nonroot
            # in production, this test never changes an existing service.
            for p in (guest,*guest.rglob("*")):os.chown(p,user.pw_uid,user.pw_gid)
            plan=l.fixed_plan("a"*40,"b"*64,RID,"idle",user.pw_uid,user.pw_gid)
            arm="c"*64;terminal={"fixture":True};tsha=g.digest(terminal)
            with self.assertRaisesRegex(ValueError,"EXPORT_QUALIFICATION_COVERAGE"):
                e._seal(guest,root/"rejected",plan,arm,tsha)
            dest=root/"sealed"
            rec=e._seal(guest,dest,plan,arm,tsha,fixture=True)
            self.assertEqual(rec["scope"],"RQA_IDLE_EXPORT_FIXTURE")
            self.assertEqual((dest/e.ARCHIVE).stat().st_mode&0o777,0o600)
            with self.assertRaises(FileExistsError):e._seal(guest,dest,plan,arm,tsha,fixture=True)
            host=root/"host-capture";host.mkdir();phase=host/"idle";phase.mkdir()
            for name in ("windows.jsonl","anchors.jsonl","windows-capture.json"):(phase/name).write_text("fixture")
            def call(op,args):
                if op=="seal-idle":
                    self.assertEqual(args,[arm]);return rec
                self.assertEqual(op,"idle-chunk")
                return e.chunk(dest,plan,*args[:3],int(args[3]),fixture=True)
            result=t.transfer(phase,plan,arm,terminal,call,fixture=True)
            self.assertEqual(result["files"],len(e.FILES))
            self.assertEqual(result["scope"],"RQA_IDLE_TRANSFER_FIXTURE")
            for name in e.FILES:self.assertEqual((phase/name).read_bytes(),(guest/name).read_bytes())
            raw=(phase/"guest-idle.zip").read_bytes()
            self.assertEqual(e.sha(raw),rec["archive_sha256"])
            verified=e.verify_archive(raw,rec,fixture=True)
            self.assertEqual(len(verified),len(e.FILES))
            summary=json.loads(verified["guest-phase.json"])
            forged=dict(verified,**{"guest-phase.json":g.canonical(dict(summary,host_duration_ns=620_000_000_000))})
            with self.assertRaisesRegex(ValueError,"EXPORT_RAW_WINDOW"):e.verify_guest_phase(forged,fixture=True)
            with self.assertRaises(ValueError):t.transfer(phase,plan,arm,terminal,call,fixture=True)
            with self.assertRaises(ValueError):e.chunk(dest,plan,arm,tsha,rec["archive_sha256"],1,fixture=True)
            # Root must not follow a normal-user symlink or hardlink.
            victim=guest/"host.log";data=victim.read_bytes();victim.unlink()
            victim.symlink_to("/etc/passwd")
            with self.assertRaises((ValueError,OSError)):e._seal(guest,root/"symlink-rejected",plan,arm,tsha,fixture=True)
            victim.unlink();victim.write_bytes(data);os.chown(victim,user.pw_uid,user.pw_gid)
            extra=guest/"extra";os.link(victim,extra)
            with self.assertRaises(ValueError):e._seal(guest,root/"extra-rejected",plan,arm,tsha,fixture=True)
            extra.unlink()
            print("RQA_ACTUAL_IDLE_EXPORT_PASS files="+str(len(e.FILES))+" root_sealed=true hashes_verified=true short_not_qualified=true owner=false")


if __name__=="__main__":
    unittest.main()
