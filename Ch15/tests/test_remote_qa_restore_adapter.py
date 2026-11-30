"""Fixed restore transport contract, with fake transport only in tests."""
import hashlib
import json
import ntpath
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"python"))
import remote_qa_recovery_journal as j
try:
    import remote_qa_restore_adapter as a
except ModuleNotFoundError:
    a=None

class RestoreAdapterTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(a,"restore adapter missing")
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)
        self.install=self.root/"protected"
        self.source=self.install/"bundle/scripts/guest_timesyncd_transaction.py"
        self.source.parent.mkdir(parents=True)
        self.source.write_bytes(b"fixture source")
        (self.install/"remote_qa_bundle_manifest.json").write_bytes(b"fixture manifest")
        self.src_hash=hashlib.sha256(self.source.read_bytes()).hexdigest()
        self.baseline={"state":{"LoadState":"loaded","ActiveState":"active","SubState":"running","UnitFileState":"enabled","MainPID":"10"},
            "config":{"fragment_record":{"sha256":hashlib.sha256(b"vendor unit").hexdigest()},"dropins":[{"sha256":hashlib.sha256(b"vendor dropin").hexdigest()}]},
            "protected":{"clocksource":"hyperv_clocksource_tsc_page"},"instance":{"boot_id":"a","pid1_start_ticks":"10"},
            "provenance":[],"install_links":[]}
        self.raw=json.dumps(self.baseline).encode("ascii")
        self.p=j.arm(self.root,"a"*32,hashlib.sha256(self.raw).hexdigest())
        j.advance(self.p,"APPROVAL_CONSUMED");j.advance(self.p,"MUTATION_POSSIBLE")
        self.guest=self.p/"guest";self.guest.mkdir()
        (self.guest/"original.json").write_bytes(self.raw)
        (self.guest/"unit-file.backup").write_bytes(b"vendor unit")
        (self.guest/"dropin-1.backup").write_bytes(b"vendor dropin")
        (self.guest/"apply-attempt.json").write_text(json.dumps({"attempted":True,"instance":self.baseline["instance"]}),encoding="ascii")
        self.calls=[]
        self.record=j.read(self.p)
        (self.p/"restore-attempt.json").write_text(json.dumps({"request_id":self.record["request_id"],"baseline_sha256":self.record["baseline_sha256"]}),encoding="ascii")
        self.patch=patch.object(a,"TRANSACTION_SHA256",self.src_hash)
        self.patch.start();self.addCleanup(self.patch.stop)
    def transport(self,args,timeout):
        self.calls.append((args,timeout))
        if args[4:7]==["/usr/bin/wslpath","-a","-u"]:
            path=self.linux_path(args[-1])
            return dict(returncode=0,stdout=path+"\n",stderr="",timed_out=False,truncated=False)
        if args[-2]=="restore":
            self.write_restored()
            return dict(returncode=0,stdout="",stderr="",timed_out=False,truncated=False)
        self.fail("unexpected transport")
    def linux_path(self,path):
        drive,tail=ntpath.splitdrive(path)
        return "/mnt/"+(drive[0].lower() if drive else "c")+("/"+tail.replace("\\","/").lstrip("/"))
    def write_restored(self,**updates):
        receipt={"restoration":"VERIFIED","state":dict(self.baseline["state"],MainPID="20"),
                 "config":self.baseline["config"],"protected":self.baseline["protected"]}
        receipt.update(updates)
        (self.guest/"restored.json").write_text(json.dumps(receipt),encoding="ascii")
    def invoke(self,quiescent=True,transport=None):
        with patch.object(a,"verify_pinned_bundle",return_value=12):
            return a._restore(self.install,self.p,self.record,"C:/Windows/System32/wsl.exe",
                lambda:quiescent,transport or self.transport)
    def test_only_fixed_restore_argv_and_receipt(self):
        v=self.invoke()
        self.assertEqual(v["restoration"],"VERIFIED")
        self.assertEqual(v["baseline_sha256"],self.record["baseline_sha256"])
        self.assertEqual(v["evidence_sha256"],hashlib.sha256((self.guest/"restored.json").read_bytes()).hexdigest())
        self.assertEqual(len(self.calls),3)
        args,timeout=self.calls[-1]
        self.assertEqual(args,["C:/Windows/System32/wsl.exe","--distribution","Ubuntu-24.04","--user","root","--exec",
            "/usr/bin/python3","-I","-B",self.linux_path(str(self.source)),"restore",self.linux_path(str(self.guest))])
        self.assertEqual(timeout,120)
    def test_rejects_no_quiescence_or_tamper_before_transport(self):
        with self.assertRaisesRegex(ValueError,"OWNED_CHILDREN_NOT_QUIESCENT"):self.invoke(False)
        self.source.write_bytes(b"tamper")
        with self.assertRaisesRegex(ValueError,"TRANSACTION_HASH"):self.invoke()
        self.assertEqual(self.calls,[])
    def test_missing_owned_mutation_marker(self):
        (self.guest/"apply-attempt.json").unlink()
        with self.assertRaises(OSError):self.invoke()
        self.assertEqual(self.calls,[])
    def test_changed_baseline_or_backup_blocked(self):
        (self.guest/"unit-file.backup").write_bytes(b"wrong")
        with self.assertRaisesRegex(ValueError,"BACKUP_HASH"):self.invoke()
        (self.guest/"unit-file.backup").write_bytes(b"vendor unit")
        (self.guest/"original.json").write_bytes(self.raw+b" ")
        with self.assertRaisesRegex(ValueError,"BASELINE_HASH"):self.invoke()
        self.assertEqual(self.calls,[])
    def test_restore_receipt_must_match_protected_and_config(self):
        def broken(args,timeout):
            result=self.transport(args,timeout)
            if args[-2]=="restore":self.write_restored(protected={"changed":True})
            return result
        with self.assertRaisesRegex(ValueError,"RESTORE_RECEIPT"):self.invoke(transport=broken)
        self.assertTrue((self.guest/"restored.json").exists())
        with self.assertRaisesRegex(ValueError,"PREVIOUS_RESTORE"):self.invoke()
    def test_timeout_or_bad_path_no_retry(self):
        def bad(args,timeout):
            if args[-2]=="restore":
                return dict(returncode=None,stdout="",stderr="",timed_out=True,truncated=False)
            return self.transport(args,timeout)
        def invalid(args,timeout):
            return dict(returncode=0,stdout="/tmp/other.py"+"\n",stderr="",timed_out=False,truncated=False)
        with self.assertRaisesRegex(ValueError,"WSL_PATH"):self.invoke(transport=invalid)
        with self.assertRaisesRegex(RuntimeError,"RESTORE_TRANSPORT"):self.invoke(transport=bad)
        self.assertEqual(len(self.calls),2)
        with self.assertRaisesRegex(ValueError,"PREVIOUS_RESTORE"):self.invoke()
        self.assertEqual(len(self.calls),2)
    def test_no_remote_cli(self):
        self.assertFalse(hasattr(a,"main"))

if __name__=="__main__":
    unittest.main()
