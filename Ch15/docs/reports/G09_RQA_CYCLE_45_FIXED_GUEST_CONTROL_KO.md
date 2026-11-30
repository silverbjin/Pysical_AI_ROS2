# G09 RQA Cycle 45 — fixed local guest controller

## 판정
RQA_FIXED_GUEST_CONTROL_NATIVE_PASS. Ubuntu/Windows native regression and actual hosted Linux systemd controller fixture PASS. WSL production CLI/install and Owner environment NOT_RUN. RQA-06/07, QG07~10, F06/F01, isolated lab and main merge remain HOLD.

## 구현 및 검증
remote_qa_guest_control.py binds fixed root local operations anchor/prepare/start/birth/release/consumed/terminal to protected source manifest and exact request/stage/command hash. Request retained slice anchor uses exact unit, boot instance, root-only exclusive records. Launch claim is fsynced before fixed systemd-run; successful launch receipt required before birth/release. Consume and terminal validate the complete immutable guest gate chain; actual natural exit0 and empty retained slice observed independently. Duplicate launch or missing launch completion blocks further dispatch, not retried. Idle/docker still blocked until request-owned collector integration. No arbitrary argv/remote Broker operation; trusted host bootstrap must independently verify code before invocation.
Hosted actual tests use temporary root-owned state and real systemd transient unit; substitute benign fixture worker for WSL-only transaction command, with no clock or service mutation. Actual success and uncertain launch failure (injected transport error) verified. Production host authorization/ACL, independent recovery, immutable install, real WSL transport and collector not yet implemented/verified.

## Evidence
- controller edd2bebf91c8bdc49518ad55e6fbe59fdd18d121, manifest inclusion 2992a84cd6bbe037369a2a74667c2610b4b924a4, actual fixture a80fceb8270e54d3764d246228f04a5af5dd9b49.
- 기능 PIN 7a87b296a2bcfd59e8e7b0b858015c67bd56f3c0. Runner 46332328944 Ubuntu job141564752942 PASS, Windows job141564753227 PASS.
- Actual Linux RQA_ACTUAL_FIXED_GUEST_CONTROL_PASS anchor=true claim_first=true consume=true terminal=true owner=false; RQA_FIXED_GUEST_CONTROL_UNCERTAIN_LAUNCH_PASS retry=false release=false owner=false. CI merge source manifest SHA256 fa5da93c50425557bd23a6f31070580902138849c067a71ea6f419cac70e8ce5, not deployed production source manifest.
- Artifact15338980159 Windows host-profile 1306 bytes API digest sha256:1727e2e44e1f81f12d1b34a2d18d0fdb4a1451fe8f19cbb771ff3d0a65eba30c; raw ZIP independently unverified. Cycle44 Installer46332056762 both PASS; Cycle45 Installer46332328931 Linux PASS, Windows follow-up required.
- Next Cycle46 fixed Windows host-to-Guest controller transport and durable orchestration; immutable installation manifest, request-owned 620s collectors, independent recovery production task, actual WSL/isolated lab gates remain. No user PC changes or main merge. Existing authorization and read-only Broker policy preserved.
