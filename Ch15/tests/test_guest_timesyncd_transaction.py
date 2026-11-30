import importlib.util,os,pathlib,unittest,uuid
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("guest",ROOT/"scripts/guest_timesyncd_transaction.py")
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
class TestGuest(unittest.TestCase):
    def test_exact_active_and_disabled(self):
        s=dict(LoadState="loaded",ActiveState="active",SubState="running",UnitFileState="enabled",MainPID="12")
        self.assertTrue(g.active(s));self.assertFalse(g.disabled(s))
        s.update(ActiveState="inactive",SubState="dead",UnitFileState="disabled",MainPID="0")
        self.assertTrue(g.disabled(s));self.assertFalse(g.active(s))
    def test_platform_rejects_non_wsl(self):
        with self.assertRaises(RuntimeError):g.platform_check()
    def test_reject_foreign_link(self):
        a=dict(fragment="/unit",sha256="a",links={"known":"target"},runtime_links={},fragment_record={},dropins=[],unit_file_state="enabled")
        b=dict(a,links={"foreign":"target"})
        with patch.object(g,"state",return_value={"UnitFileState":"disabled","ActiveState":"inactive"}),patch.object(g,"config",return_value=b),patch.object(g,"cmd") as c:
            with self.assertRaisesRegex(RuntimeError,"FOREIGN_LINK"):g.restore({"config":a})
            c.assert_not_called()
    def test_reject_changed_fragment(self):
        a=dict(fragment="/unit",sha256="a",links={},runtime_links={},fragment_record={},dropins=[],unit_file_state="enabled")
        with patch.object(g,"state",return_value={}),patch.object(g,"config",return_value=dict(a,sha256="b")),patch.object(g,"cmd") as c:
            with self.assertRaisesRegex(RuntimeError,"UNIT_CHANGED"):g.restore({"config":a})
            c.assert_not_called()
    @unittest.skipUnless(os.environ.get("CH15_NATIVE_ISOLATED_QA")=="1" and os.geteuid()==0,"isolated hosted Linux only")
    def test_native_service(self):
        name="ch15-qa-"+uuid.uuid4().hex+".service"
        path=pathlib.Path("/etc/systemd/system")/name
        self.assertFalse(path.exists())
        try:
            path.write_text("[Unit]\nDescription=Ch15 isolated QA\n[Service]\nExecStart=/bin/sleep infinity\n[Install]\nWantedBy=multi-user.target\n")
            g.cmd(["systemctl","daemon-reload"])
            g.cmd(["systemctl","enable","--now",name])
            original=g.prepare(name,{"multi-user.target.wants/"+name})
            self.assertTrue(g.disabled(g.apply(original,name)))
            self.assertTrue(g.active(g.restore(original,name)))
            self.assertEqual(g.config(name),original["config"])
            print("NATIVE_ISOLATED_SYSTEMD_RESTORE_PASS",flush=True)
        finally:
            g.cmd(["systemctl","disable","--now",name],check=False)
            path.unlink(missing_ok=True)
            g.cmd(["systemctl","daemon-reload"])
            self.assertFalse(path.exists())
            self.assertFalse(g.links(name))
if __name__=="__main__":unittest.main()
