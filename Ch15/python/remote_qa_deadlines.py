"""Qualification duration contract, not a scheduler or remote operation.

The existing read-only Broker timeout remains unchanged. A future separate
qualification task must use the complete budget and a separate recovery task.
No live dispatch is enabled by these constants.
"""
from types import MappingProxyType

PHASE_SECONDS = 620
STAGE_TIMEOUTS = MappingProxyType({
    "apply": 120,
    "terminate": 60,
    "verify": 120,
    "postflight": 180,
    "collect": 3300,
    "evaluate": 180,
    "final": 120,
})
STAGE_TOTAL = sum(STAGE_TIMEOUTS.values())
# Bound overhead outside stage transport: ACL/pin checks, approval/handshake,
# evidence processing and process join. Deadline expiry stops the worker only.
WORKER_OVERHEAD = 420
WORKER_TIMEOUT = STAGE_TOTAL + WORKER_OVERHEAD
RECOVERY_TIMEOUT = 300
WORKER_TASK_LIMIT = 5400
# This task cannot be in the worker's Job Object or share its termination path.
RECOVERY_TASK_LIMIT = 6000
BROKER_SUBPROCESS_LIMIT = 1080
BROKER_TASK_LIMIT = 1200


def verify_budget(worker, recovery, worker_task, recovery_task):
    values = (worker, recovery, worker_task, recovery_task)
    if any(type(v) is not int or v <= 0 for v in values):
        raise ValueError("QUALIFICATION_BUDGET_TYPE")
    if worker < STAGE_TOTAL + WORKER_OVERHEAD or recovery < RECOVERY_TIMEOUT:
        raise ValueError("QUALIFICATION_BUDGET_STAGE_COVERAGE")
    if worker_task < worker + recovery + 120:
        raise ValueError("QUALIFICATION_WORKER_TASK_COVERAGE")
    if recovery_task < worker_task + recovery + 120:
        raise ValueError("QUALIFICATION_RECOVERY_TASK_COVERAGE")
    return True
