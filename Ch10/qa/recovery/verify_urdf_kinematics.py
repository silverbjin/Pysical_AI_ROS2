#!/usr/bin/env python3
"""Independent URDF chain audit. Baseline defect reproduction is not a gait PASS."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import numpy as np

LEGS = ("fl", "fr", "rl", "rr")
KINDS = ("hip", "thigh", "calf")
ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "ros2_ws/src/my_quadruped_bot"
CONTRACT = ROOT / "docs/recovery/CH10_GEOMETRY_CONTRACT.json"

def vec(value):
    a = np.array([float(v) for v in value.split()], dtype=float)
    if a.shape != (3,) or not np.all(np.isfinite(a)):
        raise ValueError(f"invalid vector: {value}")
    return a

def rot(axis, theta):
    a = np.asarray(axis, dtype=float)
    a = a / np.linalg.norm(a)
    x, y, z = a
    skew = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(theta)*skew + (1-np.cos(theta))*(skew@skew)

def transform(rotation, xyz):
    t = np.eye(4)
    t[:3,:3] = rotation
    t[:3,3] = xyz
    return t

def read_model(path):
    root = ET.parse(path).getroot()
    by_child = {}
    for j in root.findall("joint"):
        origin = j.find("origin")
        xyz = vec(origin.get("xyz", "0 0 0")) if origin is not None else np.zeros(3)
        rpy = vec(origin.get("rpy", "0 0 0")) if origin is not None else np.zeros(3)
        axis = j.find("axis")
        limit = j.find("limit")
        item = dict(name=j.get("name"), kind=j.get("type"),
                    parent=j.find("parent").get("link"), child=j.find("child").get("link"),
                    xyz=xyz.tolist(), rpy=rpy.tolist(),
                    axis=vec(axis.get("xyz")).tolist() if axis is not None else None,
                    limit=[float(limit.get("lower")),float(limit.get("upper"))] if limit is not None else None)
        if item["child"] in by_child:
            raise ValueError("duplicate child link")
        by_child[item["child"]] = item
    chains = {}
    for leg in LEGS:
        child = leg+"_foot"
        chain = []
        while child != "base_link":
            if len(chain) >= 4 or child not in by_child:
                raise ValueError(f"unexpected chain: {leg}, {child}")
            j = by_child[child]
            chain.insert(0,j)
            child = j["parent"]
        expected = [leg+"_"+k+"_joint" for k in KINDS]+[leg+"_foot_fixed"]
        if [j["name"] for j in chain] != expected or [j["kind"] for j in chain] != ["revolute"]*3+["fixed"]:
            raise ValueError(f"unexpected joint chain {leg}")
        chains[leg] = chain
    return chains

def fk(chain, q, body=False):
    """General URDF origin Rz Ry Rx followed by rotation about joint-local axis."""
    t = np.eye(4)
    for i, j in enumerate(chain):
        r, p, y = j["rpy"]
        R = rot([0,0,1],y) @ rot([0,1,0],p) @ rot([1,0,0],r)
        xyz = j["xyz"] if i or body else [0,0,0]
        t = t @ transform(R, xyz)
        if j["kind"] == "revolute":
            t = t @ transform(rot(j["axis"], q[i]), [0,0,0])
    return t[:3,3]

def within_limits(chain,q):
    return q is not None and np.shape(q)==(3,) and np.all(np.isfinite(q)) and all(
        j["limit"][0]-1e-10 <= v <= j["limit"][1]+1e-10 for j,v in zip(chain[:3],q))

def load_solver(path):
    spec = importlib.util.spec_from_file_location("my_quadruped_bot.inverse_kinematics",path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0,str(PKG))
    spec.loader.exec_module(mod)
    return mod.InverseKinematics()

def geometry_errors(chains, contract):
    errors = []
    def eq(label,a,b):
        if not np.allclose(a,b,atol=1e-12,rtol=0):
            errors.append(label)
    for leg, chain in chains.items():
        expected=contract["legs"][leg.upper()]
        eq(leg+" hip origin",chain[0]["xyz"],expected["hip_origin"])
        for j,e in zip(chain[:3],expected["joints"]):
            if j["name"]!=e["name"]: errors.append(j["name"])
            eq(j["name"]+" rpy",j["rpy"],e["origin_rpy"])
            eq(j["name"]+" axis",j["axis"],e["axis"])
            eq(j["name"]+" limit",j["limit"],e["limit"])
            if "origin_xyz" in e: eq(j["name"]+" xyz",j["xyz"],e["origin_xyz"])
        eq(leg+" foot offset",chain[3]["xyz"],expected["foot_fixed_xyz"])
        eq(leg+" foot rpy",chain[3]["rpy"],[0,0,0])
        eq(leg+" zero foot",fk(chain,[0,0,0]),expected["zero_foot_hip"])
        eq(leg+" zero body",fk(chain,[0,0,0],body=True),expected["zero_foot_body"])
        eq(leg+" stand",fk(chain,[0,-.6,1.2]),expected["stand_foot_hip"])
    return errors

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--urdf",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--ik",type=Path,default=PKG/"my_quadruped_bot/inverse_kinematics.py")
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    receipt={"stage":"G00","source_sha":os.environ.get("RUN_SOURCE_SHA"),
             "urdf_sha256":hashlib.sha256(args.urdf.read_bytes()).hexdigest(),
             "ik_sha256":hashlib.sha256(args.ik.read_bytes()).hexdigest(),
             "chapter_accepted":False,"physical_runtime":"NOT_RUN","errors":[]}
    try:
        chains=read_model(args.urdf)
        contract=json.loads(CONTRACT.read_text())
        receipt["chains"]=chains
        receipt["errors"].extend(geometry_errors(chains,contract))
        solver=load_solver(args.ik)
        receipt["original_ik_lengths"]=[solver.l1,solver.l2,solver.l3]
        if not np.allclose(receipt["original_ik_lengths"],[.05,.20,.20],atol=1e-12,rtol=0):
            receipt["errors"].append("original IK lengths mismatch")
        receipt["samples"]=[]
        for leg,chain in chains.items():
            right=leg.endswith("r")
            target=np.array([0,-.05 if right else .05,-.45])
            old=solver.solve(*target,is_right_leg=right)
            witness=np.array(contract["issue_123"]["source_derived_witness_urdf_q"])
            old_pos=fk(chain,old)
            witness_pos=fk(chain,witness)
            old_err=float(np.linalg.norm(old_pos-target))
            witness_err=float(np.linalg.norm(witness_pos-target))
            receipt["samples"].append(dict(leg=leg,target=target.tolist(),old_q=old.tolist(),
                old_foot=old_pos.tolist(),old_error_m=old_err,witness_q=witness.tolist(),
                witness_foot=witness_pos.tolist(),witness_error_m=witness_err,
                witness_limits=within_limits(chain,witness)))
            if (not np.allclose(old,[0,0,0],atol=1e-6,rtol=0)
                or abs(old_err-contract["issue_123"]["old_model_error_m"])>1e-6
                or witness_err>0.001 or not within_limits(chain,witness)):
                receipt["errors"].append(leg+" expected defect/witness not reproduced")
        receipt["status"]="BASELINE_DEFECT_REPRODUCED" if not receipt["errors"] else "FAIL"
    except Exception as exc:
        receipt["status"]="FAIL"
        receipt["errors"].append(repr(exc))
    finally:
        (args.out/"g00_receipt.json").write_text(json.dumps(receipt,indent=2,allow_nan=False)+"\n")
    print(receipt["status"],receipt["errors"])
    return 0 if receipt["status"]=="BASELINE_DEFECT_REPRODUCED" else 1

if __name__=="__main__":
    raise SystemExit(main())
