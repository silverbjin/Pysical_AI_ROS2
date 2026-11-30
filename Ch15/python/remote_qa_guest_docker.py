"""Guest-local fixed Docker operations; candidate, not an installed endpoint.

The host keeps its durable approval/operation journal. This separate
root-owned guest journal must also record the exact create/start/remove
claim before dispatch, so a lost response cannot authorize replay.
No arbitrary argv, name/label cleanup, forced removal or image pull.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import remote_qa_container_contract as c
import remote_qa_container_anchor as anchor
import remote_qa_guest_gate as g
import remote_qa_guest_ownership as o
import remote_qa_load_spec as spec
import remote_qa_load_barrier as barrier

MUTATIONS=("create","start","remove")
READS=("engine","all","active","request","legacy","inspect","anchor","preflight","sampler-ready")
CONTROL=("release-sampling",)


def read_argv(rid,op,cid=None):
    o.request_id(rid)
    all_args=["container","ls","--all","--quiet","--no-trunc"]
    fixed={"engine":["info","--format","{{.ID}}"],"all":all_args,
           "active":["container","ls","--quiet","--no-trunc"],
           "request":[*all_args,"--filter","label="+o.REQUEST_LABEL+"="+rid],
           "legacy":[*all_args,"--filter","label="+o.LEGACY_LABEL]}
    if op=="inspect" and isinstance(cid,str) and o.HEX64.fullmatch(cid):
        return [*o.DOCKER,"container","inspect",cid]
    if op in fixed and cid is None:return [*o.DOCKER,*fixed[op]]
    raise ValueError("GUEST_DOCKER_READ_OPERATION")


def local_transport(argv,timeout):
    if sys.platform!="linux":raise ValueError("GUEST_LINUX_REQUIRED")
    result=subprocess.run(argv,capture_output=True,check=False,timeout=timeout,cwd="/",
                          env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
    if result.returncode!=0 or result.stderr.strip() or len(result.stdout)>1048576:
        raise RuntimeError("GUEST_DOCKER_COMMAND_FAILED")
    return result.stdout.decode("ascii")


class GuestDocker:
    """Root-owned per-request operation ledger; trusted local test seams only."""
    def __init__(self,path,approved,guard,transport=local_transport):
        g.require_root()
        self.path=g.safe_dir(path)
        self.spec=spec.validate(approved)
        self.sha=spec.spec_hash(approved)
        self.rid=approved["request_id"]
        self.guard=guard;self.transport=transport
        if not callable(guard) or not callable(transport):raise ValueError("GUEST_DOCKER_LOCAL_INTERFACE")

    def _run(self,argv,op):
        if self.guard(op) is not True:raise ValueError("GUEST_DOCKER_GUARD")
        if tuple(argv[:len(o.DOCKER)])!=o.DOCKER:raise ValueError("GUEST_DOCKER_DAEMON")
        raw=self.transport(argv,20)
        if not isinstance(raw,str) or len(raw)>1048576:raise ValueError("GUEST_DOCKER_RESPONSE")
        return raw

    def _name(self,role,kind):
        if role not in c.ROLES:raise ValueError("GUEST_DOCKER_ROLE")
        return "docker-"+role+"."+kind+".json"

    def _get(self,role,kind):
        name=self._name(role,kind)
        return g.read(self.path,name) if os.path.lexists(self.path/name) else None

    def _publish(self,role,kind,value):
        g.publish(self.path,self._name(role,kind),value)

    def _history(self):
        hist={}
        ids=set()
        for role in c.ROLES:
            records={kind:self._get(role,kind) for kind in
                     ("create-claim","created","start-claim","started","remove-claim","removed")}
            missing=False
            for kind,rec in records.items():
                if rec is None:missing=True;continue
                if missing:raise ValueError("GUEST_DOCKER_HISTORY_ORDER")
                if kind.endswith("-claim"):
                    if rec.get("spec_sha256")!=self.sha or rec.get("role")!=role:
                        raise ValueError("GUEST_DOCKER_CLAIM_DRIFT")
                elif rec.get("claim_sha256")!=g.digest(records[{"created":"create-claim","started":"start-claim","removed":"remove-claim"}[kind]]):
                    raise ValueError("GUEST_DOCKER_RESULT_DRIFT")
            if records["created"] is not None:
                cr=records["created"]["receipt"]
                cid=c.checked_receipt(cr,cr)
                if cr["plan"]!=self.spec["plans"][role] or cid in ids or cid in self.spec["baseline"]["all"]:
                    raise ValueError("GUEST_DOCKER_CREATED_DRIFT")
                ids.add(cid)
                if records["started"] is not None:anchor.validate_started(cr,records["started"]["witness"])
            hist[role]=records
        return hist

    def _stable(self):
        hist=self._history()
        if any(v[op+"-claim"] is not None and v[result] is None
               for v in hist.values() for op,result in (("create","created"),("start","started"),("remove","removed"))):
            raise ValueError("GUEST_DOCKER_UNCERTAIN_OPERATION")
        return hist

    def census(self):
        def read(args):return self._run([*o.DOCKER,*args],"census")
        a=o._docker_snapshot(self.rid,read);b=o._docker_snapshot(self.rid,read)
        if a!=b or a["engine"]!=self.spec["baseline"]["engine"]:
            raise ValueError("GUEST_DOCKER_CENSUS_DRIFT")
        return b

    def _check_census(self,hist,current,extra=(),omit=(),starting=()):
        owned={v["created"]["receipt"]["container_id"] for v in hist.values()
               if v["created"] is not None and v["removed"] is None}
        owned=(owned|set(extra))-set(omit)
        base=self.spec["baseline"]
        may_run={v["created"]["receipt"]["container_id"] for v in hist.values()
                 if v["started"] is not None and v["removed"] is None}|set(starting)
        if (current["engine"]!=base["engine"] or current["request_id"]!=self.rid
                or set(current["all"])!=set(base["all"])|owned
                or set(current["request"])!=owned or set(current["legacy"])!=owned
                or not set(current["active"]).issubset(owned & may_run)):
            raise ValueError("GUEST_DOCKER_UNEXPECTED_CENSUS")

    def _inspect(self,role,cid):
        raw=self._run(read_argv(self.rid,"inspect",cid),"inspect")
        obj=json.loads(raw,object_pairs_hook=g.unique_pairs)
        if not isinstance(obj,list) or len(obj)!=1:raise ValueError("GUEST_DOCKER_INSPECT")
        receipt=c.inspect_receipt(self.spec["plans"][role],cid,self.spec["baseline"]["engine"],obj[0])
        return raw,obj[0],receipt

    def _image(self):
        raw=self._run([*o.DOCKER,"image","inspect",self.spec["image_ref"]],"preflight")
        rows=json.loads(raw,object_pairs_hook=g.unique_pairs)
        if (not isinstance(rows,list) or len(rows)!=1 or not isinstance(rows[0],dict)
                or rows[0].get("Id")!=self.spec["plans"]["plain"]["image_id"]
                or self.spec["image_ref"] not in (rows[0].get("RepoDigests") or [])):
            raise ValueError("GUEST_DOCKER_PINNED_IMAGE_DRIFT")
        return rows[0]

    def preflight(self):
        hist=self._stable()
        if any(v["created"] is not None for v in hist.values()):
            raise ValueError("GUEST_DOCKER_PREFLIGHT_AFTER_CREATE")
        current=self.census()
        if not o.docker_residual_free(self.spec["baseline"],current):
            raise ValueError("GUEST_DOCKER_PREFLIGHT_CENSUS")
        image=self._image()
        result={"spec_sha256":self.sha,"census":current,"image_id":image["Id"],
                "image_ref":self.spec["image_ref"],"inspect_sha256":g.digest(image)}
        g.publish(self.path,"docker-preflight.json",result)
        return result

    def _barrier_paths(self):
        import remote_qa_guest_launch as launch
        req=launch.protected_dir(launch.STATE/self.rid)
        shared=launch.protected_dir(req/"load-barrier")
        parent=launch.protected_dir(req/"docker")
        for p in (req,shared,parent,req/"docker-host",parent/"plain",parent/"ros"):
            launch.native_root_device(p)
        if str(shared)!=self.spec["plans"]["plain"]["barrier"] or str(shared)!=self.spec["plans"]["ros"]["barrier"]:
            raise ValueError("GUEST_DOCKER_BARRIER_PATH")
        return shared,{"host":req/"docker-host","plain":parent/"plain","ros":parent/"ros"}

    def _running_pair(self):
        hist=self._stable()
        if not all(v["started"] is not None and v["removed"] is None for v in hist.values()):
            raise ValueError("GUEST_DOCKER_BARRIER_RUNNING_PAIR")
        current=self.census();self._check_census(hist,current)
        ids={v["created"]["receipt"]["container_id"] for v in hist.values()}
        if set(current["active"])!=ids:raise ValueError("GUEST_DOCKER_BARRIER_RUNNING_PAIR")
        for role,v in hist.items():
            _,obj,receipt=self._inspect(role,v["created"]["receipt"]["container_id"])
            if receipt["status"]!="running" or obj["State"]["StartedAt"]!=v["started"]["witness"]["started_at"]:
                raise ValueError("GUEST_DOCKER_BARRIER_IDENTITY")
        return hist

    def sampling_ready(self):
        if self.guard("sampler-ready") is not True:raise ValueError("GUEST_DOCKER_GUARD")
        self._running_pair()
        shared,outputs=self._barrier_paths()
        if any(shared.iterdir()):raise ValueError("GUEST_DOCKER_BARRIER_ATTEMPTED")
        try:rows=barrier.ready_hints(outputs,self.rid,self.spec["uid"],self.spec["gid"])
        except FileNotFoundError:return {"ready":False,"rows":None}
        return {"ready":True,"rows":rows}

    def release_sampling(self):
        if self.guard("release-sampling") is not True:raise ValueError("GUEST_DOCKER_GUARD")
        self._running_pair()
        shared,outputs=self._barrier_paths()
        if any(shared.iterdir()):raise ValueError("GUEST_DOCKER_BARRIER_ATTEMPTED")
        claim={"spec_sha256":self.sha,"request_id":self.rid,"operation":"release-sampling"}
        g.publish(self.path,"docker-sampling-release.claim.json",claim)
        result=barrier.publish_release(shared,outputs,self.rid,self.sha,self.spec["uid"],self.spec["gid"],
                                       lambda:self.guard("release-sampling"))
        g.publish(self.path,"docker-sampling-release.json",{"claim_sha256":g.digest(claim),"release":result})
        return result

    def operation(self,op,role=None):
        if op=="sampler-ready" and role is None:return self.sampling_ready()
        if op=="release-sampling" and role is None:return self.release_sampling()
        if op=="preflight" and role is None:return self.preflight()
        if op in ("engine","all","active","request","legacy") and role is None:
            return self._run(read_argv(self.rid,op),"census")
        if op not in MUTATIONS+("inspect","anchor") or role not in c.ROLES:
            raise ValueError("GUEST_DOCKER_OPERATION")
        hist=self._stable()
        row=hist[role]
        if op=="create":
            pre=g.read(self.path,"docker-preflight.json")
            if pre["spec_sha256"]!=self.sha or pre["census"]!=self.spec["baseline"]:
                raise ValueError("GUEST_DOCKER_PREFLIGHT_BINDING")
            if row["created"] is not None or any(v["start-claim"] is not None for v in hist.values()):
                raise ValueError("GUEST_DOCKER_CREATE_ORDER")
            self._check_census(hist,self.census())
            self._image()
            argv=c.create_argv(self.spec["plans"][role])
            claim={"spec_sha256":self.sha,"role":role,"argv_sha256":g.digest(argv)}
            self._publish(role,"create-claim",claim)
            raw=self._run(argv,"create")
            cid=c.parse_created_id(raw)
            if cid in self.spec["baseline"]["all"] or any(v["created"] and v["created"]["receipt"]["container_id"]==cid for v in hist.values()):
                raise ValueError("GUEST_DOCKER_ID_REUSED")
            _,obj,receipt=self._inspect(role,cid)
            c.checked_receipt(receipt,receipt)
            self._check_census(hist,self.census(),extra=(cid,))
            self._publish(role,"created",{"claim_sha256":g.digest(claim),"receipt":receipt,"inspect_sha256":g.digest(obj)})
            return raw
        if row["created"] is None or row["removed"] is not None:raise ValueError("GUEST_DOCKER_NOT_OWNED")
        created=row["created"]["receipt"];cid=created["container_id"]
        if op=="inspect":return self._inspect(role,cid)[0]
        if op=="anchor":
            if row["started"] is None:raise ValueError("GUEST_DOCKER_NOT_STARTED")
            return anchor.observe(created,row["started"]["witness"],lambda argv:self._run(argv,"anchor"))
        self._check_census(hist,self.census())
        _,obj,fresh=self._inspect(role,cid)
        if op=="start":
            if row["started"] is not None or not all(v["created"] is not None for v in hist.values()):
                raise ValueError("GUEST_DOCKER_START_ORDER")
            argv=c.lifecycle_argv(created,fresh,"start-detached")
        else:
            if (row["started"] is None or obj["State"]["ExitCode"]!=0
                    or obj["State"]["StartedAt"]!=row["started"]["witness"]["started_at"]
                    or fresh["status"]!="exited"):
                raise ValueError("GUEST_DOCKER_REMOVE_NOT_EXIT0")
            # Both must have naturally exited before either is removed.
            for other,v in hist.items():
                if v["removed"] is not None:continue
                if v["started"] is None:raise ValueError("GUEST_DOCKER_REMOVE_ORDER")
                _,other_obj,other_fresh=self._inspect(other,v["created"]["receipt"]["container_id"])
                if (other_fresh["status"]!="exited" or other_obj["State"]["ExitCode"]!=0
                        or other_obj["State"]["StartedAt"]!=v["started"]["witness"]["started_at"]):
                    raise ValueError("GUEST_DOCKER_REMOVE_ORDER")
            argv=c.lifecycle_argv(created,fresh,"remove")
        claim={"spec_sha256":self.sha,"role":role,"container_id":cid,"argv_sha256":g.digest(argv)}
        self._publish(role,op+"-claim",claim)
        raw=self._run(argv,op)
        if c.parse_created_id(raw)!=cid:raise ValueError("GUEST_DOCKER_RESPONSE_ID")
        current=self.census()
        if op=="start":
            _,obj,fresh=self._inspect(role,cid)
            if fresh["status"]!="running" or cid not in current["active"]:raise ValueError("GUEST_DOCKER_START_UNVERIFIED")
            self._check_census(hist,current,starting=(cid,))
            witness={"start_sha256":g.digest(claim),"container_id":cid,
                     "started_at":obj["State"]["StartedAt"],"inspect_sha256":g.digest(obj)}
            anchor.validate_started(created,witness)
            self._publish(role,"started",{"claim_sha256":g.digest(claim),"witness":witness})
        else:
            self._check_census(hist,current,omit=(cid,))
            self._publish(role,"removed",{"claim_sha256":g.digest(claim),"container_id":cid,"census_sha256":g.digest(current)})
        return raw
