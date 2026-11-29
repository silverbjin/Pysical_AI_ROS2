"""Native fixture verification of real WSL readiness command boundary."""
import hashlib
import os
import json
import pathlib
import ntpath
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"python"))
import remote_qa_wsl_backend as b
import remote_qa_runner as runner

def sha(data):return hashlib.sha256(data).hexdigest()
def good(out=""):return dict(returncode=0,stdout=out,stderr="",timed_out=False,truncated=False)
class ReadinessTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)
        self.install=self.root/"install";self.install.mkdir()
        self.out=self.root/"readiness";self.out.mkdir()
        self.bundle=self.install/"bundle";self.bundle.mkdir()
        self.calls=[]
        self.unit=b"fixture unit";self.drop=b"fixture drop"
        self.hashes=(sha(self.unit),sha(self.drop))
        self.patch=patch.object(b,"VENDOR",self.hashes);self.patch.start();self.addCleanup(self.patch.stop)
        self.bundle_patch=patch.object(b,"check_bundle",return_value=self.bundle);self.bundle_patch.start();self.addCleanup(self.bundle_patch.stop)
        self.id="a"*32
        self.instance={"boot_id":"a","pid1_start_ticks":"10"}
        self.links={"sysinit.target.wants/systemd-timesyncd.service":"../unit","dbus-org.freedesktop.timesync1.service":"../unit"}
        self.state={"LoadState":"loaded","ActiveState":"active","SubState":"running","UnitFileState":"enabled","MainPID":"10"}
        def rec(path,digest):return dict(path=path,sha256=digest,uid=0,gid=0,mode=0o644)
        self.config=dict(fragment=runner.UNIT,sha256=self.hashes[0],fragment_record=rec(runner.UNIT,self.hashes[0]),
            dropins=[rec(runner.DROP,self.hashes[1])],links=self.links,runtime_links={})
        self.prov=[dict(package=p,version=v,sha256=h) for (p,v),h in zip(b.EXPECTED_PACKAGES.items(),self.hashes)]
        self.protected={"hv_timesync_implicit":"Y","clocksource":"fixture"}
        self.base=dict(state=self.state,config=self.config,instance=self.instance,protected=self.protected,provenance=self.prov,install_links=list(self.links))
    def write(self,name,obj):
        (self.out/self.id/"guest"/name).write_text(json.dumps(obj),encoding="ascii")
    def transport(self,args,timeout):
        self.calls.append((args,timeout))
        if args[4:7]==["/usr/bin/wslpath","-a","-u"]:
            drive,tail=ntpath.splitdrive(args[-1])
            return good("/mnt/"+(drive[0].lower() if drive else "c")+"/"+tail.replace("\\","/").lstrip("/")+"\n")
        if "/usr/bin/ps" in args:return good("1 0 0 systemd\n23 1 1000 bash\n")
        if "/usr/bin/docker" in args:return good()
        action=args[-2]
        if action=="preflight":
            self.write("guest-preflight.json",dict(ok=True,instance=self.instance,checks={k:dict(ok=True,result=v) for k,v in (("docker_image",{"digest":runner.IMAGE}),("no_active_containers",True),("cc","cc"),("python3","Python"),("bash","bash"),("timeout","timeout"),("service",self.state),("disk_free",1000))}))
        elif action=="prepare":
            g=self.out/self.id/"guest"
            (g/"unit-file.backup").write_bytes(self.unit)
            (g/"dropin-1.backup").write_bytes(self.drop)
            self.write("original.json",self.base)
            self.write("preflight-inventory.json",dict(schema="ch15.guest.inventory.v2",instance=self.instance,blockers=[],
                checks={k:dict(ok=True,result=v) for k,v in (("state",self.state),("effective_unit","fixture"),("systemd_version","255"),("config",self.config),("protected",self.protected),("vendor_provenance",self.prov),("install_contract",list(self.links)))}))
        else:self.fail("unexpected action "+action)
        return good()
    def run_case(self,transport=None):return b.prepare_readonly(self.install,self.out,self.id,"W",transport or self.transport)
    def test_real_command_binding_readiness_never_authorizes_mutation(self):
        v=self.run_case()
        self.assertEqual(v["decision"],"HOLD_OPERATOR_REVIEW")
        self.assertFalse(v["mutation_authorized"])
        self.assertFalse(v["after"]["workload_census_verified"])
        self.assertIsNone(v["after"]["unrelated_guest_workloads"])
        self.assertEqual(v["baseline_sha256"],sha((self.out/self.id/"guest/original.json").read_bytes()))
        self.assertEqual([a[-2] for a,t in self.calls if "/usr/bin/python3" in a],["preflight","prepare"])
        self.assertEqual(len(self.calls),8)
        self.assertNotIn("--user",self.calls[4][0])
        self.assertIn("root",self.calls[5][0])
        with self.assertRaises(FileExistsError):self.run_case()
    def test_active_container_refused_before_prepare(self):
        def transport(a,t):
            if "/usr/bin/docker" in a:return good("0123456789ab\n")
            return self.transport(a,t)
        with self.assertRaisesRegex(ValueError,"ACTIVE_CONTAINERS"):self.run_case(transport)
        self.assertFalse(any("/usr/bin/python3" in a for a,t in self.calls))
    def test_missing_or_transport_placeholder_rejected(self):
        for val in ("Sin salida","not-a-container"):
            with self.assertRaisesRegex(ValueError,"DOCKER_CENSUS_FORMAT"):
                b.process_census("W",lambda a,t:good("1 0 0 systemd\n" if "/usr/bin/ps" in a else val))
    def test_snapshot_tamper_and_protected_state_drift(self):
        self.run_case()
        g=self.out/self.id/"guest"
        (g/"unit-file.backup").write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError,"BACKUP_HASH"):b.read_snapshot(g)
        (g/"unit-file.backup").write_bytes(self.unit)
        self.base["protected"]={"hv_timesync_implicit":"N"}
        self.write("original.json",self.base)
        with self.assertRaisesRegex(ValueError,"INVENTORY_DRIFT"):b.read_snapshot(g)
    def test_fixed_qualification_plan_not_executed(self):
        self.assertEqual(b.restart_argv("W"),["W","--terminate","Ubuntu-24.04"])
        self.assertEqual(b.collector_argv("P",self.bundle,self.out)[-7:],["620","-OutputRoot",str(self.out),"-SourcePin",b.PIN,"-Mode","qualification"])
        with self.assertRaisesRegex(ValueError,"GUEST_ACTION"):b.guest_argv("W","S","D","shell")
        self.assertEqual(self.calls,[])


    def test_incomplete_inventory_or_preflight_cannot_pass(self):
        self.run_case()
        g=self.out/self.id/"guest"
        inv=json.loads((g/"preflight-inventory.json").read_text())
        pre=json.loads((g/"guest-preflight.json").read_text())
        self.write("preflight-inventory.json",dict(inv,checks={}))
        with self.assertRaisesRegex(ValueError,"ROOT_INVENTORY_CHECK"):b.read_snapshot(g)
        self.write("preflight-inventory.json",inv)
        self.write("guest-preflight.json",dict(pre,checks={}))
        with self.assertRaisesRegex(ValueError,"NORMAL_PREFLIGHT"):b.read_snapshot(g)


    @unittest.skipUnless(os.name=="nt","native Windows path test")
    def test_native_readiness_without_programfiles_pwsh(self):
        # Reproduce owner's exact dependency boundary, using real NTFS files.
        local=self.root/"local";program=self.root/"program";system=self.root/"windows"
        (program/"Ch15RemoteQA").mkdir(parents=True)
        (local/"Ch15RemoteQA/qualification-readiness").mkdir(parents=True)
        (system/"System32").mkdir(parents=True)
        (system/"System32/wsl.exe").write_bytes(b"fixture only")
        self.assertFalse((program/"PowerShell/7/pwsh.exe").exists())
        with patch.dict(os.environ,{"ProgramData":str(program),"LOCALAPPDATA":str(local),
            "SystemRoot":str(system),"ProgramFiles":str(program)}):
            install,root,wsl=b.fixed_paths()
        self.assertEqual(install,program/"Ch15RemoteQA")
        self.assertEqual(root,local/"Ch15RemoteQA/qualification-readiness")
        self.assertEqual(wsl,str(system/"System32/wsl.exe"))


    @unittest.skipUnless(os.name=="nt","native Windows entrypoint test")
    def test_native_local_entrypoint_and_failure_receipt_without_pwsh(self):
        import contextlib
        import io
        import subprocess
        from types import SimpleNamespace
        import remote_qa_readiness_local as local
        localdir=self.root/"local";program=self.root/"program";system=self.root/"windows"
        install=program/"Ch15RemoteQA";install.mkdir(parents=True)
        self.out=localdir/"Ch15RemoteQA/qualification-readiness";self.out.mkdir(parents=True)
        workspace=localdir/"SentinelX/workspace";workspace.mkdir(parents=True)
        (system/"System32").mkdir(parents=True)
        wsl=system/"System32/wsl.exe";wsl.write_bytes(b"fixture only")
        # Use exact Git bytes, not a Windows checkout subject to CRLF conversion.
        source=install/"remote_qa_runner.py"
        source.write_bytes(subprocess.check_output(["git","show","HEAD:Ch15/python/remote_qa_runner.py"]))
        self.assertEqual(sha(source.read_bytes()),"638660f8f525d4bda907089d3fc52862f9da11afe87953eab09613157a112d55")
        self.assertFalse((program/"PowerShell/7/pwsh.exe").exists())
        env={"ProgramData":str(program),"LOCALAPPDATA":str(localdir),"SystemRoot":str(system),"ProgramFiles":str(program)}
        old_path=sys.path[:]
        try:
            with patch.dict(os.environ,env),patch.object(sys,"argv",["readiness"]),patch.object(runner,"__file__",str(source)),patch.object(runner,"run_fixed",side_effect=self.transport),patch.object(local,"uuid",SimpleNamespace(uuid4=lambda:SimpleNamespace(hex=self.id))),contextlib.redirect_stdout(io.StringIO()) as log:
                self.assertEqual(local.main(),0,log.getvalue())
                self.assertIn("RQA_READINESS_COLLECTED_REVIEW_REQUIRED",log.getvalue())
                review=workspace/"ch15-rqa-readiness"/self.id
                v=json.loads((review/"receipt.json").read_text())
                self.assertFalse(v["mutation_authorized"])
                self.assertEqual(v["baseline_sha256"],sha((review/"original.review.json").read_bytes()))
                self.assertEqual(len(self.calls),8)
                # A genuinely necessary executable missing must fail with a
                # terminal receipt, not an unhandled startup traceback.
                wsl.unlink()
                self.id="b"*32
                self.assertEqual(local.main(),1)
                fail=json.loads((workspace/"ch15-rqa-readiness"/self.id/"receipt.json").read_text())
                self.assertEqual(fail["decision"],"HOLD")
                self.assertEqual(fail["error_type"],"FileNotFoundError")
                self.assertFalse(fail["mutation_authorized"])
                self.assertEqual(len(self.calls),8)
        finally:sys.path[:]=old_path

if __name__=="__main__":unittest.main()
