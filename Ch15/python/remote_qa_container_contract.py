"""Fixed request-owned Docker container contract for RQA-06.

No CLI and no live dispatch. The future protected supervisor must prove the
request's authority, seal dispatch, and persist the receipt before starting
a container. Never infer ownership from a name or label alone.
"""
import re
from pathlib import PurePosixPath

import remote_qa_guest_ownership as ownership

IMAGE = "ros@sha256:5147d3ae250ce754afd399f6bfec15b33dd4e473ca357e30432a3182031bfad6"
ROLES = ("plain", "ros")
ROLE_LABEL = "ch15.rqa.role"
IMAGE_ID = re.compile(r"sha256:[0-9a-f]{64}")
ENGINE = re.compile(r"[A-Za-z0-9:-]{8,128}")
COMMAND = 'if [[ $1 == ros ]]; then source /opt/ros/jazzy/setup.bash; extra=(--ros); else extra=(); fi; exec python3 /diag/clock_diag.py --scope container_idle --out /out/data --duration "$2" "${extra[@]}"'
BARRIER_COMMAND = 'if [[ $1 == ros ]]; then source /opt/ros/jazzy/setup.bash || exit 1; fi; exec /usr/bin/python3 -I -B /diag/remote_qa_container_sample.py "$1" "$2" "$3"'
ENV = {"PYTHONDONTWRITEBYTECODE": "1", "HOME": "/tmp", "ROS_LOG_DIR": "/tmp/roslog",
       "ROS_DOMAIN_ID": "96", "ROS_AUTOMATIC_DISCOVERY_RANGE": "LOCALHOST"}


def safe_path(value):
    # Fixed bind mounts, no Docker mount-option injection or traversal.
    if (not isinstance(value, str) or not value.startswith("/")
            or value == "/" or any(c in value for c in (",", "\n", "\r", "\0", ":"))
            or str(PurePosixPath(value)) != value or ".." in PurePosixPath(value).parts
            or value.startswith("//")):
        raise ValueError("BIND_PATH")
    return value


def plan(rid, role, engine, image_id, diag, output, uid, gid, barrier=None):
    ownership.request_id(rid)
    if role not in ROLES or not isinstance(engine, str) or not ENGINE.fullmatch(engine):
        raise ValueError("CONTAINER_ROLE_ENGINE")
    if not isinstance(image_id, str) or not IMAGE_ID.fullmatch(image_id):
        raise ValueError("IMAGE_ID")
    diag, output = safe_path(diag), safe_path(output)
    if diag == output or PurePosixPath(diag) in PurePosixPath(output).parents or PurePosixPath(output) in PurePosixPath(diag).parents:
        raise ValueError("BIND_OVERLAP")
    if any(type(v) is not int or v <= 0 for v in (uid, gid)):
        raise ValueError("NONROOT_CONTAINER_REQUIRED")
    result = {"request_id": rid, "role": role, "engine": engine, "image_id": image_id,
              "diag": diag, "output": output, "uid": uid, "gid": gid}
    if barrier is not None:
        barrier = safe_path(barrier)
        paths = tuple(PurePosixPath(x) for x in (diag, output, barrier))
        if any(a == b or a in b.parents or b in a.parents for i,a in enumerate(paths) for b in paths[i+1:]):
            raise ValueError("BARRIER_BIND_OVERLAP")
        result["barrier"] = barrier
    return result


def validate_plan(p):
    keys = {"request_id", "role", "engine", "image_id", "diag", "output", "uid", "gid"}
    if not isinstance(p, dict) or set(p) not in (keys, keys | {"barrier"}):
        raise ValueError("CONTAINER_PLAN_SCHEMA")
    if p != plan(**{("rid" if k == "request_id" else k): v for k, v in p.items()}):
        raise ValueError("CONTAINER_PLAN_DRIFT")


def name(p):
    return "ch15-rqa-" + p["request_id"] + "-" + p["role"]


def labels(p):
    return {ownership.REQUEST_LABEL: p["request_id"], ownership.LEGACY_LABEL: "1", ROLE_LABEL: p["role"]}


def command(p):
    return ["-c", BARRIER_COMMAND, "_", p["role"], "620", p["request_id"]] if "barrier" in p else ["-c", COMMAND, "_", p["role"], "620"]


def create_argv(p):
    """Fixed create only: no start, no pull, no auto-remove, no name cleanup."""
    validate_plan(p)
    args = [*ownership.DOCKER, "container", "create", "--pull", "never",
            "--name", name(p), "--network", "none", "--read-only", "--tmpfs", "/tmp",
            "--user", str(p["uid"]) + ":" + str(p["gid"])]
    for k, v in labels(p).items():
        args += ["--label", k + "=" + v]
    for k, v in ENV.items():
        args += ["--env", k + "=" + v]
    args += ["--mount", "type=bind,src=" + p["diag"] + ",dst=/diag,readonly",
             "--mount", "type=bind,src=" + p["output"] + ",dst=/out",
             ]
    if "barrier" in p:
        args += ["--mount", "type=bind,src=" + p["barrier"] + ",dst=/barrier,readonly"]
    args += ["--entrypoint", "bash", IMAGE, *command(p)]
    return args


def parse_created_id(raw):
    if not isinstance(raw, str) or not ownership.HEX64.fullmatch(raw.strip()) or len(raw.splitlines()) != 1:
        raise ValueError("CREATE_FULL_ID")
    return raw.strip()


def inspect_receipt(p, cid, engine, obj):
    """Normalize exact inspect evidence; caller must use the same local daemon.

    The full ID must come from successful create and be durably bound to the
    request before start. An uncertain create result cannot be reconstructed
    by finding a matching name or label.
    """
    validate_plan(p)
    if not isinstance(cid, str) or not ownership.HEX64.fullmatch(cid):
        raise ValueError("CONTAINER_FULL_ID")
    if engine != p["engine"] or not isinstance(obj, dict) or obj.get("Id") != cid:
        raise ValueError("CONTAINER_ID_ENGINE_DRIFT")
    cfg, host, state = (obj.get(k) for k in ("Config", "HostConfig", "State"))
    if not all(isinstance(v, dict) for v in (cfg, host, state)):
        raise ValueError("INSPECT_SCHEMA")
    if (obj.get("Name") != "/" + name(p) or obj.get("Image") != p["image_id"]
            or cfg.get("Image") != IMAGE or cfg.get("Labels") is None
            or not isinstance(cfg["Labels"], dict)
            or any(cfg["Labels"].get(k) != v for k, v in labels(p).items())
            or cfg.get("User") != str(p["uid"]) + ":" + str(p["gid"])
            or cfg.get("Entrypoint") != ["bash"]
            or cfg.get("Cmd") != command(p)):
        raise ValueError("CONTAINER_CONFIG_DRIFT")
    env = cfg.get("Env")
    if not isinstance(env, list) or any(not isinstance(v, str) or "=" not in v for v in env):
        raise ValueError("CONTAINER_ENV")
    for k, v in ENV.items():
        if [x for x in env if x.startswith(k + "=")] != [k + "=" + v]:
            raise ValueError("CONTAINER_ENV_DRIFT")
    if (host.get("NetworkMode") != "none" or host.get("ReadonlyRootfs") is not True
            or host.get("Privileged") is not False or host.get("AutoRemove") is not False
            or host.get("Tmpfs") != {"/tmp": ""} or host.get("CapAdd")
            or host.get("Devices") or host.get("DeviceRequests")
            or host.get("PidMode") not in ("", "private")
            or host.get("IpcMode") not in ("", "private")
            or host.get("RestartPolicy", {}).get("Name") not in ("", "no")):
        raise ValueError("CONTAINER_HOST_DRIFT")
    mounts = obj.get("Mounts")
    if not isinstance(mounts, list) or len(mounts) != (3 if "barrier" in p else 2):
        raise ValueError("CONTAINER_MOUNTS")
    actual = {}
    for m in mounts:
        if (not isinstance(m, dict) or m.get("Type") != "bind"
                or m.get("Destination") in actual or type(m.get("RW")) is not bool):
            raise ValueError("CONTAINER_MOUNTS")
        actual[m["Destination"]] = (m.get("Source"), m["RW"])
    expected = {"/diag": (p["diag"], False), "/out": (p["output"], True)}
    if "barrier" in p: expected["/barrier"] = (p["barrier"], False)
    if actual != expected:
        raise ValueError("CONTAINER_MOUNT_DRIFT")
    status, running = state.get("Status"), state.get("Running")
    if status not in ("created", "running", "exited") or type(running) is not bool or running != (status == "running"):
        raise ValueError("CONTAINER_STATE")
    if any(state.get(k) is not False for k in ("Paused", "Restarting", "Dead")):
        raise ValueError("CONTAINER_STATE_UNCERTAIN")
    return {"plan": dict(p), "container_id": cid, "status": status}


def checked_receipt(created, current):
    if (not isinstance(created, dict) or not isinstance(current, dict)
            or set(created) != {"plan", "container_id", "status"} or set(current) != set(created)
            or created["status"] != "created" or current["status"] not in ("created", "running", "exited")
            or created["plan"] != current["plan"] or created["container_id"] != current["container_id"]
            or not isinstance(created["container_id"], str) or not ownership.HEX64.fullmatch(created["container_id"])):
        raise ValueError("CONTAINER_RECEIPT_DRIFT")
    validate_plan(created["plan"])
    return created["container_id"]


def lifecycle_argv(created, current, action):
    """Return exact-ID command only; NOT permission or a dispatch mechanism.

    Caller needs independent quiescence/seal before cleanup, and exclusive
    stage claim before start. No force removal or generic label selection.
    """
    cid = checked_receipt(created, current)
    if action == "start" and current["status"] == "created":
        return [*ownership.DOCKER, "container", "start", "--attach", cid]
    if action == "start-detached" and current["status"] == "created":
        return [*ownership.DOCKER, "container", "start", cid]
    if action == "stop" and current["status"] == "running":
        return [*ownership.DOCKER, "container", "stop", "--time", "10", cid]
    if action == "remove" and current["status"] in ("created", "exited"):
        return [*ownership.DOCKER, "container", "rm", cid]
    raise ValueError("CONTAINER_ACTION_STATE")
