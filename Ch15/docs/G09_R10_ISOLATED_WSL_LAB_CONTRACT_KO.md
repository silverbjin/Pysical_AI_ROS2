# G09-R10 — Owner PC 감독형 실험 및 최종 인수 계약 (2026-11-30 개정)

## 승인 범위 변경
2026-11-30 사용자 명시 지시: 별도 격리 Windows/WSL2 대신 현재 사용자 PC를 실험환경으로 사용한다. 독립 물리/VM 실험실 확보 조건은 폐기한다. 이전 hosted Windows import 실패와 기존 실제 증거는 이력으로 보존한다. 동일 PC에서 실험과 인수를 수행하되, 실험 실패를 성공으로 승격하거나 독립 검증을 생략하지 않는다. 공개 self-hosted runner 등록, 다른 배포판 종료, 전역 WSL 종료, 무단 권한 확대, 유료 VM, Remote QA 기능 확대 금지.

## 안전 경계
- 실험 대상 Windows Host 및 Ubuntu-24.04 WSL2. 다른 배포판/업무 서비스/개인 파일은 보호한다. Windows 시각 동기화 설정 변경/재동기화 및 영구적인 Guest NTP 변경은 기존 승인 외 별도 명시 승인 대상으로 유지한다. 시스템 시각 변경은 인증, 로그, 예약 작업 등에 영향 가능; 실행 중 미션 금지.
- 기존 대상 restart 및 검토된 Guest workload 중단, timesyncd 일시 변경/복원 승인만 계승한다. fresh census 및 exact baseline, 변경 전 복원 절차/검수된 실행기를 확보한다. 실제 장애 상황에서 독립적으로 복원할 수 있는 감독형 로컬 경로를 사용한다. SentinelX allowlist 우회 또는 관리자 권한 자동 확대 금지. 필요한 관리자 로컬 단계는 단일 명령/절차로 사용자에게 요청한다.
- 실험/인수 각각 exact source SHA, 원본 아카이브 및 내부 파일 해시, 최초 실패와 복원 결과 기록. 기존 hard HOLD 실행기는 우회하지 않는다. 실제 별도 lab이 없다는 사실을 명시하며, 독립 수치 재계산/증거 검증을 통해 검수한다.

## 실험 순서
1. 실제 read-only Windows W32Time 상태, NTP 외부 비교 및 Guest inventory 확인. Windows Host UTC 부정확/unsynced이면 먼저 Host 기준을 해결하기 위한 별도 승인과 관리자 로컬 실행을 요청한다. Guest NTP 단독 영구 disable 선행 금지.
2. 기존 Raw candidate PIN 0816a5d116063fd0816c3de50d3a00a4fe0043cb 및 canonical embedded12 hash 검증. 원본 inventory/backup, protected settings, service links, native actual runner 및 독립 복원 검증. 필요한 변경은 clock/mission 브랜치에서 최소 범위만 구현한다.
3. Same exact collector 30s idle/load는 plumbing 및 진단만. 실제 승인된 단일 변수 실험과 원상복원 후 정상 steady configuration에서 idle/load 각620s, 유효 각600s, 기존 rate/step/guard/timex 기준을 적용한다. Windows 외부 UTC 정확도 별도 검수. 평균 상쇄 방지 short-window rate 기준 유지.
4. 원래 상태와 intended steady state를 구분. 일시 실험에서는 성공하더라도 원래 서비스 상태/설정 복원; 실제 영구 조치가 필요하면 별도 승인, 적용 전 backup 및 복원 경로, 적용 후 전체 검수. 정확한 독립 결과 검토 후만 QG07~10 상태 변경. 별도 lab 대신 같은 Owner PC의 실험 증거를 사용한다. 실제 owner/실험 증거 및 기존 안전 기준은 유지한다.
5. F06 RETRY→RETRY→ABORT, F01 STOP 실제 검수 및 final Owner 인수. 인수 전 main HOLD. 사용자 승인 전 실제 변경 금지. 교육용 보고서와 SHA 고정 실행기 보존.

이전 계약의 역사적 본문: 해당 파일 이전 PIN 9f94532f8dc27eb51f147b30686ccb2624f82db7. 본 계약은 별도 lab 요구만 변경하며 자동 remote mutation, 영구 변경, 무검증 실행 허용이 아니다.
