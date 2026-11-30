"""Actual hosted Linux Docker metadata fixture, no pulls and no ROS launch.

This test is intentionally separate from WSL/Owner acceptance. It creates
an empty fixture image and a stopped container on the ephemeral CI daemon.
"""
import io
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest
import uuid
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
import remote_qa_container_contract as c
import remote_qa_guest_ownership as o
import remote_qa_container_receipts as receipts
import remote_qa_concurrent_load as load
import remote_qa_container_anchor as anchors
import test_remote_qa_container_receipts as rt


def run(args, data=None):
    return subprocess.run([*o.DOCKER, *args], input=data, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=30, check=True).stdout.decode("utf-8")


class ActualDockerMetadata(unittest.TestCase):
    def test_actual_create_inspect_remove_without_start_or_pull(self):
        rid=uuid.uuid4().hex
        tag="ch15-rqa-ci-fixture:"+rid
        cid=None
        image_id=None
        buf=io.BytesIO()
        with tarfile.open(fileobj=buf,mode="w") as tar:
            data=b"fixture only"
            entry=tarfile.TarInfo("fixture.txt")
            entry.size=len(data)
            tar.addfile(entry,io.BytesIO(data))
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            diag=root/"diag";diag.mkdir()
            out=root/"out";out.mkdir()
            try:
                run(["image","import","-",tag],buf.getvalue())
                image_id=run(["image","inspect","--format","{{.Id}}",tag]).strip()
                engine=run(["info","--format","{{.ID}}"]).strip()
                with patch.object(c,"IMAGE",tag):
                    p=c.plan(rid,"plain",engine,image_id,str(diag),str(out),1000,1000)
                    cid=c.parse_created_id(run(c.create_argv(p)[len(o.DOCKER):]))
                    raw=json.loads(run(["container","inspect",cid]))
                    self.assertEqual(len(raw),1)
                    receipt=c.inspect_receipt(p,cid,run(["info","--format","{{.ID}}"]).strip(),raw[0])
                    self.assertEqual(receipt["status"],"created")
                    before=o.observe_docker(rid)
                    self.assertEqual(before["request"],[cid])
                    self.assertNotIn(cid,before["active"])
                    args=c.lifecycle_argv(receipt,receipt,"remove")
                    run(args[len(o.DOCKER):])
                    cid=None
                    after=o.observe_docker(rid)
                    self.assertEqual(after["request"],[])
                    print("RQA_ACTUAL_DOCKER_METADATA_PASS started=false pulled=false owner=false")
            finally:
                # This is an ephemeral hosted CI fixture only. Exact IDs
                # from this test's successful create/import; never broad prune.
                if cid is not None:
                    run(["container","rm",cid])
                if image_id is not None:
                    run(["image","rm",tag])


def fixture_image(concurrent=False,real_anchor=False):
    """Locally assemble a tiny non-ROS bash/stub image; no network/pulls."""
    binary=Path("/usr/bin/bash")
    binaries=[binary]+([Path("/usr/bin/sleep")] if concurrent else [])
    if real_anchor:binaries.append(Path("/usr/bin/python3"))
    libs="\n".join(subprocess.run(["/usr/bin/ldd",str(p)],capture_output=True,text=True,check=True).stdout for p in binaries)
    paths=set(re.findall(r"(/[^\s]+)\s+\(0x[0-9a-f]+\)",libs))
    if not paths or "not found" in libs:
        raise RuntimeError("fixture bash libraries unavailable")
    buf=io.BytesIO()
    with tarfile.open(fileobj=buf,mode="w",dereference=True) as tar:
        tar.add(binary,arcname="bin/bash",recursive=False)
        if concurrent:tar.add("/usr/bin/sleep",arcname="usr/bin/sleep",recursive=False)
        if real_anchor:
            tar.add("/usr/bin/python3",arcname="usr/bin/python3",recursive=False)
            version=subprocess.check_output(["/usr/bin/python3","-c","import sys;print(str(sys.version_info.major)+chr(46)+str(sys.version_info.minor))"],text=True).strip()
            lib="/usr/lib/python"+version
            tar.add(lib,arcname=lib.lstrip("/"),filter=lambda i:None if any(p in i.name.split("/") for p in ("__pycache__","test","tests","dist-packages","site-packages")) else i)
        for p in sorted(paths):
            tar.add(p,arcname=p.lstrip("/"),recursive=False)
        stub=(b"#!/bin/bash\nfor ((i=0;i<600;i++)); do [[ -f /out/release ]] && exit 0; /usr/bin/sleep .1; done\nexit 1\n" if concurrent else b"#!/bin/bash\nexit 0\n")
        for name,data in ((("fixture/python3" if real_anchor else "usr/bin/python3"),stub),
                          ("opt/ros/jazzy/setup.bash",b"# fixture only\n")):
            entry=tarfile.TarInfo(name);entry.mode=0o755;entry.size=len(data)
            tar.addfile(entry,io.BytesIO(data))
    return buf.getvalue()


class ActualDockerReceiptLifecycle(unittest.TestCase):
    def test_actual_two_container_receipts_no_ros_or_pull(self):
        tag="ch15-rqa-ci-lifecycle:"+uuid.uuid4().hex
        image_id=None
        created=set()
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);diag=root/"diag";diag.mkdir()
            out=root/"out";out.mkdir()
            for role in c.ROLES:(out/role).mkdir()
            try:
                run(["image","import","--change","ENV PATH=/usr/bin:/bin","-",tag],fixture_image())
                image_id=run(["image","inspect","--format","{{.Id}}",tag]).strip()
                engine=run(["info","--format","{{.ID}}"]).strip()
                with patch.object(c,"IMAGE",tag):
                    f=rt.ContainerReceiptTests(methodName="test_full_two_container_exact_id_lifecycle")
                    f.actual_engine=engine
                    f.actual_base=o.observe_docker
                    f.actual_image_id=image_id
                    f.actual_diag=str(diag);f.actual_output=str(out)
                    f.actual_uid=os.getuid();f.actual_gid=os.getgid()
                    self.addCleanup(f.doCleanups)
                    f.setUp()
                    p,e,spec=f.p,f.e,f.spec
                    rid=f.f.rid
                    def census():return o.observe_docker(rid)
                    def inspect(cid):return json.loads(run(["container","inspect",cid]))[0]
                    ids={}
                    for role in c.ROLES:
                        receipts.claim_create(p,e,spec,role,census())
                        raw=run(c.create_argv(spec["plans"][role])[len(o.DOCKER):])
                        cid=c.parse_created_id(raw);created.add(cid);ids[role]=cid
                        receipts.record_created(p,e,spec,role,raw,engine,inspect(cid),census())
                    for role,cid in ids.items():
                        obj=inspect(cid)
                        receipts.claim_start(p,e,spec,role,engine,obj,census())
                        rec=c.inspect_receipt(spec["plans"][role],cid,engine,obj)
                        run(c.lifecycle_argv(rec,rec,"start")[len(o.DOCKER):])
                        obj=inspect(cid)
                        receipts.record_started(p,e,spec,role,engine,obj,census())
                        self.assertEqual(receipts.record_exit(p,e,spec,role,engine,obj,census())["exitcode"],0)
                    for role,cid in ids.items():
                        obj=inspect(cid)
                        receipts.claim_remove(p,e,spec,role,engine,obj,census())
                        rec=receipts._created(spec,receipts.spec_hash(spec),role,
                            receipts.host.read(p,receipts.filename(role,"created")))
                        run(c.lifecycle_argv(rec,c.inspect_receipt(spec["plans"][role],cid,engine,obj),"remove")[len(o.DOCKER):])
                        created.remove(cid)
                        receipts.record_removed(p,e,spec,role,census())
                    self.assertTrue(receipts.verify_complete(p,e,spec,census())["residual_zero"])
                    sealed=receipts.seal_complete(p,e,spec,census())
                    arm=f.f.arm("docker",f.f.newinst)
                    done=receipts.host.finish_stage(p,e,"docker",arm["anchor"],0,"9"*64,terminal=f.f.terminal(arm),docker_census=census())
                    self.assertEqual(done["docker_receipt_sha256"],sealed)
                    self.assertEqual(f.f.run_stage("final",f.f.newinst)["exit"],0)
                    print("RQA_ACTUAL_DOCKER_RECEIPT_CHAIN_PASS containers=2 actual_exit0=true residual_zero=true ros=false owner=false")
                    print("RQA_ACTUAL_DOCKER_STAGE_CLOSURE_PASS fresh_census=true sealed=true final_fixture=true owner=false")
            finally:
                # Only exact IDs created by this isolated CI test.
                for cid in created:
                    run(["container","rm","--force",cid])
                if image_id is not None:
                    run(["image","rm",tag])


class ActualConcurrentLoad(unittest.TestCase):
    def test_actual_two_active_containers_with_durable_claims(self):
        tag="ch15-rqa-ci-concurrent:"+uuid.uuid4().hex
        created=set()
        image_id=None
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);diag=root/"diag";diag.mkdir()
            out=root/"out";out.mkdir()
            for role in c.ROLES:(out/role).mkdir()
            try:
                run(["image","import","--change","ENV PATH=/usr/bin:/bin","-",tag],fixture_image(concurrent=True))
                image_id=run(["image","inspect","--format","{{.Id}}",tag]).strip()
                engine=run(["info","--format","{{.ID}}"]).strip()
                with patch.object(c,"IMAGE",tag):
                    f=rt.ContainerReceiptTests(methodName="test_full_two_container_exact_id_lifecycle")
                    f.actual_engine=engine;f.actual_base=o.observe_docker
                    f.actual_image_id=image_id;f.actual_diag=str(diag);f.actual_output=str(out)
                    f.actual_uid=os.getuid();f.actual_gid=os.getgid()
                    self.addCleanup(f.doCleanups);f.setUp()
                    def transport(argv,timeout):
                        args=argv[len(o.DOCKER):]
                        if args[:2]==["container","create"]:
                            role=args[-2]
                            self.assertTrue((f.p/receipts.filename(role,"create-claim")).is_file())
                        if args[:2] in (["container","start"],["container","rm"]):
                            role=next(role for role,cid in task.ids.items() if cid==args[-1])
                            kind="start-claim" if args[1]=="start" else "remove-claim"
                            self.assertTrue((f.p/receipts.filename(role,kind)).is_file())
                        raw=run(args)
                        if args[:2]==["container","create"]:created.add(c.parse_created_id(raw))
                        if args[:2]==["container","rm"]:created.remove(args[-1])
                        return raw
                    task=load.ConcurrentLoad(f.p,f.e,f.spec,transport,lambda op,r:True,time.monotonic()+120)
                    witness=task.start_both()
                    self.assertEqual(set(task.ids.values()),set(o.observe_docker(f.f.rid)["active"]))
                    self.assertEqual(set(witness["roles"]),set(c.ROLES))
                    self.assertFalse(witness["owner_environment_acceptance"])
                    for role in c.ROLES:(out/role/"release").touch()
                    result=task.finish()
                    self.assertEqual(result["census"],f.base)
                    self.assertFalse(created)
                    print("RQA_ACTUAL_CONCURRENT_LOAD_PASS concurrent=2 exit0=true residual_zero=true ros=false owner=false")
            finally:
                for cid in created:run(["container","rm","--force",cid])
                if image_id is not None:run(["image","rm",tag])


class ActualContainerClockAnchor(unittest.TestCase):
    def test_actual_container_clock_read_with_exact_identity(self):
        tag="ch15-rqa-ci-anchor:"+uuid.uuid4().hex
        created=set();image_id=None
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);diag=root/"diag";diag.mkdir()
            out=root/"out";out.mkdir()
            (diag/"clock_diag.py").write_bytes((Path(__file__).resolve().parents[1]/"python/clock_diag.py").read_bytes())
            for role in c.ROLES:(out/role).mkdir()
            try:
                run(["image","import","--change","ENV PATH=/fixture:/usr/bin:/bin","-",tag],fixture_image(concurrent=True,real_anchor=True))
                image_id=run(["image","inspect","--format","{{.Id}}",tag]).strip()
                engine=run(["info","--format","{{.ID}}"]).strip()
                with patch.object(c,"IMAGE",tag):
                    f=rt.ContainerReceiptTests("test_full_two_container_exact_id_lifecycle")
                    f.actual_engine=engine;f.actual_base=o.observe_docker
                    f.actual_image_id=image_id;f.actual_diag=str(diag);f.actual_output=str(out)
                    f.actual_uid=os.getuid();f.actual_gid=os.getgid()
                    self.addCleanup(f.doCleanups);f.setUp()
                    def transport(argv,timeout):
                        args=argv[len(o.DOCKER):];raw=run(args)
                        if args[:2]==["container","create"]:created.add(c.parse_created_id(raw))
                        if args[:2]==["container","rm"]:created.remove(args[-1])
                        return raw
                    task=load.ConcurrentLoad(f.p,f.e,f.spec,transport,lambda op,r:True,time.monotonic()+150)
                    task.start_both()
                    inst=o.guest_instance()
                    rows={role:[] for role in c.ROLES}
                    for phase in ("before","after"):
                        for role in c.ROLES:
                            cr=task._created(role)
                            started=receipts.host.read(f.p,receipts.filename(role,"started"))
                            for _ in range(5):
                                row=anchors.observe_local(cr,started)
                                self.assertEqual(row["container_id"],task.ids[role])
                                self.assertEqual(row["instance"],inst)
                                rows[role].append({"phase":phase,"receipt":row})
                    selected={role:anchors.select(rows[role],task._created(role),receipts.host.read(f.p,receipts.filename(role,"started")),inst) for role in c.ROLES}
                    self.assertFalse(anchors.common_window(selected["plain"],selected["ros"])["coverage_candidate"])
                    for role in c.ROLES:(out/role/"release").touch()
                    self.assertEqual(task.finish()["census"],f.base)
                    print("RQA_ACTUAL_CONTAINER_CLOCK_ANCHOR_PASS containers=2 actual_python_clocks=true guest_bracket=true short_not_qualified=true ros=false owner=false")
            finally:
                for cid in created:run(["container","rm","--force",cid])
                if image_id is not None:run(["image","rm",tag])


if __name__=="__main__":
    unittest.main()
