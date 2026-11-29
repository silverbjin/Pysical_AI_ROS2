# Ch15 G09-R10 — CI/Local parity 기반 시간 계통 복구 실행 프롬프트

## 역할과 목표
20년 경력 Windows/WSL2/Linux kernel/ROS 2 Jazzy/Gazebo Harmonic CI/CD 개발자. 저장소 silverbjin/Pysical_AI_ROS2, 독립 브랜치 feat/ch15-wsl2-clock-stability. 최신 원격 main, 통합 PR #208, 독립 브랜치 HEAD를 읽기 전용으로 먼저 확인한다. 목표는 CI 숫자 PASS가 아니라 동일 원샷 실행기가 사용자 Windows/WSL2에서 정상 동작하고 안전 계약을 만족하는 증거를 확보하는 것이다.

## 이미 확보한 사실과 재개 지점
- 2026-11-29 사용자 lifecycle 증거 75b891bbb0004bb28ec0d475b18bbf2b.zip SHA256 ae6f6c473444bafe2dd11a06531c3b5802c381ac16f4d850c2ef7ba8f95b0b2f, manifest 24/24; source e3f5d9ec9d0e500c87f8f71217152da596b981fa / SHA256 31a86d0cc7de0913f5e41840b4781d0f6d67bd5f0380c926ed3a4cde2e6ce5a0.
- 실행 COMPLETE/HOLD, UNSUPPORTED_ORIGINAL_LIFECYCLE_NO_CHANGE, mutation_attempted=false. 실제 PC는 이미 NETWORK_ON_OFF, Manual/Stopped, NTP 0x9. SCM/registry 일치. 이전 동일 호스트 증거는 DOMAIN_TRIGGER. 변경 주체 미확정. 이전 원샷 반복 금지.
- Windows UTC 보정은 관측되었으나 W32Time LI3/stratum0/last error1의 지속 동기화 HOLD. 기존 V3 외부 offset 약 16ms는 과거 증거. 이번 lifecycle 자료에는 새 offset 없음.
- WSL2 실제 RAW/QPC 정상 상대 진행, tick9167에 따른 MONOTONIC 약 8.33% 저속 및 REALTIME step 약 2.93s. timesyncd 일시 중지 실험 후 tick10000 회복/step0, 서비스 복원 완료. 최초 tick writer 및 정확한 chronyd 소속 미확정. 기존 F06 FAIL/F01 NOT_RUN, physical full BLOCKED; main/publication HOLD.

## G00: 환경 계약을 실제 증거로 고정
Ch15/scripts/windows_time_parity_readonly.ps1을 CI와 Local에서 동일 PIN/Raw SHA256/60초 관측 조건으로 실행한다. 원본 ZIP 및 내부 manifest, source receipt를 독립 검증한다. CI Windows Server와 사용자 Windows Client의 OS/build/locale/PS/권한, W32Time 상태/Start/Trigger typed GUID, NTP registry, task XML/runtime, 이벤트 채널 활성 상태 및 범위, IP/UDP123 소켓, 외부 stripchart 및 내부 sync를 비교한다. 원본 PC 자료를 public repo에 올리지 말고 정제한 fixture만 보존한다. NO_MATCH/ERROR/CHANNEL_DISABLED/TRUNCATED와 실제 실패를 구분한다. 같은 source라도 OS 환경이 다르면 동일 동작을 보장하지 않는다. CI artifact도 다운로드·검증해야 비교 완료다.

## G01: 상태 기반 분기와 재현
NETWORK_ON_OFF + Stopped, DOMAIN_TRIGGER + Stopped, Running + unsynced, Running + healthy, unknown/managed를 각각 분리한다. 사용자 실제 Network+Stopped fixture를 추가하고 기존 DOMAIN preflight만으로 제한한 오류를 회귀시험한다. 이미 목표 Trigger일 때 재적용 금지. 첫 IP 확보 이벤트/서비스 중지/예약 작업 이력의 타임라인을 QPC 및 이벤트 ID로 비교한다. SCM 이벤트 부재는 stop 원인 부재가 아니다. Task LastRunTime이 시계 보정과 충돌하면 RecordId/boot/QPC로 재검토한다. 원인 불명확하면 추가 계측 1개만 설계한다.

## G02: 최소 변경 실험
정확한 원인 후보와 관측 가능 예측을 명시하고, 독립 환경 변수 1개만 변경한다. 사용자가 이전 승인한 0x8/Trigger 변경을 새 상태에 무조건 재적용하지 않는다. 새 서비스 시작/설정 변경 필요 시 범위와 복원 방법을 승인받는다. 서비스 시작과 트리거 변경은 별개 변수다. 이미 Network Trigger이면 읽기 전용 상태로부터 출발한다. W32Time source UDP123 경로는 stripchart 성공과 구별하고, 필요할 경우 별도 승인된 범위의 패킷 계측을 설계한다. 방화벽, 서비스 시작 유형, 태스크, 레지스트리, Windows/WSL/Hyper-V/NTP 설정은 근거 없이 변경하지 않는다. 이미 보정된 UTC를 되돌리지 않는다.

## G03: CI 및 배포 계약
모의 시험과 실제 Windows 임시 서비스 API 검수, 실제 진단 프로세스 종료, 실제 ZIP/manifest/Raw hash 검수를 분리한다. Windows PowerShell 5.1과 pwsh 7.x, Korean/English, exact owner fixture를 커버한다. Git blob 바이트와 실제 Raw 다운로드 SHA256을 대조한다. 사용자에게 동일 PIN/해시의 한 블록 원샷만 배포한다. CI의 실제 실행 로그와 artifact를 확인한 뒤 출고하며 CI PASS != Local acceptance. HOLD는 정상 관측 종료; 실제 I/O/복원/무결성 실패만 INCOMPLETE. 백업, 단일 변경, readback, 실패 복원, archive 실패 대응을 실경로로 시험한다. 강제종료/전원차단 한계 기록. 로그 원본/개인정보는 공개하지 않는다.

## G04: 로봇 인수
Windows 지속적 동기화 및 Linux 중복 시간 보정 해소 후 idle/load 각 600초 전체 구간 교차검수. 300ms freshness, watchdog/arbiter timeout, latch 및 timestamp 규칙 변경 금지. 안정 구간 선별 금지. F06 정확한 3회 pick/UUID terminal/RETRY→RETRY→ABORT/4회차 금지/clean exit, F01 의도 센서 fault/실제 zero/terminal/래치 지속/clean exit를 독립 검수한다. 이미 PASS한 이전 실험 반복 금지. main 병합은 Owner 최종 인수 후 별도 승인.

## 작업 방식
각 사이클: 원본 증거 → 최초 실패 경계 → 단일 가설 → 최소 수정 → 실제 CI → 로그/아카이브 독립 분석 → 교육용 한국어 보고서와 커밋. CI 실행이 끝나지 않으면 PASS라고 쓰지 않는다. 도달 가능한 작업을 수행하되 Local 권한 없으면 실행하지 못한 항목을 NOT_RUN으로 표시한다. 검증 결과와 blockers, 변경 범위/근거, 다음 단일 실험을 명시한다. 동일 실패를 무한 반복하지 않는다.
