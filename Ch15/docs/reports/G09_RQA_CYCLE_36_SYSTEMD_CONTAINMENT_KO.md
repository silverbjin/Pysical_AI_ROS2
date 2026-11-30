# G09 RQA Cycle 36 — 실제 systemd retained slice 및 descendant containment

## 판정
RQA_HOSTED_SYSTEMD_CONTAINMENT_BOUNDARY_PASS. Native Linux 실제 systemd transient service fixture, Native Windows 회귀 PASS. Owner WSL2 production 적용 및 독립 lab 미완료. 실제 사용자 시스템 변경 없음. RQA-06 HOLD, main 병합 금지.

## 원인·가설·시험
Windows Job Object는 Windows descendants에 대한 native 경계를 확인했으나 WSL의 systemd 및 guest process를 직접 소유하지 않는다. PID/name/PPID 검색이나 host client 종료에 의존할 수 없다. Guest에서 systemd가 프로세스를 출생 시점부터 request slice 하위 service cgroup에 배치하고, 별도 세션 descendant도 상속하며, service 종료 후 동일 slice의 recursive populated=0을 확인하는 가설을 검증하였다.

- CI 전용 test_remote_qa_systemd_actual.py는 Linux hosted runner에서 sudo로만 실행. 고유 request ID의 transient anchor (oneshot true, remain-after-exit)로 slice 유지. 기존 서비스나 clock 설정/영속 unit 수정 없음.
- Type=exec, KillMode=control-group, Delegate=no, 제한 시간 지정으로 transient worker 실행. 부모/child가 실제 /proc/self/cgroup을 기록하고 child는 start_new_session=True로 분리.
- 실제 두 PID가 동일 request slice/worker service에 속하며 populated=1, 동일 boot instance/device/inode 확인.
- 생성한 worker unit만 systemctl stop. 동일 slice의 populated=0 및 anchor active 확인. cleanup은 고유 fixture unit/anchor/slice만 대상으로 함.
- 이 시험은 Ubuntu hosted Linux fixture이며 Owner WSL kernel/systemd 및 실제 collector에서 동일한 조건을 보증하지 않는다. Windows/guest/Docker 경계 모두 결합한 production 독립 복구도 미완료.

## 증거
- test 2c9cce81a08c1676354d10f687b7116e6a86803e
- 기능 PIN 0a043ab00cb914c36b40e63c12659d8ab86375ed
- Runner 46327794754: Linux 141550479574 PASS, Windows 141550479270 PASS. 실제 Linux 로그 RQA_ACTUAL_SYSTEMD_CONTAINMENT_PASS from_birth=true detached_child=true retained_slice=true owner=false; actual Docker metadata PASS도 확인.
- Artifact 15337115179 host-profile 1304 bytes, API digest sha256:ae6ea1f2fc5a4f6b07117ab9d0595fe2358e0c88b0e91ef52a7b81c5ac33fcdd; raw ZIP 독립 hash 미수행, owner evidence 아님.
- Cycle35 Installer 46327687572 Linux/Windows PASS.

## 후속
Cycle37의 독립 read-only systemd unit invocation ID, MainPID/start ticks, actual ControlGroup 및 request slice receipt 바인딩을 개발 중. 이어 immutable fixed stage launcher, root-owned one-use gate, collector request container full-ID durable receipt, actual recovery task 연결. 기존 0816a5d collector PIN/기존 read-only Broker/agent allowlist 유지. 승인된 대상 이외 작업·사용자 재부팅·clock write 금지. 모든 실환경 인수 완료 전 병합 금지.
