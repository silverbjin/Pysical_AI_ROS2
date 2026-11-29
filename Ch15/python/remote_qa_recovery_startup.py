"""Startup/logon recovery discovery and trusted native integration seam.

This is not an installed task, CLI, or production backend. No remote caller
can supply the callbacks. A future independent task must verify its own ACL,
immutable source and real Windows/guest/Docker quiescence before invoking
the fixed restoration adapter. This module only arbitrates durable state.
"""
import os

import remote_qa_recovery_journal as journal
import remote_qa_watchdog as watchdog
import remote_qa_restore_adapter as adapter


def _present(path):
    # A broken symlink is still evidence, never equivalent to absence.
    return os.path.lexists(path)


def _result(decision, record=None):
    result = {"scope": "RQA_STARTUP_RECOVERY_NATIVE_BOUNDARY_ONLY",
              "decision": decision, "owner_environment_acceptance": False,
              "actual_lab_verified": False, "main_merge_authorized": False}
    if record is not None:
        result.update(request_id=record["request_id"], phase=record["phase"],
                      baseline_sha256=record["baseline_sha256"])
    return result


def _prior_restore(p):
    return any(_present(q) for q in (
        p / "restore-attempt.json", p / "restore-dispatch.json",
        p / "guest" / "restore-attempt.json", p / "guest" / "restored.json"))


def _bound_mutation(p, record):
    if journal.read(p) != record or record["phase"] != "MUTATION_POSSIBLE":
        raise ValueError("STARTUP_JOURNAL_DRIFT")
    if _prior_restore(p):
        raise ValueError("PREVIOUS_RESTORE_REVIEW_REQUIRED")
    expected = watchdog.binding(record)
    watchdog.check_binding(p, "worker-claim.json", expected)
    watchdog.check_binding(p, "watchdog-observed.json", expected)
    # Verify the archived baseline, backup and actual apply-attempt binding.
    # This does not prove the current guest has no live descendants.
    adapter.verify_baseline(p, record)


def _scan_locked(root):
    open_records = []
    for p in sorted(root.iterdir(), key=lambda item: item.name):
        if p.name == "state.lock":
            journal.plain(p)
            continue
        if not journal.hexstr(p.name, 32):
            raise ValueError("UNREVIEWED_STATE_ENTRY")
        record = journal.read(p)
        if record["phase"] != "CLOSED":
            open_records.append((p, record))
    if len(open_records) > 1:
        return _result("MULTIPLE_OPEN_TRANSACTIONS_REVIEW_REQUIRED"), None, None
    if not open_records:
        return _result("NO_OPEN_TRANSACTION"), None, None
    p, record = open_records[0]
    phase = record["phase"]
    if phase in ("ARMED", "APPROVAL_CONSUMED"):
        return _result("HOLD_NO_RETRY", record), None, None
    if phase == "RESTORED":
        return _result("RESTORED_REVIEW_REQUIRED", record), None, None
    # An existing restoration attempt always blocks automatic repeat.
    if _prior_restore(p):
        return _result("PREVIOUS_RESTORE_REVIEW_REQUIRED", record), None, None
    with watchdog.try_lease(p) as acquired:
        if not acquired:
            return _result("WORKER_ACTIVE_REVIEW_REQUIRED", record), None, None
        # Re-evaluate after acquiring the released worker lease.
        record_now = journal.read(p)
        if record_now != record:
            return _result("JOURNAL_DRIFT_REVIEW_REQUIRED", record_now), None, None
        if _prior_restore(p):
            return _result("PREVIOUS_RESTORE_REVIEW_REQUIRED", record), None, None
        if not _present(p / "guest" / "apply-attempt.json"):
            # A crash before the marker is not evidence of unchanged service.
            return _result("MUTATION_POSSIBLE_NO_APPLY_RECEIPT", record), None, None
        _bound_mutation(p, record)
    return _result("INDEPENDENT_GUARD_REQUIRED", record), p, record


def discover(root):
    """Read-only startup scan; no service writes, no replay, no auto-close."""
    try:
        root = journal.safe_dir(root)
        with journal.locked(root):
            return _scan_locked(root)[0]
    except Exception as exc:
        return dict(_result("RECOVERY_STATE_REVIEW_REQUIRED"),
                    error_type=type(exc).__name__)


def recover_pending(root, restore, pre_restore, timeout_s=300):
    """Trusted local fixture seam for the first independent restore attempt.

    Hold root arbitration across selection and watch; the watchdog holds the
    per-request worker lease across the final guard and exclusive claim.
    Never replay the original worker or automatically close the journal.
    """
    try:
        if not callable(restore) or not callable(pre_restore):
            raise ValueError("TRUSTED_RECOVERY_CALLBACK_REQUIRED")
        root = journal.safe_dir(root)
        with journal.locked(root):
            result, p, expected = _scan_locked(root)
            if p is None:
                return result
            def guard(record):
                if record != expected:
                    raise ValueError("STARTUP_JOURNAL_DRIFT")
                _bound_mutation(p, record)
                return pre_restore(p, record) is True
            witness = watchdog.watch(p, lambda record: restore(p, record),
                                     timeout_s=timeout_s, pre_restore=guard)
            result["decision"] = witness["decision"]
            result["initial_phase"] = expected["phase"]
            result["phase"] = journal.read(p)["phase"]
            result["watchdog"] = witness
            return result
    except Exception as exc:
        return dict(_result("RECOVERY_STATE_REVIEW_REQUIRED"),
                    error_type=type(exc).__name__)
