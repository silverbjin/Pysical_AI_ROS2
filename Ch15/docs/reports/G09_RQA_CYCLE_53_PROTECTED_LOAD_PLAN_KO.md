# G09 RQA Cycle 53 — unified protected load spec and fixed Guest host sampler

## 판정
RQA_FIXED_LOAD_HOST_PLAN_NATIVE_PASS. Linux/Windows native and actual hosted Linux protected spec and short host/timex sampler PASS. Full concurrent production load dispatch remains explicitly blocked. Real 620s WSL load, actual ROS image, production source install/recovery, independent lab and Owner acceptance NOT_RUN. Main HOLD.

## 변경
- remote_qa_load_spec.py introduces V2 canonical spec binding request, exact source PIN and production manifest SHA, pinned ROS image ref/local image ID, same daemon baseline, fixed normal UID/GID, exact native protected source mount and separate role output paths, duration 620. V1 fixture spec preserved; V2 digest is shared by Host Docker durable receipt and Guest fixed plan.
- Root-only native guest/ load-spec.json (0600; protected directory 0700) read with exact schema, canonical bytes and identity. Guest launch plan deterministic, normal-user setpriv, fixed protected script, independent source verification; checks exact root-owned docker parent and three empty normal-user output directories. The launcher can construct a candidate load host plan but guest control main and Host run_stage cannot dispatch load before the complete concurrent path.
- New remote_qa_guest_load_host.py uses existing verified read-only host clock, timex modes0 and qualification service guard for fixed 620s, distinct docker-host evidence scope. Short internal test runs actual host clock/timex with fixture guard and explicitly cannot qualify. No Docker mutation from host sampler, no user PC changes.
- Existing idle path and previous fixture SHA/contract preserved. Actual pinned ROS image digest/local ID still needs read-only preflight in live daemon. Production immutable deployment and exact native root backup migration still required.

## 검증 증거
- V2 spec b445d584d0597769b3adbe0d62b6c7dc8b2e7143; host receipt integration ab9d67771f9de07c8a9c23b3131da08a8839681a; distinct sampler scope 9280a0aa42b954a3638aa5245464b7f490729089; fixed sampler 69c7a9556c4cf8d2fad214e7e28185b056cf0163; protected launcher 90bcb24d0da5a11ef22977d524a97f9bc24d6736; dispatch block f84414faa84e9b5541ded7741dfbf24dab88adb5; tests 0045114bf793fdb63f93a02f16512d51d552d695 and 02aebb660aa0305911aac1ba3bc3eac2a0f2b4d2.
- Final functional PIN 58935728819b4cd8ad9c8b0793636f252511e96d, Runner46337826547 Ubuntu141582149087 / Windows141582149221 PASS. Actual Linux log RQA_ACTUAL_PROTECTED_LOAD_SPEC_PASS root_spec=true exact_output_layout=true owner=false; RQA_ACTUAL_LOAD_HOST_SAMPLER_PASS actual_clock=true modes0=true guard=fixture short_not_qualified=true owner=false.
- Book46337826579 document-preflight PASS, unrelated pilots skipped. Cycle52 Installer46337361203 both PASS. Cycle53 Installer46337826541 Linux PASS / Windows follow-up.
- Artifact15340548216 Windows host-profile only 1306 bytes API sha256:5038cbed532d86175d2a894b2a5d0c5e609461fbe103431671833f3ab6c3ca36, raw ZIP independent hash not verified.

## 다음 재개
Cycle54: production-candidate fixed Guest control load-spec binding and exact Docker operation transport (no generic argv or broad cleanup), protected local pinned image/daemon preflight, simultaneous Host/Windows/containers 620s orchestration. Bind before/after anchor journal, raw evidence seal/independent analysis and lifecycle completion to final stage. Then immutable deployment/native baseline/restore adapter migration, independent recovery task and actual owner/isolated lab QG07~10, F06/F01. No actual mutation until approved independent guards. No main merge.
