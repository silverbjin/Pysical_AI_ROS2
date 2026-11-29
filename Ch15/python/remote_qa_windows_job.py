"""Windows native process containment primitive for RQA-06.

Only a trusted local caller's *existing process handle* is accepted.
No PID lookup, command execution, named job, breakaway flag, or WSL claim.
The worker must wait at its start gate until assignment succeeds. An
independent recovery task must live outside this job. Not yet an owner
deployment entrypoint: guest cgroups/containers need separate evidence.
"""
import ctypes
import os
from ctypes import wintypes as wt

if os.name=="nt":
    class BasicLimits(ctypes.Structure):
        _fields_=[("PerProcessUserTimeLimit",ctypes.c_longlong),
                  ("PerJobUserTimeLimit",ctypes.c_longlong),
                  ("LimitFlags",wt.DWORD),
                  ("MinimumWorkingSetSize",ctypes.c_size_t),
                  ("MaximumWorkingSetSize",ctypes.c_size_t),
                  ("ActiveProcessLimit",wt.DWORD),("Affinity",ctypes.c_size_t),
                  ("PriorityClass",wt.DWORD),("SchedulingClass",wt.DWORD)]

    class IoCounters(ctypes.Structure):
        _fields_=[(name,ctypes.c_ulonglong) for name in
                  ("ReadOperationCount","WriteOperationCount","OtherOperationCount",
                   "ReadTransferCount","WriteTransferCount","OtherTransferCount")]

    class ExtendedLimits(ctypes.Structure):
        _fields_=[("BasicLimitInformation",BasicLimits),("IoInfo",IoCounters),
                  ("ProcessMemoryLimit",ctypes.c_size_t),("JobMemoryLimit",ctypes.c_size_t),
                  ("PeakProcessMemoryUsed",ctypes.c_size_t),("PeakJobMemoryUsed",ctypes.c_size_t)]

    class Accounting(ctypes.Structure):
        _fields_=[(name,ctypes.c_longlong) for name in
                  ("TotalUserTime","TotalKernelTime","ThisPeriodTotalUserTime",
                   "ThisPeriodTotalKernelTime")]+[(name,wt.DWORD) for name in
                  ("TotalPageFaultCount","TotalProcesses","ActiveProcesses","TotalTerminatedProcesses")]

    k=ctypes.WinDLL("kernel32",use_last_error=True)
    k.CreateJobObjectW.argtypes=[ctypes.c_void_p,wt.LPCWSTR]
    k.CreateJobObjectW.restype=wt.HANDLE
    k.SetInformationJobObject.argtypes=[wt.HANDLE,ctypes.c_int,ctypes.c_void_p,wt.DWORD]
    k.SetInformationJobObject.restype=wt.BOOL
    k.QueryInformationJobObject.argtypes=[wt.HANDLE,ctypes.c_int,ctypes.c_void_p,wt.DWORD,ctypes.POINTER(wt.DWORD)]
    k.QueryInformationJobObject.restype=wt.BOOL
    k.AssignProcessToJobObject.argtypes=[wt.HANDLE,wt.HANDLE]
    k.AssignProcessToJobObject.restype=wt.BOOL
    k.TerminateJobObject.argtypes=[wt.HANDLE,wt.UINT]
    k.TerminateJobObject.restype=wt.BOOL
    k.CloseHandle.argtypes=[wt.HANDLE]
    k.CloseHandle.restype=wt.BOOL

def checked(value):
    if not value:raise ctypes.WinError(ctypes.get_last_error())
    return value

class OwnedWindowsJob:
    """Unnamed, non-inheritable native job, no breakaway, fail closed."""
    def __init__(self):
        if os.name!="nt":raise OSError("WINDOWS_REQUIRED")
        self.handle=checked(k.CreateJobObjectW(None,None))
        try:
            info=ExtendedLimits()
            info.BasicLimitInformation.LimitFlags=0x2000 # KILL_ON_JOB_CLOSE
            checked(k.SetInformationJobObject(self.handle,9,ctypes.byref(info),ctypes.sizeof(info)))
            actual=ExtendedLimits()
            checked(k.QueryInformationJobObject(self.handle,9,ctypes.byref(actual),ctypes.sizeof(actual),None))
            if actual.BasicLimitInformation.LimitFlags!=0x2000:
                raise RuntimeError("JOB_LIMITS_NOT_VERIFIED")
        except BaseException:
            self.close()
            raise
    def _live(self):
        if self.handle is None:raise RuntimeError("JOB_CLOSED")
        return self.handle
    def assign_waiting_process(self,process_handle):
        # Caller owns this actual creation handle and must not release the
        # start gate before successful assignment. Never accept a PID.
        if type(process_handle) is not int or process_handle<=0:
            raise ValueError("PROCESS_HANDLE_REQUIRED")
        checked(k.AssignProcessToJobObject(self._live(),process_handle))
    def active_processes(self):
        info=Accounting()
        checked(k.QueryInformationJobObject(self._live(),1,ctypes.byref(info),ctypes.sizeof(info),None))
        return int(info.ActiveProcesses)
    def terminate(self):
        # Terminate only processes in this job, not by name or PID.
        checked(k.TerminateJobObject(self._live(),73))
    def close(self):
        if self.handle is not None:
            checked(k.CloseHandle(self.handle))
            self.handle=None
    def __enter__(self):return self
    def __exit__(self,*exc):self.close()
