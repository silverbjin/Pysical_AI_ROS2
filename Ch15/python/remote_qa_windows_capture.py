"""Independent Windows QPC/UTC sampling for the request-owned collector.

No clock setting, no WSL command dispatcher, no remote operation. A trusted
local worker wraps the exact guest phase, owns this thread and the private
evidence directory, and supplies a fixed read-only anchor callback. Native
sampling success is not the full cross-layer clock gate.
"""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import threading
import time

import remote_qa_recovery_journal as journal
import remote_qa_guest_gate as gate
import remote_qa_guest_ownership as ownership
import remote_qa_watchdog as watchdog
import remote_qa_fixed_controller as controller
import remote_qa_restore_adapter as restore

PERIOD_NS=50_000_000
MAX_GAP_NS=250_000_000
MAX_BRACKET_NS=5_000_000
MAX_PHASE_S=900
MIN_VALID_NS=600_000_000_000
MAX_ANCHOR_RTT_NS=500_000_000


def anchor_argv(wsl,pin,manifest_sha,rid):
    controller.validate_wsl(wsl)
    journal.hexstr(pin,40) or _invalid_anchor()
    journal.hexstr(manifest_sha,64) or _invalid_anchor()
    ownership.request_id(rid)
    return [wsl,"--distribution","Ubuntu-24.04","--user","root","--exec",
            "/usr/bin/python3","-I","-B","/opt/ch15-rqa/"+pin+"/python/remote_qa_clock_anchor.py",
            pin,manifest_sha,rid]


def _invalid_anchor():
    raise ValueError("ANCHOR_SOURCE_IDENTITY")


def fixed_anchor(wsl,pin,manifest_sha,rid,transport):
    """Read-only exact source path; caller must already verify protected bundle."""
    argv=anchor_argv(wsl,pin,manifest_sha,rid)
    return controller.decode_receipt(restore.checked_transport(transport,argv,5,"CLOCK_ANCHOR_TRANSPORT"))


def windows_utc_reader():
    if os.name!="nt":
        raise ValueError("WINDOWS_PRECISE_UTC_REQUIRED")
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    fn=kernel.GetSystemTimePreciseAsFileTime
    fn.argtypes=[ctypes.POINTER(ctypes.c_ulonglong)]
    fn.restype=None
    def read():
        t=ctypes.c_ulonglong()
        fn(ctypes.byref(t))
        return (t.value-116444736000000000)*100
    return read


def windows_sample(read_utc,qpc=time.perf_counter_ns):
    a=qpc();value=read_utc();b=qpc();m=qpc()
    if any(type(v) is not int for v in (a,b,m,value)) or not 0<a<=b<=m or value<=0:
        raise ValueError("WINDOWS_CLOCK_SAMPLE")
    return {"scope":"windows","sim_time":None,"monotonic_ns":m,
            "reads":{"realtime":{"m0":a,"m1":b,"value_ns":value}}}


def validate_guest_anchor(obj,rid,instance):
    if (not isinstance(obj,dict) or set(obj)!={"scope","request_id","instance","sample"}
            or obj["scope"]!="RQA_GUEST_CLOCK_ANCHOR_V1" or obj["request_id"]!=rid
            or obj["instance"]!=instance):
        raise ValueError("GUEST_ANCHOR_IDENTITY")
    sample=obj["sample"]
    if (not isinstance(sample,dict) or set(sample)!={"scope","sim_time","monotonic_ns","reads"}
            or sample["scope"]!="wsl_host" or sample["sim_time"] is not None
            or type(sample["monotonic_ns"]) is not int or sample["monotonic_ns"]<=0
            or not isinstance(sample["reads"],dict)
            or set(sample["reads"])!={"realtime","monotonic_raw","boottime"}):
        raise ValueError("GUEST_ANCHOR_SAMPLE")
    for item in sample["reads"].values():
        if (not isinstance(item,dict) or set(item)!={"m0","m1","value_ns"}
                or any(type(x) is not int for x in item.values())
                or not 0<item["m0"]<=item["m1"]<=sample["monotonic_ns"]
                or item["m1"]-item["m0"]>MAX_BRACKET_NS or item["value_ns"]<=0):
            raise ValueError("GUEST_ANCHOR_BRACKET")
    return sample


def jsonline(f,obj):
    f.write(json.dumps(obj,separators=(",",":"),ensure_ascii=True,allow_nan=False)+"\n")


def sync(f):
    f.flush()
    os.fsync(f.fileno())


class _Window:
    """Bounded, non-daemon sampler owned by the qualification worker."""
    def __init__(self,path,read_utc):
        self.path=Path(path)
        self.read_utc=read_utc
        self.stop_event=threading.Event()
        self.ready=threading.Event()
        self.thread=None
        self.error=None
        self.count=0
        self.first=None
        self.last=None
        self.gaps=0
        self.bracket_failures=0

    def start(self):
        if self.thread is not None:
            raise RuntimeError("WINDOWS_SAMPLER_ALREADY_STARTED")
        self.thread=threading.Thread(target=self._sample,name="rqa-windows-qpc",daemon=False)
        self.thread.start()
        if not self.ready.wait(5) or self.error is not None:
            self.stop_event.set()
            self.thread.join(5)
            raise RuntimeError("WINDOWS_SAMPLER_NOT_READY")

    def _sample(self):
        try:
            with self.path.open("x",encoding="ascii",newline="\n",buffering=1) as f:
                begin=time.perf_counter_ns()
                deadline=begin
                while not self.stop_event.is_set():
                    if time.perf_counter_ns()-begin>=MAX_PHASE_S*1_000_000_000:
                        raise TimeoutError("WINDOWS_SAMPLER_DEADLINE")
                    row=windows_sample(self.read_utc)
                    m=row["monotonic_ns"]
                    if self.last is not None:
                        if m<=self.last:
                            raise ValueError("WINDOWS_QPC_NONMONOTONIC")
                        self.gaps+=int(m-self.last>MAX_GAP_NS)
                    if self.first is None:self.first=m
                    self.last=m
                    self.bracket_failures+=int(row["reads"]["realtime"]["m1"]-row["reads"]["realtime"]["m0"]>MAX_BRACKET_NS)
                    jsonline(f,row)
                    self.count+=1
                    if self.count==1:
                        sync(f);self.ready.set()
                    elif self.count%20==0:
                        f.flush()
                    deadline+=PERIOD_NS
                    now=time.perf_counter_ns()
                    if deadline<now:deadline=now+PERIOD_NS
                    self.stop_event.wait(max(0,deadline-now)/1e9)
                sync(f)
        except BaseException as exc:
            self.error=type(exc).__name__+":"+str(exc)
            self.ready.set()

    def assert_live(self):
        if self.thread is None or not self.thread.is_alive() or self.error is not None:
            raise RuntimeError("WINDOWS_SAMPLER_NOT_LIVE")

    def stop(self):
        if self.thread is None:raise RuntimeError("WINDOWS_SAMPLER_NOT_STARTED")
        self.stop_event.set()
        self.thread.join(5)
        if self.thread.is_alive():
            raise TimeoutError("WINDOWS_SAMPLER_STOP_UNVERIFIED")
        if self.error is not None:raise RuntimeError("WINDOWS_SAMPLER_FAILED:"+self.error)
        return {"samples":self.count,"first_qpc_ns":self.first,"last_qpc_ns":self.last,
                "duration_ns":self.last-self.first,"gaps":self.gaps,
                "wide_brackets":self.bracket_failures,
                "sha256":hashlib.sha256(journal.plain(self.path).read_bytes()).hexdigest()}


class WindowsPhaseCapture:
    """Context around one authorized idle/docker phase; no acceptance claim."""
    def __init__(self,phase_dir,rid,instance,anchor,guard):
        self.path=journal.safe_dir(phase_dir)
        if self.path.name not in ("idle","docker"):
            raise ValueError("WINDOWS_PHASE")
        self.rid=ownership.request_id(rid)
        if (not isinstance(instance,dict) or set(instance)!={"boot_id","pid1_start_ticks"}
                or not isinstance(instance["boot_id"],str) or not ownership.BOOT.fullmatch(instance["boot_id"])
                or not isinstance(instance["pid1_start_ticks"],str)
                or not instance["pid1_start_ticks"].isdigit() or int(instance["pid1_start_ticks"])<=0):
            raise ValueError("WINDOWS_PHASE_INSTANCE")
        self.instance=dict(instance)
        if not callable(anchor) or not callable(guard):
            raise ValueError("WINDOWS_PHASE_CALLBACK")
        self.anchor=anchor;self.guard=guard
        self.window=_Window(self.path/"windows.jsonl",windows_utc_reader())
        self.before=None
        self.after=None
        self.started=False

    def _check(self):
        if self.guard() is not True:raise ValueError("WINDOWS_PHASE_GUARD")
        self.window.assert_live()

    def _anchors(self,phase):
        rows=[]
        # Exactly five bounded read-only RPCs; do not silently use an
        # unsuccessful response or a different boot instance as an anchor.
        for _ in range(5):
            self._check()
            q0=time.perf_counter_ns()
            obj=self.anchor()
            q1=time.perf_counter_ns()
            sample=validate_guest_anchor(obj,self.rid,self.instance)
            row={"phase":phase,"qpc_before_ns":q0,"qpc_after_ns":q1,
                 "guest":sample,"exit":0}
            if not 0<q0<=q1:raise ValueError("ANCHOR_QPC")
            rows.append(row)
        valid=[x for x in rows if x["qpc_after_ns"]-x["qpc_before_ns"]<=MAX_ANCHOR_RTT_NS]
        if not valid:raise ValueError("ANCHOR_RTT")
        return rows,min(valid,key=lambda x:x["qpc_after_ns"]-x["qpc_before_ns"])

    def start(self):
        if self.started or any(os.path.lexists(self.path/name) for name in ("windows.jsonl","anchors.jsonl","windows-capture.json")):
            raise ValueError("WINDOWS_PHASE_ALREADY_ATTEMPTED")
        self.started=True
        self.window.start()
        try:
            rows,self.before=self._anchors("before")
            with (self.path/"anchors.jsonl").open("x",encoding="ascii",newline="\n") as f:
                for row in rows:jsonline(f,row)
                sync(f)
        except BaseException:
            self.window.stop()
            raise

    def assert_live(self):
        self._check()

    def finish(self):
        try:
            self._check()
            rows,self.after=self._anchors("after")
            with journal.plain(self.path/"anchors.jsonl").open("a",encoding="ascii",newline="\n") as f:
                for row in rows:jsonline(f,row)
                sync(f)
        finally:
            samples=self.window.stop()
        elapsed=self.after["qpc_before_ns"]-self.before["qpc_after_ns"]
        coverage=(samples["duration_ns"]>=MIN_VALID_NS and elapsed>=MIN_VALID_NS
                  and samples["gaps"]==0 and samples["wide_brackets"]==0)
        rec={"scope":"RQA_WINDOWS_PHASE_CAPTURE_ONLY","request_id":self.rid,
             "instance":self.instance,"phase":self.path.name,"samples":samples,
             "anchor_elapsed_lower_ns":elapsed,
             "anchors_sha256":hashlib.sha256(journal.plain(self.path/"anchors.jsonl").read_bytes()).hexdigest(),
             "coverage_candidate":coverage,"owner_environment_acceptance":False}
        watchdog.marker(self.path,"windows-capture.json",rec)
        return rec

    def abort(self):
        """Stop only this owned thread; never synthesize completion evidence."""
        if self.started and self.window.thread is not None:
            self.window.stop()
