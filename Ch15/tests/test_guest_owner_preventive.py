"""Actual owner state shape plus synthetic variants; no private raw values."""
import importlib.util,json,pathlib,tempfile,unittest,os,uuid
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("tx",ROOT/"scripts/guest_timesyncd_transaction.py")
tx=importlib.util.module_from_spec(spec);spec.loader.exec_module(tx)
PROFILE=json.loads((ROOT/"tests/fixtures/owner_environment/guest_profile.json").read_text())
class OwnerRegression(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.p=pathlib.Path(self.tmp.name)/"systemd-timesyncd.service";self.p.write_text("[Service]\nExecStart=/bin/sleep infinity\n[Install]\nWantedBy=sysinit.target\nAlias=dbus-org.freedesktop.timesync1.service\n")
        q=self.p.parent/(self.p.name+".d");q.mkdir();self.f=q/"wsl.conf";self.f.write_text("[Unit]\nConditionVirtualization=\n")
        self.s=dict(PROFILE["service"],FragmentPath=str(self.p),DropInPaths=str(self.f))
    def snapshot(self):
        with patch.object(tx,"state",return_value=self.s),patch.object(tx,"links",return_value={}):
            return tx.config()
    def test_owner_vendor_dropin_shape(self):
        c=self.snapshot();self.assertEqual(len(c["dropins"]),1);self.assertEqual(c["dropins"][0]["sha256"],tx.sha(self.f))
        self.assertEqual(set(tx.install_contract(c,tx.SERVICE)),{"sysinit.target.wants/"+tx.SERVICE,"dbus-org.freedesktop.timesync1.service"})
    def test_dropin_drift_blocks_restore(self):
        a=self.snapshot();self.f.write_text("[Unit]\nDescription=changed\n");b=self.snapshot()
        with patch.object(tx,"state",return_value=self.s),patch.object(tx,"config",return_value=b),patch.object(tx,"cmd") as c:
            with self.assertRaisesRegex(RuntimeError,"UNIT_CHANGED"):tx.restore({"config":a})
            c.assert_not_called()
    def test_install_also_blocks(self):
        self.f.write_text("[Install]\nAlso=chrony.service\n")
        with self.assertRaisesRegex(RuntimeError,"UNREVIEWED_INSTALL_DIRECTIVE"):tx.install_contract(self.snapshot(),tx.SERVICE)
    def test_runtime_links_block(self):
        c=self.snapshot();c["runtime_links"]={"a":"/foreign"}
        with self.assertRaisesRegex(RuntimeError,"ENABLE_LINK_SET"):tx.validate_links(c,tx.SERVICE)
    def test_custom_fragment_blocks_vendor(self):
        with self.assertRaisesRegex(RuntimeError,"NONVENDOR_FRAGMENT"):tx.vendor_provenance(self.snapshot(),tx.SERVICE)
    def test_backup_drift(self):
        c=self.snapshot();d=pathlib.Path(self.tmp.name);o={"config":c}
        tx.backup_files(d,o);tx.verify_backup(d,o)
        (d/"dropin-1.backup").write_text("tamper")
        with self.assertRaisesRegex(RuntimeError,"UNIT_BACKUP_SHA"):tx.verify_backup(d,o)
    def test_no_mutation_on_changed_baseline(self):
        with patch.object(tx,"fingerprint",return_value={"new":True}),patch.object(tx,"cmd") as c:
            with self.assertRaisesRegex(RuntimeError,"BASELINE_CHANGED"):tx.apply({"instance":{}})
            c.assert_not_called()
    @unittest.skipUnless(os.environ.get("CH15_NATIVE_ISOLATED_QA")=="1" and os.geteuid()==0,"isolated hosted Linux only")
    def test_native_dropin_lifecycle(self):
        name="ch15-qa-"+uuid.uuid4().hex+".service";path=pathlib.Path("/etc/systemd/system")/name
        drop=path.parent/(name+".d");self.assertFalse(path.exists());self.assertFalse(drop.exists())
        try:
            path.write_text("[Unit]\nDescription=Ch15 isolated QA\n[Service]\nExecStart=/bin/sleep infinity\n[Install]\nWantedBy=multi-user.target\n")
            drop.mkdir();(drop/"wsl.conf").write_text("[Service]\nRestart=no\n")
            tx.cmd(["systemctl","daemon-reload"]);tx.cmd(["systemctl","enable","--now",name])
            original=tx.prepare(name)
            self.assertEqual(len(original["config"]["dropins"]),1)
            self.assertTrue(tx.disabled(tx.apply(original,name)))
            self.assertTrue(tx.active(tx.restore(original,name)))
            self.assertEqual(tx.config(name),original["config"])
            print("NATIVE_DROPIN_EXACT_RESTORE_PASS",flush=True)
        finally:
            tx.cmd(["systemctl","disable","--now",name],check=False);path.unlink(missing_ok=True)
            (drop/"wsl.conf").unlink(missing_ok=True);drop.rmdir();tx.cmd(["systemctl","daemon-reload"])
            self.assertFalse(tx.links(name));self.assertFalse(path.exists())
if __name__=="__main__":unittest.main()
