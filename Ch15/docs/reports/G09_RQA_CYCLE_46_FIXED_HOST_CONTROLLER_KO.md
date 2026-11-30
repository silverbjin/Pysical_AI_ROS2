# G09 RQA Cycle 46 — fixed Windows-to-Guest stage orchestration

## 판정
RQA_FIXED_HOST_CONTROLLER_NATIVE_AND_HOSTED_FIXTURE_PASS. Native Linux/Windows 4/4 and actual hosted Linux systemd integration PASS. WSL transport itself is represented by the fixture; actual owner mutation, installer deployment, full collection and independent recovery remain HOLD. No main merge.

## 구현
- remote_qa_fixed_controller.py: normalized drive-local System32/wsl.exe, exact Ubuntu-24.04 root argv, fixed isolated Python control path and operation-specific argument schema. No shell, remote arbitrary command or Broker entrypoint. Canonical JSON strict parsing; duplicate keys rejected.
- Host validates execution approval, previous stage chain, exact fixed command hash, current anchor and external independent guard before each dispatch. Exclusive host control claim before each one-use anchor/prepare/start/birth/release operation; matching receipt stored afterward. Host release-claim precedes guest release. Lost response blocks replay and downstream stage, no automatic mutating retry.
- Guest progress is read-only and distinguishes WAIT_CONSUME, exact RUNNING and natural EXITED. Terminal race is resolved only by re-observing the exact terminal invocation. Host uses one bounded monotonic stage deadline, bounded per-call timeout, rejects consume regression, validates exact terminal witness and persists stage completion. Final remains blocked by missing idle/docker completion.
- Actual hosted test drives host orchestration through real systemd guest controller and benign fixture worker, including actual consume, exit0, retained group empty. WSL argv transport/guard/source installation are fixture seams, not actual Windows WSL proof. Native fixtures test apply, restart receipt, verify, postflight, failure injection, lost release response, wrong terminal, guard, invalid argv and noncanonical JSON.
- Existing readiness baseline currently resides on Windows private path; new native root guest state requires an immutable protected bootstrap and exact backup/evidence transfer + restore adapter migration. Do not dispatch real transaction until these and independent watchdog/worker job, fresh approval/census and request-owned collectors are integrated. Current external guard is a trusted local interface, not production proof.

## 증거
- progress b20a8be52b4476f2ea1eac4a45ab66203327cb9c; orchestrator d3ca42684e1c6db2d5eb2ca3484ef71111c2b24a; progress race cc62dc1b9892baa8eee243e2d803918589a17575; normalized path 6c57c3616b8bc6a29e5385e63373f53afd10806a.
- Native tests cec05b432ba314b0127d9056b7a0629d848ace1c; CI b5b27994035e1199a610a6113e94c7aec4ff378d Run46333170944 Linux/Windows PASS.
- Actual fixture a885770cdeed6a34eaa1fc85a33f312b9c9a07a7; canonical fixture path correction; final functional PIN 5597bc07b6ac2692b4b1f7bb197ff210030b7809. Run46333254641 Ubuntu141567683869 / Windows141567683498 PASS. Actual log RQA_ACTUAL_HOST_CONTROLLER_CHAIN_PASS actual_systemd=true durable_claim=true wsl_transport=fixture owner=false. Windows scheduled recovery fixture RQA_TASK_BOUNDARY_PASS owner_mutation=false.
- Book46333254610 PASS, Installer46333254643 Linux PASS/Windows follow-up. Cycle45 Installer46332328931 both PASS.
- Artifact15339355395 Windows host-profile only 1305 bytes, API SHA256 b7ae36a36426ceea95216ce6a0b87b3b23dee2659b2762e54f90fdd9ac55e85d. Raw ZIP independent verification not performed.
- Next Cycle47: request-owned phase collector, Windows QPC/UTC companion, fixed exact-ID Docker start/anchor collection, native root source/backup migration and recovery. Retain earlier pins and no agent privilege expansion; real QG07~10/F06/F01/isolated lab/Owner L3 still unpassed.
