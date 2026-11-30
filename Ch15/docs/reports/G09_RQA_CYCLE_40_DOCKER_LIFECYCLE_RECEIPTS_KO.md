# G09 RQA Cycle 40 — exact-ID Docker 영속 lifecycle receipt

## 판정
RQA_DOCKER_LIFECYCLE_NATIVE_AND_HOSTED_FIXTURE_PASS. Ubuntu/Windows native 5/5, 실제 hosted Linux Docker 2개 생성/실행/정상 종료/삭제 및 residual zero PASS. Production collector, 독립 restore coordinator와 아직 연결되지 않았으므로 RQA-06/07, Owner WSL2/독립 lab, QG07~10, F06/F01은 HOLD. main 병합 금지. 실제 사용자의 PC에 변경 없음.

## 변경 및 학습
Cycle35의 full-ID metadata contract만으로는 Docker create 응답 유실, Windows worker loss, 외부 daemon 변경, start 후 재시작, 종료/삭제 증거 누락을 구분할 수 없다. 새 remote_qa_container_receipts.py는 Cycle39 host durable stage chain과 연결한다.
- docker stage command SHA가 request/source PIN/620s/baseline full-ID census/두 role의 정확한 daemon-image-mount-uid-gid plan을 포함한 canonical spec hash와 일치해야 한다. 실제 guest consume receipt 이후에만 container lifecycle claim 가능.
- exclusive create claim -> exact create stdout full ID 및 fresh inspect/census receipt -> 두 container 모두 created 확인 -> exclusive start claim -> fresh started witness -> exact StartedAt/FinishedAt/ExitCode -> exclusive remove claim -> fresh census removed receipt. 이후 두 exit0와 baseline 전체 census 복귀를 확인한다.
- 이름·공통 label만으로 ownership을 복구하지 않는다. 누락된 create/start 응답은 다음 dispatch 차단; 미확정 remove는 residual proof 불가. 다른 daemon, ID, path, 새 stopped container, 기존 ID 삭제, changed approved spec, nonzero exit, restart timestamp drift, duplicate marker 거부.
- 실제 hosted fixture는 runner의 bash 및 shared libraries로 작은 로컬 이미지 import, python3/ROS setup은 exit0 stub. 이미지 pull/실제 ROS 계산/620s clock collection은 수행하지 않는다. 실제 Docker 두 컨테이너의 정상 exit0과 exact full-ID remove, residual zero를 증명한다. fixture finally는 생성한 ID만 정리하며 production cleanup authority를 의미하지 않는다.
- 실제 coordinator는 fresh local transport 증거와 ACL/immutable source 확인, 승인 provenance, 독립 watchdog lease, abnormal cleanup/disarm, evidence storage를 결합해야 한다. host.finish_stage와 collector 전체 gate의 lifecycle 완료 강제 연결도 후속 구현 대상이다.

## CI 증거
- 구현 59ccb7a78d4f7d91e4b98b3e44c12d6fdffa41cb; start/finish identity 078c85a36728a8ba783de20b26e470415182b876.
- tests 09268a5e14da07c6f6059857e0d769360a776fb7; CI cc417dcde5471cfad9416b4362c4b5549f4ab8d8, Runner 46330195951 Linux/Windows PASS.
- actual fixture inputs d16630c1884c116719200c0705724f72053136d2, Runner 46330253154 Linux/Windows PASS.
- 최종 기능 PIN 32fe18dae9c94c67e037e1f9f24b0f1a5060480a, Runner 46330291351 Ubuntu job 141558297799 / Windows job 141558297497 PASS. Linux 원본 로그 RQA_ACTUAL_DOCKER_RECEIPT_CHAIN_PASS containers=2 actual_exit0=true residual_zero=true ros=false owner=false. Native tests 5/5 및 기존 hosted metadata/guest gate 회귀 PASS.
- Book 46330291293 PASS. Installer 46330291310 Linux PASS, Windows 후속 확인. Cycle39 Installer 46329805835 Linux/Windows PASS.
- Artifact 15337288662 host-profile 1308 bytes, API digest sha256:bd255736bd270d20f7f29505a5e22b8bdaffc26bdc51f818e159af04f6643666. raw ZIP 독립 검증 미수행. 실제 Owner evidence 아님.

## 정확한 재개 지점
Cycle41: production immutable fixed launcher/request-owned collector. 새 버전 pinned source manifest와 root-owned 실행 경로, fixed stage argv/환경/normal WSL user postflight, 실제 command hash 검증, 620s idle/load cross-layer collector의 exact-ID durable lifecycle 연결 및 실패시 독립 stop/restore boundary를 구현한다. 이전 성공 PIN과 read-only Broker 정책은 보존한다. 기존 자동화의 다음 실행 09:43 KST 이전 최신 CI/보고서 기록을 완료하여 중복 쓰기를 피한다. 실제 WSL2 service 변경 전 fresh private baseline/workload census/independent recovery/approval binding은 여전히 필수. 기존 실환경 acceptance HOLD 및 main merge 금지.