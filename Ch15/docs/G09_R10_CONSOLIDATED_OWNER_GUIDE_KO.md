# G09-R10 통합 사용자 인수 최소화 가이드 — RELEASE_HOLD

## 현재 상태
기능 후보 PIN 96186f9f4cc33f9ac5be77abdf9c931bf0a59fd7, Raw SHA256 cdf36d0d4cf230ad87e37cbb2040360b53d354221f9e5d4a54a0ad530de1c8cb. 이는 개발 검증용 후보이며 사용자 실행 승인/배포가 아니다. RG07 HOLD, RG08 NOT_RUN, RG10 HOLD. 이전 승인된 G02-B 일반 시작 1회/재동기화 1회는 이미 소비되었다. 기존 ZIP은 마지막 Running, rollback FAILED_OR_UNVERIFIED였으며 현재 PC 상태는 조회하지 못했다. 반복 실행/임의 stop/resync 금지. 실제 시계 보정/정상 runtime 값을 되돌리지 않는다.

## 다음 인수는 통합 1회로 계획
1. 우선 격리 Windows Client 10 19045 / ko-KR / Pktmon19041.4522 / PowerShell7.7 환경을 확보할 수 있는지 확인. 공유 CI/실제 W32Time을 무단 변경하지 않는다. 없으면 RG08 NOT_RUN 유지.
2. 동일 후보의 실제 전체 진입점 및 정상 상태 전이/캡처/복원 검수. 64MiB/all-component scope의 변경 근거와 원복 계획 검토. 이미 확보한 실제 NTP 샘플과 현재 사용자 미복원 증거 재사용.
3. 실제 사용자 PC의 현재 서비스/소유권/설정 상태를 먼저 read-only 확인하는 단계와, 필요한 경우 별도 승인된 복원 또는 안정화 단계의 조건부 분기를 하나의 원샷으로 묶는다. 현재 Running이라고 가정하지 않으며 이전 PID만으로 소유권을 단정하지 않는다. 안전 경계에서 HOLD하고 원본 증거를 자동 보존한다. 추가 resync는 새로운 명시 승인 없이는 실행하지 않는다.
4. Windows 지속 동기화(내부 정상+외부 오차), WSL2 idle/load 각600초 전체 구간을 독립 검수. 300ms freshness, timeout, latch, timestamp, no cherry-pick 유지.
5. 환경 안정화 이후에만 R11 F06/R12 F01 순차 검수. 기존 성공 기능 반복 금지. 최종 Owner acceptance 및 별도 main merge approval.

## 출고 기준
state_transition_release_gate.py --receipt Ch15/evidence/g09/r10_state_transition_release_receipt.json --require-release 명령은 하나라도 non-PASS이면 exit1. Green candidate CI와 release readiness를 분리한다. 실제 Windows10 Client 검수와 사용자 PC에 대한 원래 상태 확인이 미완료이므로 현 단계에서 사용자용 원샷 명령을 제공하지 않는다. 기존 source/receipt 및 private original archive를 보존한다. 실제 PC 원본은 공개 repo에 커밋하지 않는다.
