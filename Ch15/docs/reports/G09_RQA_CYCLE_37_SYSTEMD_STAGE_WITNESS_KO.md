# G09 RQA Cycle 37 — 실제 service invocation/PID 출생 증거

## 판정
RQA_SYSTEMD_STAGE_BIRTH_BOUNDARY_PASS. Native Ubuntu 실제 systemd witness 및 Windows regression PASS. RQA-06 actual production integration, Owner/independent lab, F06/F01 미완료. main merge 금지.

## 변경
remote_qa_guest_service.py: request ID 및 고정 stage enum에 따른 정확한 unit/slice 이름. systemctl show의 Id, ControlGroup, ActiveState, SubState, MainPID, InvocationID, Type, KillMode, Delegate를 엄격히 검증한다. PID 번호만으로 소유권을 인정하지 않고 /proc/PID/stat의 start ticks와 실제 cgroup을 반복 조회, 독립 cgroup receipt 및 systemd property를 재조회하여 drift 시 HOLD. 이전 retained slice anchor와 live unit의 boot instance/device/inode 및 request ID 일치 확인. 외부 명령 실행, stop, clock write 없음.
실제 hosted Linux fixture는 기존 Cycle36 worker를 고정 idle unit으로 연결하여 invocation ID와 MainPID가 실제 부모 PID임을 확인하고, 다른 inode/이미 populated anchor/zero invocation 및 종료 후 observer를 거부한다. 이 결과는 production fixed command identity나 Owner WSL guest와 독립 recovery permission을 보증하지 않는다.

## 증거
- 모듈 d92274669fb153b0dfba703a2e339d237fa37941
- actual test 0b5c048ed92ddeaa95e9796fe3e89cd463d7f731
- 기능 PIN 1fc0a6f2450be028fca5d4834a9d6b234dc6417d: Runner 46328034080 Linux job 141551235698, Windows job 141551235892 모두 PASS.
- 실제 Linux 로그 RQA_ACTUAL_SYSTEMD_STAGE_WITNESS_PASS invocation=true pid_birth=true actual_unit=true owner=false; Cycle35/36 실제 metadata/containment 회귀 PASS.
- Artifact 15336113989, host-profile 1305 bytes, API digest sha256:bae74a09ca8ecb459093b5c327edcf4f5ac20a16f5e443064917b9be3dc00fb7. raw ZIP 독립 hash 미수행. 실제 WSL 아님.

## 후속
Cycle38 root-only one-use gate: retained slice anchor, immutable source PIN, baseline/approval/command hash, 실제 MainPID/InvocationID/start ticks를 묶고 실제 MainPID가 release를 단 한 번 소비하기 전에는 fixture side effect도 금지. 독립 host journal claim 후 release하는 실제 production coordinator는 아직 미연결. 이후 고정 stage launcher, request-owned collector, recovery task와 integration.
