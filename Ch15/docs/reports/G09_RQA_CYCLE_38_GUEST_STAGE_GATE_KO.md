# G09 RQA Cycle 38 — root-only guest stage release / consume

## 판정
RQA_GUEST_STAGE_GATE_BOUNDARY_PASS. Hosted Linux의 실제 systemd MainPID 일회 실행 허가 검증 및 Windows Native 회귀 PASS. 실환경 RQA-06/07, QG07~10, F06/F01, 독립 lab 및 Owner L3 미완료. main 병합 금지.

## 구현 및 검증
- remote_qa_guest_gate.py: 고정 /run/ch15-rqa root-only 0700 디렉터리, 0600 canonical JSON, symlink 거부, fsync 및 exclusive atomic marker. request/stage/source PIN/baseline SHA/approval SHA/command SHA/boot instance/retained slice를 묶고 monotonic TTL 최대 120s.
- 독립 observer가 실제 unit invocation, MainPID/start ticks 및 동일 cgroup identity를 확인해야 birth 기록 가능. 동일 witness 확인 후에만 release 발행. 실제 MainPID만 정확한 command hash의 release를 한 번 consume 가능. 기존 marker 교체/재시도 금지.
- 실제 hosted Ubuntu fixture에서 gate 이전 부수효과 없음, wrong birth hash 거부, 외부 root 프로세스의 consume 거부, duplicate release/consume 거부, 실제 service 종료 후 동일 slice populated=0 확인.
- /run은 boot-local이며 Windows host durable journal을 대체하지 않는다. 이 모듈은 command를 실행하지 않으며 trusted host가 journal claim을 보존하고 release를 전송하는 coordinator, immutable launcher, request-owned collector 및 recovery task는 미연결.

## 증거
- 모듈 89dfd2f251e947e0e0688546860c53c7d5b26e28
- actual test 9e8dd98f0e43822a9a786f7605f934799df1a722
- 기능 PIN e169ec7b2510dbd5e0daf308eeac5ee5d9158dc0
- Runner 46328291146: Ubuntu job 141552025752, Windows job 141552026077 PASS. 실제 로그 RQA_ACTUAL_GUEST_STAGE_GATE_PASS no_pre_release_effect=true mainpid_only=true replay_denied=true owner=false. Docker metadata, systemd containment 및 stage witness 실제 회귀 PASS.
- Book 46328290979 document-preflight PASS, unrelated jobs skipped. Installer 46328290985 Linux PASS, Windows 후속 확인.
- Artifact 15337270580, host-profile 1306 bytes, API digest sha256:96e8417de735061f01c75611520919a7c03da41bac7a2760d86921bffcb4b53e. raw ZIP 독립 hash 미수행; owner evidence 아님.

## 다음 실행
Cycle39: durable host journal의 execution-approval 및 stage command hash, guest arm/birth와 release-claim/consume/quiescence binding. 새 production collector source/installer PIN은 기존 성공 bundle과 분리하고 version migration을 명시. 이후 exact-ID container durable receipt 및 request-owned collector, Windows independent recovery task, 실제 Owner 검수 및 독립 lab. SentinelX 연결 상태와 별개로 사용자 승인된 안전 범위 유지. 실제 적용 전 fresh census와 backup, task 복구 독립성 검증 필요. 자동 재개 작업 활성 상태 유지.