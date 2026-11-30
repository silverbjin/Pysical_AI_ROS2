"""Independent read-only comparison of three P2 snapshots. No registry writes."""
import argparse
import json
import re
from pathlib import Path

ROOT = r"HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\W32Time"
PEERS = {"time.windows.com,0x8", "time.windows.com,0x9"}
STATE_KEYS = {"state", "start", "delayed", "type", "peers", "ntp_enabled"}

def unique(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("duplicate JSON key")
        result[k] = v
    return result

def load(text):
    return json.loads(text, object_pairs_hook=unique)

def normalize(s):
    if set(s) != {"state", "registry_json", "qc", "triggers", "tasks_json"}:
        raise ValueError("snapshot shape")
    state = dict(s["state"])
    if set(state) != STATE_KEYS or state["peers"] not in PEERS:
        raise ValueError("state shape/peer")
    peer = state["peers"]
    state["peers"] = "time.windows.com,0x9"
    rows = load(s["registry_json"])
    if not isinstance(rows, list) or not rows:
        raise ValueError("registry shape")
    seen = set()
    found = 0
    for row in rows:
        if set(row) != {"key", "name", "kind", "value_json"} or any(type(v) is not str for v in row.values()):
            raise ValueError("row shape")
        key = row["key"] + "|" + row["name"]
        if key.casefold() in seen:
            raise ValueError("duplicate row")
        seen.add(key.casefold())
        kind, raw = row["kind"], row["value_json"]
        if key == ROOT + r"\Parameters|NtpServer":
            if kind != "String" or load(raw) != peer:
                raise ValueError("peer row")
            found += 1
            row["value_json"] = '"time.windows.com,0x9"'
        elif key == ROOT + r"\Config|LastKnownGoodTime":
            if kind != "QWord" or not re.fullmatch(r"\d{1,19}", raw) or int(raw) > 2**63 - 1:
                raise ValueError("runtime QWord")
            row["value_json"] = "0"
        elif key == ROOT + r"\Config\Status|LastGoodSampleInfo":
            v = load(raw)
            if kind != "String" or not isinstance(v, str) or not re.fullmatch(r"[0-9]{1,19};time\.windows\.com,0x[89]", v):
                raise ValueError("runtime sample")
            row["value_json"] = '"0;time.windows.com,0x9"'
        elif key == ROOT + r"\TimeProviders\NtpClient|SpecialPollTimeRemaining":
            v = load(raw)
            if kind != "MultiString" or not isinstance(v, list) or not 1 <= len(v) <= 16 or any(
                not isinstance(x, str) or (x != "" and not re.fullmatch(r"time\.windows\.com,[0-9a-fA-F]{1,16}", x)) for x in v
            ):
                raise ValueError("runtime poll")
            row["value_json"] = '["time.windows.com,0"]'
    if found != 1:
        raise ValueError("peer missing")
    return {"state": state, "registry": rows, "qc": s["qc"], "triggers": s["triggers"], "tasks_json": s["tasks_json"]}

def compare(original, applied, current, audit):
    try:
        if original["state"]["peers"] != "time.windows.com,0x9" or applied["state"]["peers"] != "time.windows.com,0x8":
            raise ValueError("unexpected baseline")
        if original["state"]["state"] != "Running" or any(audit.get(k) is not True for k in ("backup_consistent", "management_clear", "recovery_idle")) or audit.get("clock_mutation") is not False:
            raise ValueError("audit guard")
        if audit.get("peer") != current["state"]["peers"]:
            raise ValueError("audit peer mismatch")
        same = normalize(original) == normalize(applied) == normalize(current)
        if not same:
            raise ValueError("static drift")
        return {"static_match": True, "row_count": len(load(current["registry_json"])),
                "legacy_static_match": audit.get("static_match"), "decision": "STATIC_MATCH_REVIEW_REQUIRED", "clock_mutation": False, "owner_acceptance": False}
    except (KeyError, TypeError, ValueError) as exc:
        return {"static_match": False, "decision": "P2_CONFIGURATION_CONFLICT_HOLD", "reason": str(exc),
                "clock_mutation": False, "owner_acceptance": False}

def main():
    p = argparse.ArgumentParser()
    for k in ("original", "applied", "current", "audit"):
        p.add_argument(k, type=Path)
    a = p.parse_args()
    result = compare(*(load(getattr(a, k).read_text(encoding="utf-8-sig")) for k in ("original", "applied", "current", "audit")))
    print(json.dumps(result, ensure_ascii=True))
    return 0 if result["static_match"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
