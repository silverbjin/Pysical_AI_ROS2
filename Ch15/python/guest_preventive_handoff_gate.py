"""Fail-closed pre-release handoff gate. Native Linux/Windows fixtures are not WSL2."""
import argparse,json,pathlib,re,sys
GATES=tuple("QG%02d"%i for i in range(1,11))
NONPASS={"FAIL","HOLD","NOT_RUN","BLOCKED"}
HEX40=re.compile(r"[0-9a-f]{40}\Z")
HEX64=re.compile(r"[0-9a-f]{64}\Z")
def require(ok,message):
    if not ok:raise ValueError(message)
def evaluate(r):
    require(r.get("schema")=="ch15.guest-preventive-handoff.v1","SCHEMA")
    require(HEX40.fullmatch(r.get("candidate_pin","")) and HEX64.fullmatch(r.get("candidate_sha256","")),"PIN")
    require(set(r.get("gates",{}))==set(GATES),"GATE_SET")
    for name,x in r["gates"].items():
        require(x.get("status") in NONPASS|{"PASS"} and isinstance(x.get("evidence"),str) and x["evidence"].strip(),"GATE_EVIDENCE:"+name)
    blocked=[n for n in GATES if r["gates"][n]["status"]!="PASS"]
    # A lab-only proof must match the immutable candidate; not a fixture or a
    # boot-capability probe. Source gate removal itself also requires QA.
    lab=r.get("lab_receipt")
    if lab:
        lab_ok=(lab.get("scope")=="ACTUAL_ISOLATED_WSL2_FULL_E2E"
                and lab.get("actual_wsl2") is True
                and lab.get("candidate_pin")==r["candidate_pin"]
                and lab.get("candidate_sha256")==r["candidate_sha256"]
                and bool(HEX64.fullmatch(lab.get("archive_sha256","")))
                and lab.get("windows_build")=="19045"
                and lab.get("locale")=="ko-KR"
                and lab.get("powershell_version")=="7.7.0"
                and lab.get("wsl_version")=="3.0.1.0"
                and lab.get("kernel")=="6.18.40.1-microsoft-standard-WSL2"
                and lab.get("preflight_plumbing")=="PASS"
                and lab.get("guest_stability_candidate") is True
                and lab.get("idle_coverage_s",0)>=600
                and lab.get("load_coverage_s",0)>=600
                and lab.get("step_count")==0
                and lab.get("full_gate_pass") is True
                and lab.get("service_restore")=="VERIFIED"
                and lab.get("manifest_verified") is True
                and lab.get("non_target_settings_preserved") is True)
    else:lab_ok=False
    if not lab_ok:
        blocked=sorted(set(blocked)|{"QG07","QG08"})
    if r.get("release_entrypoint_verified") is not True:
        blocked=sorted(set(blocked)|{"QG10"})
    return {"decision":"HANDOFF_HOLD" if blocked else "HANDOFF_READY",
            "blocked":blocked,"candidate_pin":r["candidate_pin"],
            "candidate_sha256":r["candidate_sha256"],"actual_lab_verified":lab_ok,
            "owner_environment_acceptance":False,"main_merge_authorized":False}
def main():
    p=argparse.ArgumentParser();p.add_argument("--receipt",type=pathlib.Path,required=True);p.add_argument("--output",type=pathlib.Path,required=True);p.add_argument("--require-handoff",action="store_true");a=p.parse_args()
    out=evaluate(json.loads(a.receipt.read_text()));a.output.write_text(json.dumps(out,indent=2)+"\n");print(json.dumps(out))
    return 1 if a.require_handoff and out["decision"]!="HANDOFF_READY" else 0
if __name__=="__main__":sys.exit(main())
