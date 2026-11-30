# G09 RQA Cycle 39 — 영속 Host 실행 승인 및 Guest stage gate 결합

## 판정
RQA_HOST_GUEST_STAGE_CHAIN_NATIVE_PASS. Linux/Windows Native host receipt tests 7/7, actual hosted Linux systemd host/guest chain PASS. RQA-06 production integration HOLD; actual WSL owner/independent lab, RQA-07, QG07~10, F06/F01 미완료. 사용자 시스템 변경 없음, main merge 금지.

## 문제 및 개선
Cycle38의 root-only guest gate는 boot-local /run state로만 동작하였다. Windows worker loss 또는 guest restart 시 호스트 영속 저널이 정확한 release claim을 보존하지 않으면 미완료 stage를 재실행할 위험이 있었다. 새 remote_qa_host_stage_gate.py는 기존 journal/qualification PIN을 보존하고 별도 execution approval을 도입한다.
- 기존 READY/APPROVAL exact schema + 새 production source PIN, workload receipt hash, readiness/legacy approval hash, 최초 guest instance 및 각 fixed stage command SHA256을 bind. worker/watchdog receipt 일치 후 exclusive approval 기록을 fsync하고 APPROVAL_CONSUMED 전이.
- MUTATION_POSSIBLE에서만 단계 진입, restore/worker-result marker 존재 시 dispatch seal. apply -> exact Ubuntu-24.04 terminate -> verify -> postflight -> idle -> docker -> final 순서.
- guest arm/birth/host durable release-claim/guest release/consume/done을 exclusive 기록. 다음 단계 직전에 이전 전체 chain을 다시 검증하며 단순 done marker를 신뢰하지 않는다.
- 실제 stage 완료는 exit0, exact consume hash, 동일 retained cgroup empty 및 evidence hash 필요. restart는 exact target과 이전 apply evidence, 변경된 guest instance를 별도로 기록. guest monotonic TTL은 Windows에서 비교하지 않고 guest gate가 검증한다.
- native 별도 process가 release claim 뒤 os._exit(17)해도 duplicate release 및 다음 stage가 거부됨. 실제 hosted Linux fixture의 systemd MainPID는 host durable claim 저장 전 부수효과 없음, 실제 guest consume 후 natural exit0 및 cgroup empty가 검증됨.
- 이 모듈은 실제 stage 명령을 실행하거나 사용자 승인 provenance/ACL/watchdog 생존을 입증하지 않는다. production coordinator가 이를 별도로 구현해야 한다. Fixture의 apply 이름은 파일 쓰기 시험이며 실제 systemd-timesyncd 변경은 아니다.

## 증거
- 초기 모듈 c063829c3edd9d5f8511830e42bdd636ad5cb7db, command/instance binding de01a84a1f4b113e97b3cb987a8ea2592054f50e
- tests c976764fbf58caab230d4a39aa34f6072e68d20c, CI 38064b57fa02b486c35b11014fb1e4a20aed9023 Runner 46329664614 Linux/Windows PASS.
- prior-chain validation 59365c985919b1c412f681971ff01b9eae1ae894, tamper regression 04e1ef0fc2f773151821d97449eee75a7afdc87a Runner 46329718287 Linux/Windows PASS.
- native crash test bec6dd38c3ec305e49f50430ea74151330b9b2d0 Runner 46329751965 Linux/Windows PASS.
- 기능 PIN e86e2c18ebabff2707e933f2444b802de0412f35, Runner 46329805837 Ubuntu job 141556764877 / Windows job 141556765195 PASS, 실제 Linux 로그 RQA_ACTUAL_HOST_GUEST_CHAIN_PASS durable_claim_first=true actual_exit0=true guest_empty=true owner=false. Windows independent recovery fixture RQA_TASK_BOUNDARY_PASS owner_mutation=false. Book 46329805836 PASS; Installer 46329805835 후속 확인.
- Artifact 15337292059 host-profile only 1301 bytes, API digest sha256:e2c284be072885aba56de08680104b831a4e2f146b4a70e38a69ea37d4499214. raw ZIP 독립 hash 미수행; 실제 Owner evidence 아님.

## 다음 실행
Cycle40 exact-ID container durable lifecycle receipt: create-before-start claim, daemon/image/mount/role identity, independently validated full ID, crash uncertainty, exact cleanup and residual census. Production collector/immutable launcher, fresh workload receipt, independent Windows recovery task, 실제 owner/isolated lab 검수로 이어간다. 기존 collector PIN 및 읽기 전용 Broker/agent 정책 유지. 다음 자동 재개 시 latest remote HEAD 및 CI부터 확인하여 동시 작업을 피한다.