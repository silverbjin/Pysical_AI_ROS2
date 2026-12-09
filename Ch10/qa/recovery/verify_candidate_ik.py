#!/usr/bin/env python3
"""G02: independent XML FK against actual candidate analytic IK."""
import argparse
import hashlib
import itertools
import json
import os
from pathlib import Path
import sys
import numpy as np
from verify_urdf_kinematics import read_model, fk, within_limits, geometry_errors, CONTRACT, PKG

sys.path.insert(0,str(PKG))
from my_quadruped_bot import inverse_kinematics as ik_module

SEED=20261209
MAX_ERROR=0.001
COUNT=1000

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--urdf",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    receipt={"stage":"G02","source_sha":os.environ.get("RUN_SOURCE_SHA"),
        "urdf_sha256":hashlib.sha256(args.urdf.read_bytes()).hexdigest(),
        "ik_sha256":hashlib.sha256(Path(ik_module.__file__).read_bytes()).hexdigest(),
        "seed":SEED,"random_samples_per_leg":COUNT,"max_allowed_error_m":MAX_ERROR,
        "chapter_accepted":False,"physical_runtime":"NOT_RUN","errors":[],"legs":{}}
    try:
        chains=read_model(args.urdf)
        receipt["errors"].extend(geometry_errors(chains,json.loads(CONTRACT.read_text())))
        rng=np.random.default_rng(SEED)
        solver=ik_module.InverseKinematics()
        def eq(label,a,b):
            if not np.allclose(a,b,atol=1e-12,rtol=0):
                receipt["errors"].append(label)
        for leg,chain in chains.items():
            right=leg.endswith("r")
            side=-1 if right else 1
            eq(leg+" runtime hip origin",ik_module.hip_origin(leg.upper()),chain[0]["xyz"])
            eq(leg+" runtime lengths and offset",[solver.l1,solver.l2,solver.l3],
               [abs(chain[1]["xyz"][1]),-chain[2]["xyz"][2],-chain[3]["xyz"][2]])
            eq(leg+" runtime offsets",[ik_module.THIGH_ORIGIN_PITCH,ik_module.CALF_ORIGIN_PITCH],
                [chain[1]["rpy"][1],chain[2]["rpy"][1]])
            limits=np.asarray([j["limit"] for j in chain[:3]])
            eq(leg+" runtime limits",ik_module.JOINT_LIMITS,limits)
            samples=list(rng.uniform(limits[:,0],limits[:,1],(COUNT,3)))
            samples+=list(itertools.product(*limits))
            samples += [(0,0,0),(0,-.6,1.2),(0,0,2.4),(0,0,2.4-np.pi)]
            # Includes genuine joint-limit boundary, full-extension and folded singularities.
            errors=[]
            failures=[]
            def check(label,target):
                q=solver.solve(*target,is_right_leg=right)
                if not within_limits(chain,q):
                    failures.append({"case":label,"target":target.tolist(),"reason":"NO_VALID_Q"})
                    return None
                err=float(np.linalg.norm(fk(chain,q)-target))
                if not np.isfinite(err) or err>MAX_ERROR:
                    failures.append({"case":label,"target":target.tolist(),"error_m":err})
                errors.append(err)
                return q
            for i,q in enumerate(samples):
                check(str(i),fk(chain,q))
            issue=np.array([0,side*.05,-.45])
            issue_q=check("issue123",issue)
            for i,q in enumerate([(0.2,-.7,1.3),(-.2,-.2,.4),(0.4,.1,-.8)]):
                check("target"+str(i),fk(chain,q))
            # Last case is radial/geometrically reachable without limits but hip rotation
            # must exceed +/-0.8: both planar-depth signs are checked by the solver.
            negative=[("hip_cylinder",(0,0,0)),("too_far",(1,0,-.2)),
                      ("vertical_reach",(0,side*.05,-.6)),
                      ("nonfinite_nan",(float("nan"),0,0)),
                      ("nonfinite_inf",(0,float("inf"),0)),
                      ("hip_limit",(0,-side*.3,0))]
            bad=[label for label,p in negative if solver.solve(*p,is_right_leg=right) is not None]
            if bad: failures.append({"false_success":bad})
            info={"fk_roundtrip_samples":len(samples),"additional_valid_targets":4,
                  "evaluated_success":len(errors),"max_error_m":max(errors) if errors else None,
                  "mean_error_m":float(np.mean(errors)) if errors else None,
                  "negative_cases":len(negative),"false_successes":bad,"failures":failures,
                  "issue_q":issue_q.tolist() if issue_q is not None else None}
            receipt["legs"][leg]=info
            if len(errors)!=len(samples)+4 or failures:
                receipt["errors"].append(leg+" invalid or incomplete sample set")
        # Independently check symmetry at mirrored hip-roll and same pitch commands.
        for left,right in (("fl","fr"),("rl","rr")):
            a=fk(chains[left],[.3,-.6,1.2])
            b=fk(chains[right],[-.3,-.6,1.2])
            eq(left+" mirror",a,b*np.array([1,-1,1]))
        eq("front/rear left",fk(chains["fl"],[.3,-.6,1.2]),fk(chains["rl"],[.3,-.6,1.2]))
        eq("front/rear right",fk(chains["fr"],[-.3,-.6,1.2]),fk(chains["rr"],[-.3,-.6,1.2]))
        receipt["status"]="G02_KINEMATICS_SCOPED_PASS" if not receipt["errors"] else "FAIL"
    except Exception as exc:
        receipt["status"]="FAIL"
        receipt["errors"].append(repr(exc))
    finally:
        (args.out/"g02_receipt.json").write_text(json.dumps(receipt,indent=2,allow_nan=False)+"\n")
    print(json.dumps(receipt,allow_nan=False))
    return 0 if receipt["status"]=="G02_KINEMATICS_SCOPED_PASS" else 1

if __name__=="__main__":
    raise SystemExit(main())
