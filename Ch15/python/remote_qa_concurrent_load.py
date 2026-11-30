"""Concurrent exact-ID load lifecycle coordinator, not a released WSL entrypoint.

Trusted transport runs only the generated argv on the local guest daemon.
The independent guard must establish live worker/recovery ownership and
protected deployment on every call. No uncertain mutation is retried, no
automatic failure cleanup or discovery by name/label is allowed.
"""
import json
import time

import remote_qa_container_contract as contract
import remote_qa_container_receipts as receipts
import remote_qa_guest_ownership as ownership
import remote_qa_guest_gate as gate
import remote_qa_host_stage_gate as host
import remote_qa_recovery_journal as journal
import remote_qa_watchdog as watchdog

OVERLAP="host-docker-overlap.json"


class ConcurrentLoad:
    def __init__(self,p,execution_sha,spec,transport,guard,deadline):
        self.p=journal.safe_dir(p)
        self.execution_sha=host.hexfield(execution_sha,64)
        self.spec=spec
        self.sha=receipts.spec_hash(spec)
        if not callable(transport) or not callable(guard):
            raise ValueError("DOCKER_LOCAL_INTERFACES")
        if type(deadline) not in (int,float) or not 0<deadline-time.monotonic()<=1700:
            raise ValueError("DOCKER_DEADLINE")
        self.deadline=deadline
        self.transport=transport;self.guard=guard
        self.ids={}

    def _check(self,op):
        with journal.locked(self.p):
            r=journal._read_unlocked(self.p)
            receipts._bound(self.p,r,self.execution_sha,self.spec)
            receipts._history(self.p,self.spec,self.sha)
        if self.guard(op,dict(r)) is not True:
            raise ValueError("DOCKER_INDEPENDENT_GUARD")
        remaining=self.deadline-time.monotonic()
        if remaining<1:raise TimeoutError("DOCKER_STAGE_DEADLINE")
        return min(30,int(remaining))

    def _run(self,argv,op):
        timeout=self._check(op)
        if tuple(argv[:len(ownership.DOCKER)])!=ownership.DOCKER:
            raise ValueError("DOCKER_FIXED_DAEMON")
        raw=self.transport(argv,timeout)
        if not isinstance(raw,str) or len(raw)>1048576:
            raise ValueError("DOCKER_RESPONSE")
        if time.monotonic()>=self.deadline:raise TimeoutError("DOCKER_STAGE_DEADLINE")
        return raw

    def census(self):
        def read(args):return self._run([*ownership.DOCKER,*args],"census")
        a=ownership._docker_snapshot(self.spec["request_id"],read)
        b=ownership._docker_snapshot(self.spec["request_id"],read)
        if a!=b:raise ValueError("DOCKER_CENSUS_DRIFT")
        if a["engine"]!=self.spec["baseline"]["engine"]:raise ValueError("DOCKER_ENGINE_DRIFT")
        return b

    def inspect(self,role):
        cid=self.ids[role]
        obj=json.loads(self._run([*ownership.DOCKER,"container","inspect",cid],"inspect"),
                       object_pairs_hook=gate.unique_pairs)
        if not isinstance(obj,list) or len(obj)!=1:raise ValueError("DOCKER_INSPECT_RESPONSE")
        contract.inspect_receipt(self.spec["plans"][role],cid,self.spec["baseline"]["engine"],obj[0])
        return obj[0]

    def _created(self,role):
        return receipts._created(self.spec,self.sha,role,host.read(self.p,receipts.filename(role,"created")))

    def _check_census(self,current):
        with journal.locked(self.p):
            r=journal._read_unlocked(self.p)
            receipts._bound(self.p,r,self.execution_sha,self.spec)
            hist=receipts._history(self.p,self.spec,self.sha)
            receipts._census(self.spec,hist,current)

    def create_both(self):
        """Create both exact IDs without starting either sampling window."""
        if self.ids:raise ValueError("DOCKER_LOAD_ALREADY_ATTEMPTED")
        engine=self.spec["baseline"]["engine"]
        # Create both, persist each exact ID before either can start.
        for role in contract.ROLES:
            self._check("create")
            receipts.claim_create(self.p,self.execution_sha,self.spec,role,self.census())
            raw=self._run(contract.create_argv(self.spec["plans"][role]),"create")
            cid=contract.parse_created_id(raw)
            self.ids[role]=cid
            receipts.record_created(self.p,self.execution_sha,self.spec,role,raw,engine,self.inspect(role),self.census())
        return dict(self.ids)

    def start_created(self):
        """Start only both IDs created in this same live coordinator."""
        if set(self.ids)!=set(contract.ROLES):raise ValueError("DOCKER_BOTH_CREATED_REQUIRED")
        engine=self.spec["baseline"]["engine"]
        for role in contract.ROLES:
            obj=self.inspect(role)
            receipts.claim_start(self.p,self.execution_sha,self.spec,role,engine,obj,self.census())
            created=self._created(role)
            fresh=contract.inspect_receipt(created["plan"],created["container_id"],engine,obj)
            argv=contract.lifecycle_argv(created,fresh,"start-detached")
            raw=self._run(argv,"start")
            # Docker detached start echoes the exact full ID when passed a full ID.
            if contract.parse_created_id(raw)!=created["container_id"]:
                raise ValueError("DOCKER_START_ID_DRIFT")
            receipts.record_started(self.p,self.execution_sha,self.spec,role,engine,self.inspect(role),self.census())
        return self.observe_overlap()

    def start_both(self):
        # Compatibility with earlier isolated lifecycle fixtures.
        self.create_both()
        return self.start_created()

    def observe_overlap(self):
        """Both real containers simultaneously active; not duration evidence."""
        current=self.census()
        self._check_census(current)
        if set(current["active"])!=set(self.ids.values()) or len(self.ids)!=2:
            raise ValueError("DOCKER_NOT_CONCURRENT")
        observed={}
        for role in contract.ROLES:
            obj=self.inspect(role)
            started=host.read(self.p,receipts.filename(role,"started"))
            if (obj["State"]["Status"]!="running" or obj["State"]["StartedAt"]!=started["started_at"]
                    or started["container_id"]!=self.ids[role]):
                raise ValueError("DOCKER_RUNNING_IDENTITY")
            observed[role]={"container_id":self.ids[role],"started_at":started["started_at"],
                            "inspect_sha256":gate.digest(obj)}
        if self.census()!=current:raise ValueError("DOCKER_OVERLAP_DRIFT")
        witness={"scope":"RQA_DOCKER_CONCURRENT_START_ONLY","spec_sha256":self.sha,
                 "roles":observed,"census_sha256":gate.digest(current),
                 "owner_environment_acceptance":False}
        watchdog.marker(self.p,OVERLAP,witness)
        return witness

    def finish(self):
        """Observe natural exit0 of both, then remove exact IDs only.

        Must be called after collection. No stop, force, or retry on failure.
        """
        overlap=host.read(self.p,OVERLAP)
        if overlap.get("spec_sha256")!=self.sha or set(overlap.get("roles",{}))!=set(contract.ROLES):
            raise ValueError("DOCKER_OVERLAP_REQUIRED")
        for role in contract.ROLES:
            started=host.read(self.p,receipts.filename(role,"started"))
            row=overlap["roles"][role]
            if (row["container_id"]!=self.ids[role] or row["started_at"]!=started["started_at"]):
                raise ValueError("DOCKER_OVERLAP_IDENTITY")
        engine=self.spec["baseline"]["engine"]
        # During a legitimate concurrent shutdown the active set can
        # shrink between the two census snapshots. Do not weaken census
        # equality or retry mutation: first observe BOTH exact exits,
        # then require stable census and revalidate both terminal states.
        exited={}
        while len(exited)!=len(contract.ROLES):
            for role in contract.ROLES:
                obj=self.inspect(role)
                state=obj["State"]
                started=host.read(self.p,receipts.filename(role,"started"))
                if state["StartedAt"]!=started["started_at"]:raise ValueError("DOCKER_RESTART_DRIFT")
                if state["Status"]=="exited":
                    if type(state["ExitCode"]) is not int or state["ExitCode"]!=0:
                        raise ValueError("DOCKER_NONZERO_EXIT")
                    if role in exited and state!=exited[role]["State"]:raise ValueError("DOCKER_EXIT_DRIFT")
                    exited[role]=obj
                elif state["Status"]!="running" or role in exited:
                    raise ValueError("DOCKER_UNEXPECTED_STATE")
            if len(exited)!=len(contract.ROLES):
                self._check("wait")
                time.sleep(.25)
        current=self.census()
        self._check_census(current)
        if current["active"]:raise ValueError("DOCKER_EXIT_CENSUS_ACTIVE")
        for role in contract.ROLES:
            obj=self.inspect(role)
            if obj["State"]!=exited[role]["State"]:raise ValueError("DOCKER_EXIT_DRIFT")
            receipts.record_exit(self.p,self.execution_sha,self.spec,role,engine,obj,current)
        for role in contract.ROLES:
            obj=self.inspect(role)
            receipts.claim_remove(self.p,self.execution_sha,self.spec,role,engine,obj,self.census())
            created=self._created(role)
            fresh=contract.inspect_receipt(created["plan"],created["container_id"],engine,obj)
            raw=self._run(contract.lifecycle_argv(created,fresh,"remove"),"remove")
            if contract.parse_created_id(raw)!=created["container_id"]:raise ValueError("DOCKER_REMOVE_ID_DRIFT")
            receipts.record_removed(self.p,self.execution_sha,self.spec,role,self.census())
        current=self.census()
        sealed=receipts.seal_complete(self.p,self.execution_sha,self.spec,current)
        return {"scope":"RQA_CONCURRENT_LIFECYCLE_ONLY","overlap_sha256":gate.digest(overlap),
                "lifecycle_sha256":sealed,"census":current,"owner_environment_acceptance":False}
