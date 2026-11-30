"""Durable exact-ID lifecycle fixture; no Docker commands execute here."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"python"))
import test_remote_qa_host_stage_gate as ht
import remote_qa_container_receipts as r
import remote_qa_container_contract as c
import remote_qa_guest_gate as g
import remote_qa_host_stage_gate as h


class ContainerReceiptTests(unittest.TestCase):
    def setUp(self):
        self.f=ht.HostStageGate(methodName="test_full_order_and_distinct_restart_instance")
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        if hasattr(self,"actual_instance"):self.f.newinst=self.actual_instance
        self.p=self.f.p
        self.engine=getattr(self,"actual_engine","fixture-engine")
        self.ids={"plain":"1"*64,"ros":"2"*64}
        self.base=(self.actual_base(self.f.rid) if hasattr(self,"actual_base") else
                   {"engine":self.engine,"request_id":self.f.rid,"all":["3"*64],
                    "active":[],"request":[],"legacy":[]})
        self.spec={"scope":"RQA_OWNED_DOCKER_STAGE_V1","request_id":self.f.rid,
                   "source_pin":self.f.execution["production_pin"],"duration_s":620,"baseline":self.base,
                   "plans":{role:c.plan(self.f.rid,role,self.engine,getattr(self,"actual_image_id","sha256:"+"4"*64),
                             getattr(self,"actual_diag","/mnt/c/protected/bundle/python"),
                             getattr(self,"actual_output","/mnt/c/private/request")+"/"+role,
                             getattr(self,"actual_uid",1000),getattr(self,"actual_gid",1000))
                             for role in c.ROLES}}
        if getattr(self,"use_v2",False):
            import remote_qa_load_spec as spec
            self.spec=spec.build(self.f.execution["production_pin"],"c"*64,self.f.rid,1000,1000,self.base,self.spec["plans"]["plain"]["image_id"])
        self.f.execution["stage_command_sha256"]["docker"]=r.spec_hash(self.spec)
        self.f.e=g.digest(self.f.execution)
        self.e=self.f.e
        self.f.bind()
        self.f.run_stage("apply")
        h.claim_restart(self.p,self.e)
        h.finish_restart(self.p,self.e,self.f.newinst,"9"*64)
        for stage in ("verify","postflight","idle"):
            self.f.run_stage(stage,self.f.newinst)
        arm,birth=self.f.begin("docker",self.f.newinst)
        claim=h.claim_release(self.p,self.e,"docker")
        h.record_release(self.p,self.e,"docker",claim)
        h.record_consume(self.p,self.e,"docker",dict(release_sha256=g.digest(claim),
            birth_sha256=g.digest(birth),command_sha256=arm["command_sha256"]))
        self.present=set()
        self.active=set()

    def census(self):
        ids=sorted(self.ids[role] for role in self.present)
        return dict(self.base,all=sorted(self.base["all"]+ids),request=ids,legacy=ids,
                    active=sorted(self.ids[role] for role in self.active))

    def inspect(self,role,status="created",exitcode=0):
        p=self.spec["plans"][role]
        started="2026-11-30T00:00:00.123456789Z" if status!="created" else "0001-01-01T00:00:00Z"
        finished="2026-11-30T00:10:20.123Z" if status=="exited" else "0001-01-01T00:00:00Z"
        return {"Id":self.ids[role],"Name":"/"+c.name(p),"Image":p["image_id"],
                "Config":{"Image":c.IMAGE,"Labels":c.labels(p),"User":"1000:1000",
                          "Entrypoint":["bash"],"Cmd":c.command(p),
                          "Env":[k+"="+v for k,v in c.ENV.items()]},
                "HostConfig":{"NetworkMode":"none","ReadonlyRootfs":True,"Privileged":False,
                              "AutoRemove":False,"Tmpfs":{"/tmp":""},"CapAdd":None,"Devices":[],
                              "DeviceRequests":None,"PidMode":"","IpcMode":"private","RestartPolicy":{"Name":"no"}},
                "Mounts":[{"Type":"bind","Source":p["diag"],"Destination":"/diag","RW":False},
                          {"Type":"bind","Source":p["output"],"Destination":"/out","RW":True}]+([{"Type":"bind","Source":p["barrier"],"Destination":"/barrier","RW":False}] if "barrier" in p else []),
                "State":{"Status":status,"Running":status=="running","Paused":False,"Restarting":False,
                         "Dead":False,"StartedAt":started,"FinishedAt":finished,"ExitCode":exitcode}}

    def create(self,role):
        r.claim_create(self.p,self.e,self.spec,role,self.census())
        self.present.add(role)
        return r.record_created(self.p,self.e,self.spec,role,self.ids[role]+"\n",self.engine,
                                self.inspect(role),self.census())

    def start(self,role):
        r.claim_start(self.p,self.e,self.spec,role,self.engine,self.inspect(role),self.census())
        self.active.add(role)
        return r.record_started(self.p,self.e,self.spec,role,self.engine,self.inspect(role,"running"),self.census())

    def exit(self,role,code=0):
        self.active.discard(role)
        return r.record_exit(self.p,self.e,self.spec,role,self.engine,self.inspect(role,"exited",code),self.census())

    def remove(self,role,code=0):
        r.claim_remove(self.p,self.e,self.spec,role,self.engine,self.inspect(role,"exited",code),self.census())
        self.present.remove(role)
        return r.record_removed(self.p,self.e,self.spec,role,self.census())

    def test_full_two_container_exact_id_lifecycle(self):
        for role in c.ROLES:self.create(role)
        for role in c.ROLES:self.start(role)
        for role in c.ROLES:self.exit(role)
        for role in c.ROLES:self.remove(role)
        result=r.verify_complete(self.p,self.e,self.spec,self.census())
        self.assertTrue(result["exit0"])
        self.assertTrue(result["residual_zero"])
        self.assertFalse(result["owner_environment_acceptance"])
        with self.assertRaises(FileExistsError):
            r.claim_create(self.p,self.e,self.spec,"plain",self.census())
        arm=self.f.arm("docker",self.f.newinst)
        with self.assertRaises(FileNotFoundError):
            h.finish_stage(self.p,self.e,"docker",arm["anchor"],0,"9"*64,terminal=self.f.terminal(arm),docker_census=self.census())
        sealed=r.seal_complete(self.p,self.e,self.spec,self.census())
        with self.assertRaises(FileExistsError):
            r.seal_complete(self.p,self.e,self.spec,self.census())
        changed=self.census();changed["all"]=sorted(changed["all"]+["9"*64])
        with self.assertRaisesRegex(ValueError,"DOCKER_FRESH_RESIDUAL"):
            h.finish_stage(self.p,self.e,"docker",arm["anchor"],0,"9"*64,terminal=self.f.terminal(arm),docker_census=changed)
        done=h.finish_stage(self.p,self.e,"docker",arm["anchor"],0,"9"*64,terminal=self.f.terminal(arm),docker_census=self.census())
        self.assertEqual(done["docker_receipt_sha256"],sealed)
        # Historical chain must still include every exact lifecycle receipt.
        path=self.p/r.filename("plain","removed")
        raw=path.read_bytes();path.unlink()
        with self.assertRaises(ValueError):
            self.f.run_stage("final",self.f.newinst)
        path.write_bytes(raw)
        self.assertEqual(self.f.run_stage("final",self.f.newinst)["exit"],0)

    def test_uncertain_create_does_not_authorize_name_discovery_or_other_create(self):
        r.claim_create(self.p,self.e,self.spec,"plain",self.census())
        self.present.add("plain")
        with self.assertRaises(ValueError):
            r.record_created(self.p,self.e,self.spec,"plain","ch15-rqa-name",self.engine,self.inspect("plain"),self.census())
        with self.assertRaises(ValueError):
            r.claim_create(self.p,self.e,self.spec,"ros",self.census())
        self.assertFalse((self.p/r.filename("plain","created")).exists())

    def test_extra_unowned_container_and_changed_approved_spec_block(self):
        current=self.census();current["all"].append("9"*64);current["all"].sort()
        with self.assertRaisesRegex(ValueError,"DOCKER_CENSUS_UNEXPECTED"):
            r.claim_create(self.p,self.e,self.spec,"plain",current)
        other=copy.deepcopy(self.spec);other["plans"]["ros"]["output"]="/mnt/c/other"
        with self.assertRaisesRegex(ValueError,"DOCKER_APPROVAL_DRIFT"):
            r.claim_create(self.p,self.e,other,"plain",self.census())
        self.assertFalse((self.p/r.filename("plain","create-claim")).exists())

    def test_uncertain_start_and_restart_timestamp_drift_block(self):
        for role in c.ROLES:self.create(role)
        r.claim_start(self.p,self.e,self.spec,"plain",self.engine,self.inspect("plain"),self.census())
        with self.assertRaises(ValueError):
            r.claim_start(self.p,self.e,self.spec,"ros",self.engine,self.inspect("ros"),self.census())
        self.active.add("plain")
        r.record_started(self.p,self.e,self.spec,"plain",self.engine,self.inspect("plain","running"),self.census())
        self.start("ros")
        self.active.remove("plain")
        observed=self.inspect("plain","exited")
        observed["State"]["StartedAt"]="2026-11-30T00:00:01Z"
        with self.assertRaisesRegex(ValueError,"DOCKER_EXIT_NOT_VERIFIED"):
            r.record_exit(self.p,self.e,self.spec,"plain",self.engine,observed,self.census())

    def test_nonzero_exit_and_uncertain_remove_never_qualify(self):
        for role in c.ROLES:self.create(role)
        for role in c.ROLES:self.start(role)
        self.exit("plain",7);self.exit("ros")
        self.remove("plain",7)
        r.claim_remove(self.p,self.e,self.spec,"ros",self.engine,self.inspect("ros","exited"),self.census())
        with self.assertRaises(ValueError):
            r.record_removed(self.p,self.e,self.spec,"ros",self.census())
        self.present.remove("ros")
        r.record_removed(self.p,self.e,self.spec,"ros",self.census())
        with self.assertRaisesRegex(ValueError,"DOCKER_LIFECYCLE_INCOMPLETE"):
            r.verify_complete(self.p,self.e,self.spec,self.census())


if __name__=="__main__":
    unittest.main()
