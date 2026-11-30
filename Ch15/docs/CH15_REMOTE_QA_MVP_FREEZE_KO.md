# Ch15 G09 — Remote QA MVP 범위 동결 및 로봇 실습 우선 정책

2026-11-30 사용자 결정. 기술 도서의 실습 인수가 목적이며 Remote QA 플랫폼 완성은 필수 산출물이 아니다. 이 문서는 기존 RQA-06/07 확대 개발 계획과 Cycle54의 다음 개발 지시를 대체한다. 이전 보고서와 코드 및 검수 결과는 역사적 증거로 보존한다.

## 1. 동결 기준
- 기능 PIN: 373db2df06ea8b1ea32ff2211843ac0f16203e6e.
- Cycle54 보고서 HEAD: 4a338915f5250ec8183284d44d32353a03db5bef.
- Runner46338957754 Linux/Windows PASS, Installer46338957804 PASS, Book46338957756 PASS. 실제 hosted root ledger/host journal fixture PASS; actual Owner WSL2 load, live service recovery, isolated-lab acceptance NOT_RUN. 이 시점의 RQA 코드 및 기록을 연구/재사용 자산으로 동결한다.
- 실제 PC에 설치된 Runner는 e9ca48d2a83aabe2bdd185f90f565aeeba4fc3f4 기준 마지막 검증 상태. 최신 개발 PIN을 배포한 것으로 간주하지 않는다.
- MVP 완료의 의미: 실제 SentinelX 상태 조회, 고정 요청 전달, Inventory22/22, 30초 Preflight 및 읽기 전용 Readiness, 결과/해시 수집이 확보되었다. Native CI에서 검증한 확장 기능은 미배포 후보이다. 무인 서비스 변경·재시작·전원 장애 복원은 MVP 인수 범위 밖이며 사용 금지.

## 2. 개발 중단 범위
Cycle55 이후 범용 Host/Guest 컨트롤러, Docker RPC/상태기계, 운영용 자동 복구 서비스, 자동 업데이트, 실시간 모니터링, 추가 원격 특권·권한, 별도 플랫폼 및 fixture-only 확장 개발 중단. 기존 미검증 production dispatch HOLD 유지. Remote QA에 신규 기능이 필요하다는 이유만으로 로봇 검수를 지연하지 않는다. 실제 실습 검수에 직접 필요한 최소 수정만 별도 증거와 함께 clock/mission 브랜치에서 수행한다. 새로운 원격 기능 확대는 별도 사용자 결정.

## 3. 우선 경로: 원래 로봇 문제 해결
1. 최신 main/clock/mission, PR208/209 및 acceptance ledger 확인. 기존 G04/G05/G06/G07/G08 scoped PASS 재사용. F06 실제 실패 원본과 시계 계통 원본 로그를 재분석하여 최초 실패 경계 및 원인 가설을 좁힌다.
2. 기존 PIN 0816a5d116063fd0816c3de50d3a00a4fe0043cb의 collector/transaction/verifier와 기존 검수용 데이터를 우선 재사용한다. 가능한 읽기 전용 진단과 오프라인 비교부터 수행. 원격은 이미 검증된 조회/수집 범위만 사용. 새로운 production remote mutation 경로는 구축하지 않는다.
3. 필요하면 사람이 로컬에서 감독하는 한 번의 SHA 고정 진단 절차 또는 실제 격리 실험실로 전환한다. 로컬 수동 실행 역시 안전성·복원 계약 면제 아님. 기존 진입점 hard HOLD를 제거하거나 우회하지 않는다. 정확한 원본/백업/서비스·워크로드·권한·실행 PIN과 독립적으로 검증된 복원 경로가 확보된 경우만 기존 승인 범위의 일시 변경을 실행한다. 로컬 감독이 필요한 경우 한 번의 최소 사용자 조치로 통합하되, 실행기 실제 검수 이전 배포 금지. 불확실한 복원 시 신규 변경 금지. Windows 시간 쓰기/전역 WSL 종료/다른 신규 작업 종료/무단 권한 확대 금지. 기존 승인(이미 검토된 Ubuntu-24.04 워크로드 중단과 대상 재시작, temporary timesyncd 변경, 620s idle/load, 원상복구)만 사용한다.
4. QG08: 기존 정량 기준 유지, 각 유효 관측 >=600초, 시간 불연속 0, 기존 속도/보호 상태 기준, 독립 데이터 검증 및 원상복원. 기존 Windows UTC 외부 정확성 FAIL 별도 해결. 복원 후 재발 여부 확인. 단기 fixture 또는 서비스 중지 중 일시 정상만으로 원인/영구 안정화 PASS 선언 금지.
5. 실제 미션 F06 → F01. 기존 UUID/재시도 제한/STOP/freshness/Watchdog 기준 유지. 실제 실패가 남으면 단일 원인 중심 디버깅→검증→교육 보고서. 무의미한 반복 금지.
6. QG07~10 및 L3 실제 인수 계약은 유지한다. Owner diagnostic과 isolated lab evidence는 별개이며, 격리 실험실이 없는 상태에서 기존 필수 gate를 임의 해제하지 않는다. 계약 변경 필요 시 근거와 최소 대안 제시 후 별도 결정. 실제 최종 인수와 병합 전 조건을 충족하기 전 main HOLD 유지.

## 4. 브랜치 정책
- feat/ch15-remote-qa-runner는 동결 자산. Draft PR209는 운영용 완성/전체 병합을 자동 추진하지 않는다. 기존 커밋 삭제·rebase·force push 금지.
- feat/ch15-wsl2-clock-stability: 시간 계통 진단/최소 해결 및 실제 검수. feat/ch15-mission-engineering (PR208): 실습 미션과 안전 검수.
- 최종 인수 전 PR209 전체를 기계적으로 병합하지 않는다. 도서 실습에 직접 필요한 검증된 파일만 의존성/CI/증거 확인 후 선별 통합. 동결 보고서와 필요한 참조 보존. Ch01~14 변경 금지. 최종 실제 인수, 권한 및 CI 확인 후 main 병합.
- 이전 정책과 충돌하는 경우 이 문서의 개발 범위 우선. 이전 정량/안전 인수 계약은 완화하지 않는다.

## 5. 종료 판정
REMOTE_QA_MVP_SCOPE_FROZEN (기능 확대 종료, 실제 운영 변경 기능 미인수).
G09 원래 시간 문제 미해결, QG07 BLOCKED / QG08 NOT_RUN / QG10 HOLD / F06 FAIL / F01 NOT_RUN / main HOLD. 이 문서 작성만으로 어떤 실제 검수도 PASS로 바꾸지 않는다. 다음 작업은 시간 불연속과 F06의 실패 증거 분석 및 기존 수집기의 최소 로컬 검수 경로 선정이다.
