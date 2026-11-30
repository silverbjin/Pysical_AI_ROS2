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


class GuestOwnershipTests(unittest.TestCase):
    def setUp(self):
        import remote_qa_guest_ownership as ownership
        self.o=ownership
        self.rid="a"*32
        self.group={"request_id":self.rid,"instance":{"boot_id":"12345678-1234-1234-1234-123456789abc","pid1_start_ticks":"10"},
                    "device":3,"inode":20,"populated":1}
        self.docker={"engine":"fixture-engine","request_id":self.rid,"all":["b"*64],"active":[],"request":[],"legacy":[]}

    def test_cgroup_recursive_event_and_identity_contract(self):
        self.assertEqual(self.o.parse_events("populated 0\nfrozen 0\n"),0)
        self.assertEqual(self.o.parse_events("populated 1\nfrozen 0\n"),1)
        for invalid in ("","frozen 0","populated 2","populated 0\npopulated 1","populated false"):
            with self.subTest(invalid=invalid),self.assertRaises(ValueError):
                self.o.parse_events(invalid)
        empty=dict(self.group,populated=0)
        self.assertTrue(self.o.group_empty(self.group,empty))
        self.assertFalse(self.o.group_empty(self.group,self.group))
        self.assertFalse(self.o.group_empty(self.group,dict(empty,inode=21)))
        self.assertFalse(self.o.group_empty(self.group,dict(empty,instance=dict(empty["instance"],pid1_start_ticks="11"))))
        self.assertFalse(self.o.group_empty(self.group,dict(empty,request_id="c"*32)))
        self.assertFalse(self.o.group_empty(empty,empty))
        with self.assertRaises(ValueError):self.o.group_empty(self.group,dict(empty,populated=False))
        with self.assertRaises(ValueError):self.o.group_name("../bad")

    def test_proc_stat_comm_parentheses(self):
        raw="22 (odd ) name (x)) S "+" ".join(["0"]*18+["42","0"])
        self.assertEqual(self.o.process_start_ticks(raw,22),42)
        for pid,invalid in ((23,raw),(22,"22 (x) S"),(22,raw.replace("42","0"))):
            with self.assertRaises(ValueError):self.o.process_start_ticks(invalid,pid)

    @unittest.skipUnless(sys.platform=="linux","actual Linux procfs only")
    def test_native_process_birth_identity_and_missing_group(self):
        import subprocess
        p=subprocess.Popen([sys.executable,"-c","import time; time.sleep(10)"])
        try:
            proc=pathlib.Path("/proc")/str(p.pid)/"stat"
            ticks=self.o.process_start_ticks(proc.read_text(),p.pid)
            self.assertGreater(ticks,0)
            self.assertEqual(ticks,self.o.process_start_ticks(proc.read_text(),p.pid))
            self.assertEqual(self.o.guest_instance(),self.o.guest_instance())
        finally:
            p.terminate()
            p.wait(timeout=5)
        self.assertFalse(proc.exists())
        # Never create a group or mutate the hosted runner.
        with self.assertRaises((OSError,ValueError)):
            self.o.observe_group("f"*32)

    @unittest.skipUnless(sys.platform=="linux","native Linux directory handle boundary")
    def test_retained_slice_observer_refuses_replaced_missing_or_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            name=self.o.group_name(self.rid)
            self.assertEqual(name,"ch15rqa"+self.rid+".slice")
            slice_dir=root/name
            slice_dir.mkdir()
            event=slice_dir/"cgroup.events"
            event.write_text("populated 1\nfrozen 0\n")
            with patch.object(self.o,"CGROUP_ROOT",root),patch.object(self.o,"_mount_is_unified",return_value=True):
                armed=self.o.observe_group(self.rid)
                event.write_text("populated 0\nfrozen 0\n")
                self.assertTrue(self.o.group_empty(armed,self.o.observe_group(self.rid)))
                # Retain old inode to ensure replacement cannot recycle it.
                slice_dir.rename(root/"old")
                slice_dir.mkdir()
                (slice_dir/"cgroup.events").write_text("populated 0\n")
                self.assertFalse(self.o.group_empty(armed,self.o.observe_group(self.rid)))
                (slice_dir/"cgroup.events").unlink()
                slice_dir.rmdir()
                with self.assertRaises(FileNotFoundError):self.o.observe_group(self.rid)
                slice_dir.symlink_to(root/"old",target_is_directory=True)
                with self.assertRaises(OSError):self.o.observe_group(self.rid)

    def test_docker_full_id_contract_blocks_stopped_and_unowned_residuals(self):
        base=self.docker
        self.assertTrue(self.o.docker_residual_free(base,dict(base)))
        extra="c"*64
        for changes in ({"all":[*base["all"],extra]},
                        {"all":[*base["all"],extra],"request":[extra]},
                        {"all":[*base["all"],extra],"legacy":[extra]},
                        {"active":base["all"]},{"all":[]},{"engine":"different-engine"}):
            with self.subTest(changes=changes):
                self.assertFalse(self.o.docker_residual_free(base,dict(base,**changes)))
        for bad in ("a"*12,"a"*64+"\n"+"a"*64,"garbage"," "+"b"*64):
            with self.assertRaises(ValueError):self.o.parse_ids(bad)
        with self.assertRaises(ValueError):
            self.o.docker_residual_free(base,dict(base,request=[extra]))

    def test_docker_observation_fixed_read_only_calls_and_drift(self):
        calls=[]
        def read(args):
            calls.append(args)
            if args[0]=="info":return "fixture-engine\n"
            if "--all" in args and "--filter" not in args:return "b"*64+"\n"
            return ""
        with patch.object(self.o,"_docker_read",side_effect=read):
            self.assertEqual(self.o.observe_docker(self.rid),self.docker)
        self.assertEqual(len(calls),10)
        self.assertTrue(all(a[0]=="info" or a[:2]==("container","ls") for a in calls))
        self.assertIn(("container","ls","--all","--quiet","--no-trunc","--filter","label=ch15.rqa.request="+self.rid),calls)
        self.assertIn(("container","ls","--all","--quiet","--no-trunc","--filter","label=ch15.clock.diagnostic"),calls)
        def drifting(args):
            result=read(args)
            return "different-engine\n" if len(calls)>15 and args[0]=="info" else result
        # first engine at call 11, second at call 16
        with patch.object(self.o,"_docker_read",side_effect=drifting),self.assertRaisesRegex(ValueError,"DOCKER_CENSUS_DRIFT"):
            self.o.observe_docker(self.rid)



class OwnedContainerTests(unittest.TestCase):
    def setUp(self):
        import remote_qa_container_contract as c
        self.c=c
        self.cid="c"*64
        self.p=c.plan("a"*32,"plain","fixture-engine","sha256:"+"b"*64,
                      "/mnt/c/protected/bundle/python","/mnt/c/private/request/out",1000,1000)
        self.obj={"Id":self.cid,"Name":"/"+c.name(self.p),"Image":self.p["image_id"],
                  "Config":{"Image":c.IMAGE,"Labels":c.labels(self.p),"User":"1000:1000",
                            "Entrypoint":["bash"],"Cmd":["-c",c.COMMAND,"_","plain","620"],
                            "Env":[k+"="+v for k,v in c.ENV.items()]},
                  "HostConfig":{"NetworkMode":"none","ReadonlyRootfs":True,"Privileged":False,
                                "AutoRemove":False,"Tmpfs":{"/tmp":""},"CapAdd":None,"Devices":[],
                                "DeviceRequests":None,"PidMode":"","IpcMode":"private","RestartPolicy":{"Name":"no"}},
                  "Mounts":[{"Type":"bind","Source":self.p["diag"],"Destination":"/diag","RW":False},
                            {"Type":"bind","Source":self.p["output"],"Destination":"/out","RW":True}],
                  "State":{"Status":"created","Running":False,"Paused":False,"Restarting":False,"Dead":False}}
    def receipt(self,obj=None,engine=None,cid=None):
        return self.c.inspect_receipt(self.p,cid or self.cid,engine or self.p["engine"],obj or self.obj)
    def test_create_then_inspect_then_exact_id_lifecycle(self):
        a=self.c.create_argv(self.p)
        self.assertEqual(a[:5],["/usr/bin/docker","--host","unix:///var/run/docker.sock","container","create"])
        self.assertIn("never",a)
        self.assertIn("ch15.rqa.request="+"a"*32,a)
        self.assertNotIn("--rm",a)
        self.assertNotIn("--privileged",a)
        self.assertEqual(a[-5:],["-c",self.c.COMMAND,"_","plain","620"])
        self.assertEqual(self.c.parse_created_id(self.cid+"\n"),self.cid)
        receipt=self.receipt()
        self.assertEqual(self.c.lifecycle_argv(receipt,receipt,"start")[-3:],["start","--attach",self.cid])
        self.obj["State"].update(Status="running",Running=True)
        running=self.receipt()
        self.assertEqual(self.c.lifecycle_argv(receipt,running,"stop")[-4:],["stop","--time","10",self.cid])
        with self.assertRaisesRegex(ValueError,"CONTAINER_ACTION_STATE"):
            self.c.lifecycle_argv(receipt,running,"remove")
        self.obj["State"].update(Status="exited",Running=False)
        self.assertEqual(self.c.lifecycle_argv(receipt,self.receipt(),"remove")[-2:],["rm",self.cid])
        with self.assertRaises(ValueError):self.c.lifecycle_argv(receipt,self.receipt(),"start")
    def test_drift_never_yields_receipt(self):
        import copy
        mutations=[("Image","sha256:"+"e"*64),("Name","/different"),
                   ("Id","d"*64)]
        for key,val in mutations:
            obj=copy.deepcopy(self.obj);obj[key]=val
            with self.subTest(key=key),self.assertRaises(ValueError):self.receipt(obj)
        for key,val in (("NetworkMode","host"),("ReadonlyRootfs",False),("Privileged",True),
                        ("AutoRemove",True),("CapAdd",["SYS_ADMIN"]),("PidMode","host")):
            obj=copy.deepcopy(self.obj);obj["HostConfig"][key]=val
            with self.subTest(key=key),self.assertRaises(ValueError):self.receipt(obj)
        for key,val in (("User","0:0"),("Labels",{"ch15.clock.diagnostic":"1"}),
                        ("Entrypoint",["sh"]),("Cmd",["unexpected"])):
            obj=copy.deepcopy(self.obj);obj["Config"][key]=val
            with self.subTest(key=key),self.assertRaises(ValueError):self.receipt(obj)
        for key,val in (("RW",True),("Source","/other"),("Destination","/out")):
            obj=copy.deepcopy(self.obj);obj["Mounts"][0][key]=val
            with self.subTest(key=key),self.assertRaises(ValueError):self.receipt(obj)
        with self.assertRaises(ValueError):self.receipt(engine="different-engine")
        with self.assertRaises(ValueError):self.receipt(cid="c"*12)
        with self.assertRaises(ValueError):self.c.lifecycle_argv(self.receipt(),dict(self.receipt(),container_id="d"*64),"remove")
    def test_input_rejects_injection_and_uncertain_create(self):
        for raw in ("", "c"*12, self.cid+"\n"+self.cid,"name="+self.cid):
            with self.subTest(raw=raw),self.assertRaises(ValueError):self.c.parse_created_id(raw)
        for path in ("/", "/a/../b", "/a,b", "/a//b", "relative","/a:b","/a\n"):
            with self.subTest(path=path),self.assertRaises(ValueError):self.c.safe_path(path)
        for change in ({"role":"shell"},{"uid":0},{"gid":False},{"diag":self.p["output"]},
                       {"output":self.p["diag"]+"/sub"},{"image_id":"latest"}):
            with self.subTest(change=change),self.assertRaises(ValueError):self.c.create_argv(dict(self.p,**change))

if __name__=="__main__":unittest.main()
