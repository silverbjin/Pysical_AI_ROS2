"""Production candidate Docker load spec. Pure binding, no dispatch.

The existing V1 lifecycle fixture spec is not a production launch authority.
V2 binds the immutable manifest, pinned image, local daemon and exact native
request paths to the SAME digest used by the host and Guest stage gates.
"""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat

import remote_qa_container_contract as contract
import remote_qa_guest_ownership as ownership

SCOPE="RQA_OWNED_DOCKER_STAGE_V2"
SPEC_FILE="load-spec.json"
INSTALL=PurePosixPath("/opt/ch15-rqa")
STATE=PurePosixPath("/var/lib/ch15-rqa/requests")


def canonical(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)+"\n").encode("ascii")


def sha(raw):return hashlib.sha256(raw).hexdigest()


def identity(pin,manifest_sha,rid,uid,gid):
    if (not isinstance(pin,str) or not re.fullmatch(r"[0-9a-f]{40}",pin)
            or not isinstance(manifest_sha,str) or not ownership.HEX64.fullmatch(manifest_sha)):
        raise ValueError("LOAD_SOURCE_IDENTITY")
    ownership.request_id(rid)
    if any(type(v) is not int or not 1<=v<=2147483647 for v in (uid,gid)):
        raise ValueError("LOAD_USER_IDENTITY")


def build(pin,manifest_sha,rid,uid,gid,baseline,image_id):
    identity(pin,manifest_sha,rid,uid,gid)
    if not ownership.docker_residual_free(baseline,baseline) or baseline["request_id"]!=rid:
        raise ValueError("LOAD_BASELINE")
    root=INSTALL/pin
    req=STATE/rid
    plans={role:contract.plan(rid,role,baseline["engine"],image_id,str(root/"python"),
                            str(req/"docker"/role),uid,gid,barrier=str(req/"load-barrier")) for role in contract.ROLES}
    return {"scope":SCOPE,"request_id":rid,"source_pin":pin,"manifest_sha256":manifest_sha,
            "duration_s":620,"image_ref":contract.IMAGE,"baseline":baseline,
            "uid":uid,"gid":gid,"plans":plans}


def validate(spec):
    keys={"scope","request_id","source_pin","manifest_sha256","duration_s","image_ref",
          "baseline","uid","gid","plans"}
    if (not isinstance(spec,dict) or set(spec)!=keys or spec["scope"]!=SCOPE
            or type(spec["duration_s"]) is not int or spec["duration_s"]!=620
            or spec["image_ref"]!=contract.IMAGE or not isinstance(spec["plans"],dict)
            or set(spec["plans"])!=set(contract.ROLES)):
        raise ValueError("LOAD_SPEC_SCHEMA")
    expected=build(spec["source_pin"],spec["manifest_sha256"],spec["request_id"],
                   spec["uid"],spec["gid"],spec["baseline"],spec["plans"]["plain"]["image_id"])
    if canonical(spec)!=canonical(expected):
        raise ValueError("LOAD_SPEC_DRIFT")
    return spec


def spec_hash(spec):
    return sha(canonical(validate(spec)))


def bind(spec,pin,manifest_sha,rid,uid,gid):
    validate(spec)
    if (spec["source_pin"],spec["manifest_sha256"],spec["request_id"],spec["uid"],spec["gid"])!=(pin,manifest_sha,rid,uid,gid):
        raise ValueError("LOAD_LAUNCH_SPEC_BINDING")
    return spec


def read_protected(pin,manifest_sha,rid,uid,gid):
    """Guest root-only exact file; never accept caller-provided paths/JSON.

    The protected bootstrap must install this canonical spec and bind its
    digest to the independent host execution approval before any stage.
    """
    import remote_qa_guest_launch as launch
    identity(pin,manifest_sha,rid,uid,gid)
    guest=launch.protected_dir(launch.STATE/rid/"guest")
    p=guest/SPEC_FILE
    launch.native_root_device(guest);launch.native_root_device(p)
    if stat.S_IMODE(guest.stat().st_mode)!=0o700 or stat.S_IMODE(p.lstat().st_mode)!=0o600:
        raise ValueError("LOAD_SPEC_PERMISSIONS")
    raw=launch.protected_bytes(p,65536)
    obj=json.loads(raw.decode("ascii"),object_pairs_hook=launch.unique_pairs)
    if raw!=canonical(obj):raise ValueError("LOAD_SPEC_CANONICAL")
    return bind(obj,pin,manifest_sha,rid,uid,gid)
