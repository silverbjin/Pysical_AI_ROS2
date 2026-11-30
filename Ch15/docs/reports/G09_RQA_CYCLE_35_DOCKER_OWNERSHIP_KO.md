# G09 RQA Cycle 35 — 요청별 Docker full-ID 소유권 계약

## 판정
RQA_REQUEST_OWNED_DOCKER_METADATA_BOUNDARY_PASS. 실제 hosted Linux Docker create/inspect/remove 검증 PASS, Native Windows/Linux 단위 회귀 PASS. 기존 collector는 아직 이 모듈로 교체되지 않았으며 RQA-06 production 통합 HOLD. Owner 환경과 독립 lab은 미검수. Main merge 금지.

## 원인과 수정
기존 0816a5d collector는 임의 이름과 공통 diagnostic label 기반으로 컨테이너를 정리한다. Windows client 종료만으로 guest나 daemon 소유 리소스 종료를 증명하지 못한다. 이름 재사용, daemon 교체, 다른 request의 label, 중단된 create의 불확실성이 있어 기존 성공 PIN을 수정하지 않고 새 경계를 구현하였다.

- remote_qa_container_contract.py: 요청 ID, role(plain/ros), daemon ID, local image ID 및 기존 immutable ROS digest, 고정 620s, non-root user, 고정 두 bind mount, readonly rootfs, network none, tmpfs, 기존 ROS isolation env를 명시한 create-only argv.
- 성공한 create stdout의 full 64-hex ID와 inspect의 ID/daemon/image/label/role/argv/mount/user/network/privilege/state를 비교해 생성 receipt를 정규화.
- start, stop, remove는 생성 receipt와 fresh inspect receipt가 일치하는 정확한 full ID에만 한정. running remove 및 generic force cleanup 금지. create 응답 유실은 label/name 검색으로 복구하지 않는다.
- 단위시험 3개: 생성→inspect→상태별 argv, 변조/다른 daemon/짧은 ID 거부, 경로 삽입/권한/불확실 create 거부.
- 실제 hosted Linux Docker fixture는 외부 pull 없이 빈 테스트 이미지 import, stopped container create/inspect, full-ID remove와 request census zero 확인. 실제 ROS workload/start는 하지 않는다. 이 fixture는 production cleanup permission을 발급하지 않는다.
- 실제 pinned ROS image/daemon 조회 및 source/mount 경로 보호, 보호 receipt의 fsync/ACL 및 claim 연결, create-before-start dispatch, independent guard와 기존 collector 교체는 다음 구현 대상.

## 증거
- 구현 ee01e67cccf117efb5a13d3b32ab9fad53fb5af3
- 단위시험 638c101cc4eae368a7d1edde1f9d90305fba6a04: Runner 46327591994 Ubuntu/Windows PASS.
- path trigger c04c217bd229c441ee411d36d2c9059bd9abdf98: Runner 46327606346 Ubuntu/Windows PASS.
- actual Docker fixture fc07dec8d8d1c8ea39d0db0228d72c860912b32b
- 기능 PIN 4c1679473e02b2e53d5996282a3ffe4cb8d8ccd9: Runner 46327687565 Ubuntu job 141550156110, Windows job 141550155854 모두 PASS. Linux 원본 로그 RQA_ACTUAL_DOCKER_METADATA_PASS started=false pulled=false owner=false. Book 46327687570 PASS. Installer 46327687572 Linux PASS, Windows 후속 확인.
- Artifact 15336264884 host-profile only, 1304 bytes, API digest sha256:424dd209d286613eb2b46980ada9ad645d5cbfe5bb017e10df1b16fa5c44dc50. raw ZIP 독립 hash 미수행. 실환경 proof 아님.

## 사용자 환경과 후속 작업
SentinelX ONLINE 복구 및 기존 allowlist/no script_run 유지 확인. 읽기 전용 Windows WSL 목록에서 대상 Ubuntu-24.04가 Stopped였으므로 임의 부팅/서비스 변경/clock write 없이 개발을 진행하였다. w32tm source query는 Windows 접근 거부로 결과 없음; 기존 사용자 승인 범위를 확대하지 않는다. 실제 작업 직전에 fresh private workload census/backup/approval binding 필요.
Cycle36 hosted Linux systemd transient fixture 구현 중: process from birth, detached-session descendant, retained slice after worker stop. CI 확인 후 생산용 request slice/collector/independent task에 연결한다. 기존 자동 재개 작업 활성 상태 유지. 모든 L3/독립 lab/F06/F01 완료 전 병합 금지.
