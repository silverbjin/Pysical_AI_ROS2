# G09-R10 사용자 PC 원격 QA 정책 변경

2026-11-29 KST. 사용자 명시 지시: 유료 방식 제외, 일상 PC 분리 불필요, 사용자 반복 개입 최소화, SentinelX 직접 원격 검수 최우선. 이전 격리 환경 우선 정책은 환경 선택에 한해 대체한다. 공개 저장소 self-hosted runner 등록 금지는 유지.

## 원격 접근 검수
SentinelX 무료 슬롯 1개, 등록 호스트 0개 실제 조회. Windows 일회용 enrollment 발급 완료, 설치는 아직 미수행. 등록 코드는 공개 저장소에 기록하지 않는다. 원격 exec, 파일 수집, 백그라운드 작업 최대 3600초 지원 도구 확인. 실제 무료 플랜 권한과 Windows/WSL transport는 연결 이후 확인. 신규 유료 자원 없음.

## 안전 경계
초기 사용자 설치 후 read-only capability/identity 확인. WSL 등록 사용자와 agent 계정 불일치 시 중지, 사용자별 설치 우선 검토. 전용 workspace, 허용 명령 최소화, unrestricted 금지, 개인 파일/비밀 열람 금지. 기존 작업 및 Docker 컨테이너 확인 후 실행, 타 배포판/컨테이너 중단 금지. 실제 timesyncd 변경 및 WSL 대상 종료는 영향 범위/복원 계획을 명시한 별도 승인 이후. Windows host time 설정 변경, 전역 wsl shutdown, OS reboot, 자동 재시도 금지. 장시간 검수 시 PC 전원/네트워크 유지 필요. 사용자 PC에서 실제 시험을 수행하되 독립 VM 시험이라고 주장하지 않는다.

## 인수 계약
기존 isolated lab receipt scope와 gate를 그대로 만족한다고 주장하지 않는다. 사용자 정책 변경에 맞춘 OWNER_REMOTE_QA 증거 scope 및 QG07/08/10 검수 계약 개정안을 별도로 리뷰하고 기존 독립 검수 증거를 보존한다. 실제 환경 및 서비스 복원, 각 >=600초 idle/load, step0, rate/guard/anchors, 외부 UTC 별도, candidate hash 및 archive 검증 기준 불변. 기존 gate/receipt 미수정, 기능 PIN 0816a5d116063fd0816c3de50d3a00a4fe0043cb 유지. QG07 BLOCKED, QG08 NOT_RUN, QG10 HOLD, F06 FAIL, F01 NOT_RUN, main HOLD. 기존 PASS 반복 금지. 최종 사용자 인수 및 별도 병합 승인 유지.

이번 변경은 정책 문서만이며 Agent 설치나 실제 원격 명령 수행, 환경 변경, 신규 배포는 하지 않았다.
