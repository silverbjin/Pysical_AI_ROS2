"""Read-only ownership observations for the future RQA-06 guest supervisor.

No process/container termination, no service writes, no CLI. An empty group
and a matching Docker census are necessary observations, NOT authorization.
The production caller must still seal dispatch, prove containment from birth,
bind the protected receipt to the journal, and hold the independent lease.
"""
import os
from pathlib import Path
import re
import subprocess
import sys

CGROUP_ROOT = Path("/sys/fs/cgroup")
BOOT_ID = Path("/proc/sys/kernel/random/boot_id")
DOCKER = ("/usr/bin/docker", "--host", "unix:///var/run/docker.sock")
REQUEST_LABEL = "ch15.rqa.request"
LEGACY_LABEL = "ch15.clock.diagnostic"
HEX32 = re.compile(r"[0-9a-f]{32}")
HEX64 = re.compile(r"[0-9a-f]{64}")
BOOT = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


def request_id(value):
    if not isinstance(value, str) or not HEX32.fullmatch(value):
        raise ValueError("REQUEST_ID")
    return value


def process_start_ticks(raw, pid):
    # /proc/PID/stat field 2 can contain spaces and parentheses.
    if type(pid) is not int or pid < 1:
        raise ValueError("PID")
    head, sep, tail = raw.rpartition(")")
    fields = tail.split()
    if (not sep or not head.startswith(str(pid) + " (")
            or len(fields) < 20 or not fields[19].isascii()
            or not fields[19].isdigit() or int(fields[19]) <= 0):
        raise ValueError("PROC_STAT")
    return int(fields[19])


def guest_instance():
    if sys.platform != "linux":
        raise ValueError("LINUX_REQUIRED")
    boot = BOOT_ID.read_text(encoding="ascii").strip()
    if not BOOT.fullmatch(boot):
        raise ValueError("BOOT_ID")
    return {"boot_id": boot,
            "pid1_start_ticks": str(process_start_ticks(
                Path("/proc/1/stat").read_text(encoding="utf-8"), 1))}


def parse_events(raw):
    values = {}
    for line in raw.splitlines():
        parts = line.split()
        if len(parts) != 2 or parts[0] in values or not parts[1].isascii() or not parts[1].isdigit():
            raise ValueError("CGROUP_EVENTS")
        values[parts[0]] = int(parts[1])
    if values.get("populated") not in (0, 1):
        raise ValueError("CGROUP_POPULATED")
    return values["populated"]


def group_name(rid):
    # A top-level slice avoids the scope disappearing when its last process
    # exits. Production must explicitly retain the slice until review.
    return "ch15rqa" + request_id(rid) + ".slice"


def _mount_is_unified():
    # Require the actual root mount, not a private subtree or cgroup v1.
    matches = []
    for line in Path("/proc/self/mountinfo").read_text(encoding="utf-8").splitlines():
        left, sep, right = line.partition(" - ")
        if sep and len(left.split()) >= 6 and left.split()[4] == str(CGROUP_ROOT):
            matches.append((left.split()[3], right.split()[0]))
    return matches == [("/", "cgroup2")]


def observe_group(rid):
    """Read a request-specific cgroup without following symlinks.

    Absence, replaced inode, changed instance or a read error is never an
    empty-group witness. The future owner must retain this group until recovery.
    """
    name = group_name(rid)
    before = guest_instance()
    if not _mount_is_unified():
        raise ValueError("CGROUP_V2_MOUNT")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    fds = []
    try:
        for component in (str(CGROUP_ROOT), name):
            fd = os.open(component, flags, **({"dir_fd": fds[-1]} if fds else {}))
            fds.append(fd)
        stat = os.fstat(fds[-1])
        ev = os.open("cgroup.events", os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fds[-1])
        with os.fdopen(ev, "rb") as stream:
            raw = stream.read(4097)
        if len(raw) > 4096:
            raise ValueError("CGROUP_EVENTS_SIZE")
        populated = parse_events(raw.decode("ascii"))
        current = os.stat(name, dir_fd=fds[-2], follow_symlinks=False)
        if (current.st_dev, current.st_ino) != (stat.st_dev, stat.st_ino) or guest_instance() != before:
            raise ValueError("CGROUP_IDENTITY_DRIFT")
        return {"request_id": rid, "instance": before, "device": stat.st_dev,
                "inode": stat.st_ino, "populated": populated}
    finally:
        for fd in reversed(fds):
            os.close(fd)


def group_empty(expected, observed):
    """Validate receipt equality and recursive empty state, not permission."""
    keys = {"request_id", "instance", "device", "inode", "populated"}
    for item in (expected, observed):
        if not isinstance(item, dict) or set(item) != keys:
            raise ValueError("CGROUP_RECEIPT")
        request_id(item["request_id"])
        instance = item["instance"]
        if (not isinstance(instance, dict) or set(instance) != {"boot_id", "pid1_start_ticks"}
                or not isinstance(instance["boot_id"], str) or not BOOT.fullmatch(instance["boot_id"])
                or not isinstance(instance["pid1_start_ticks"], str)
                or not re.fullmatch(r"[1-9][0-9]*", instance["pid1_start_ticks"])
                or type(item["device"]) is not int or item["device"] < 0
                or type(item["inode"]) is not int or item["inode"] <= 0
                or type(item["populated"]) is not int or item["populated"] not in (0, 1)):
            raise ValueError("CGROUP_RECEIPT")
    return (expected["populated"] == 1 and observed["populated"] == 0
            and all(expected[k] == observed[k] for k in keys - {"populated"}))


def parse_ids(raw):
    ids = raw.splitlines()
    if any(not HEX64.fullmatch(x) for x in ids) or len(set(ids)) != len(ids):
        raise ValueError("DOCKER_ID_CENSUS")
    return sorted(ids)


def _docker_read(args):
    if sys.platform != "linux":
        raise ValueError("LINUX_REQUIRED")
    result = subprocess.run([*DOCKER, *args], capture_output=True, timeout=20,
                            check=False, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
    if result.returncode != 0 or result.stderr.strip() or len(result.stdout) > 1048576:
        raise RuntimeError("DOCKER_READ_FAILED")
    return result.stdout.decode("ascii")


def _docker_snapshot(rid, read):
    request_id(rid)
    engine = read(("info", "--format", "{{.ID}}")).strip()
    if not re.fullmatch(r"[A-Za-z0-9:-]{8,128}", engine):
        raise ValueError("DOCKER_ENGINE_ID")
    all_args = ("container", "ls", "--all", "--quiet", "--no-trunc")
    active_args = ("container", "ls", "--quiet", "--no-trunc")
    result = {"engine": engine, "request_id": rid,
              "all": parse_ids(read(all_args)),
              "active": parse_ids(read(active_args)),
              "request": parse_ids(read((*all_args, "--filter", "label=" + REQUEST_LABEL + "=" + rid))),
              "legacy": parse_ids(read((*all_args, "--filter", "label=" + LEGACY_LABEL)))}
    if any(not set(result[k]).issubset(result["all"]) for k in ("active", "request", "legacy")):
        raise ValueError("DOCKER_CENSUS_DRIFT")
    return result


def observe_docker(rid):
    """Two full read-only censuses, including stopped containers."""
    first = _docker_snapshot(rid, _docker_read)
    second = _docker_snapshot(rid, _docker_read)
    if first != second:
        raise ValueError("DOCKER_CENSUS_DRIFT")
    return second


def docker_residual_free(baseline, current):
    """Require same daemon and preexisting IDs, zero active/diagnostic objects.

    A label alone never grants removal permission. Even a stopped container
    or one not tagged by the diagnostic is a blocker if it is newly present.
    """
    keys = {"engine", "request_id", "all", "active", "request", "legacy"}
    for item in (baseline, current):
        if not isinstance(item, dict) or set(item) != keys:
            raise ValueError("DOCKER_RECEIPT")
        request_id(item["request_id"])
        if not isinstance(item["engine"], str) or not re.fullmatch(r"[A-Za-z0-9:-]{8,128}", item["engine"]):
            raise ValueError("DOCKER_ENGINE_ID")
        for key in ("all", "active", "request", "legacy"):
            ids = item[key]
            if not isinstance(ids, list) or any(not isinstance(x, str) for x in ids) or parse_ids("\n".join(ids)) != ids:
                raise ValueError("DOCKER_RECEIPT_IDS")
        if any(not set(item[k]).issubset(item["all"]) for k in ("active", "request", "legacy")):
            raise ValueError("DOCKER_CENSUS_DRIFT")
    return (baseline == current and not any(baseline[k] for k in ("active", "request", "legacy")))
