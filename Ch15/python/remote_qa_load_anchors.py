"""Host durable exact-ID container anchor evidence for a load phase.

The transport is a trusted fixed guest-local anchor interface, not an
arbitrary command input. Do not replace guest MONOTONIC with Windows QPC.
This module captures/validates anchors; it does not start a 620-second
load, certify clock rates or grant permission for actual owner dispatch.
"""
import os
import time

import remote_qa_container_anchor as anchor
import remote_qa_container_contract as contract
import remote_qa_concurrent_load as load
import remote_qa_container_receipts as receipts
import remote_qa_guest_gate as gate
import remote_qa_host_stage_gate as host
import remote_qa_recovery_journal as journal
import remote_qa_watchdog as watchdog

PHASES=("before","after")
SEAL="host-docker-anchors.json"


def _name(phase):
    if phase not in PHASES:raise ValueError("ANCHOR_PHASE")
    return "host-docker-anchors-"+phase+".json"


class LoadAnchors:
    def __init__(self,task,observe):
        if not isinstance(task,load.ConcurrentLoad) or not callable(observe):
            raise ValueError("ANCHOR_LOCAL_INTERFACE")
        self.task=task;self.observe=observe

    def _identity(self):
        t=self.task
        t._check("anchor-identity")
        with journal.locked(t.p):
            r=journal._read_unlocked(t.p)
            e=host._bound(t.p,r,t.execution_sha)
            arm,birth,expected=host._consumed(t.p,r,e,"docker")
            if host.read(t.p,host.stage_file("docker","consume"))!=expected:
                raise ValueError("ANCHOR_STAGE_NOT_CONSUMED")
            overlap=host.read(t.p,load.OVERLAP)
            if overlap.get("spec_sha256")!=t.sha:
                raise ValueError("ANCHOR_OVERLAP_DRIFT")
            created={role:t._created(role) for role in contract.ROLES}
            started={role:host.read(t.p,receipts.filename(role,"started")) for role in contract.ROLES}
            for role in contract.ROLES:
                cid=anchor.validate_started(created[role],started[role])
                if (cid!=t.ids[role] or overlap["roles"][role]["container_id"]!=cid
                        or overlap["roles"][role]["started_at"]!=started[role]["started_at"]):
                    raise ValueError("ANCHOR_OVERLAP_DRIFT")
            return arm["anchor"]["instance"],created,started

    def capture(self,phase):
        t=self.task
        name=_name(phase)
        if os.path.lexists(t.p/name) or os.path.lexists(t.p/(name+".claim")):
            raise FileExistsError("ANCHOR_PHASE_ALREADY_ATTEMPTED")
        instance,created,started=self._identity()
        if phase=="after":
            before=host.read(t.p,_name("before"))
            self._validate_phase(before,"before",instance,created,started)
        elif os.path.lexists(t.p/_name("after")):
            raise ValueError("ANCHOR_PHASE_ORDER")
        claim={"phase":phase,"spec_sha256":t.sha,"instance":instance}
        watchdog.marker(t.p,name+".claim",claim)
        rows={role:[] for role in contract.ROLES}
        # Interleave the roles so that the common window is measured rather
        # than assuming independent 600-second spans actually overlap.
        for _ in range(5):
            for role in contract.ROLES:
                t._check("anchor")
                rec=self.observe(created[role],started[role])
                rows[role].append(anchor.validate_receipt(rec,created[role],started[role],instance))
        result={**claim,"rows":rows}
        self._validate_phase(result,phase,instance,created,started)
        if self._identity()!=(instance,created,started):
            raise ValueError("ANCHOR_IDENTITY_DRIFT")
        watchdog.marker(t.p,name,result)
        return result

    def _validate_phase(self,obj,phase,instance,created,started):
        t=self.task
        if (not isinstance(obj,dict) or set(obj)!={"phase","spec_sha256","instance","rows"}
                or obj["phase"]!=phase or obj["spec_sha256"]!=t.sha or obj["instance"]!=instance
                or set(obj["rows"])!=set(contract.ROLES)):
            raise ValueError("ANCHOR_PHASE_RECEIPT")
        for role in contract.ROLES:
            rows=obj["rows"][role]
            if not isinstance(rows,list) or len(rows)!=5:raise ValueError("ANCHOR_PHASE_COUNT")
            previous=0;valid=0
            for row in rows:
                anchor.validate_receipt(row,created[role],started[role],instance)
                a,b=row["qpc_before_ns"],row["qpc_after_ns"]
                if a<previous:raise ValueError("ANCHOR_PHASE_ORDER")
                previous=b;valid+=int(b-a<=anchor.MAX_RTT_NS)
            if not valid:raise ValueError("ANCHOR_PHASE_RTT")
        ordered=[obj["rows"][role][i] for i in range(5) for role in contract.ROLES]
        if any(a["qpc_after_ns"]>b["qpc_before_ns"] for a,b in zip(ordered,ordered[1:])):
            raise ValueError("ANCHOR_INTERLEAVE_ORDER")
        return obj

    def seal(self):
        """Call before lifecycle cleanup, and require a full common window."""
        t=self.task
        instance,created,started=self._identity()
        before=self._validate_phase(host.read(t.p,_name("before")),"before",instance,created,started)
        after=self._validate_phase(host.read(t.p,_name("after")),"after",instance,created,started)
        for phase,obj in (("before",before),("after",after)):
            if host.read(t.p,_name(phase)+".claim")!={k:obj[k] for k in ("phase","spec_sha256","instance")}:
                raise ValueError("ANCHOR_CLAIM_DRIFT")
        all_rows={role:[{"phase":phase,"receipt":row} for phase,obj in (("before",before),("after",after)) for row in obj["rows"][role]] for role in contract.ROLES}
        selected={role:anchor.select(all_rows[role],created[role],started[role],instance) for role in contract.ROLES}
        common=anchor.common_window(selected["plain"],selected["ros"])
        if common["coverage_candidate"] is not True:raise ValueError("ANCHOR_COMMON_WINDOW_SHORT")
        result={"scope":"RQA_LOAD_ANCHOR_EVIDENCE_ONLY","spec_sha256":t.sha,"instance":instance,
                "before_sha256":gate.digest(before),"after_sha256":gate.digest(after),
                "common":common,"owner_environment_acceptance":False}
        watchdog.marker(t.p,SEAL,result)
        return result
