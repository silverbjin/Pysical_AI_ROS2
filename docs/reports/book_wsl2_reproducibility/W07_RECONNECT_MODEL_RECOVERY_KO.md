# W07 재연결 및 기존 PPO 원본 회수 보고 (2026-12-09 KST)

## 실제 결과
SentinelX online, 기존 allowlist 32개 유지. WSL2 Ubuntu-24.04 stopped 상태에서 승인된 읽기 전용 preflight로 시작. bash -n 사전/실제 대상 PASS, 업로드 및 실제 SHA256 일치. 동기 실행 rc0, 1.9s. 실행 중 SentinelX job 0 및 로봇/QA process 표본 없음. ROS Jazzy setup 존재, Python3.12.3, DISPLAY=:0, WAYLAND_DISPLAY=wayland-0. 기존 W05 venv는 gymnasium1.1.1/NumPy2.2.6이므로 Ch12 ROS venv와 분리한다.

## 원본 모델 회수 (파일 존재 및 host SHA256)
|절|manifest GitHub SHA256과 로컬 일치|final bytes|final SHA256|best SHA256|
|---|---|---:|---|---|
|12.4|MATCH|1951100|1967a55edc801e005a312ad4261ace9f4f3c527caea75b9691b9b49196dde325|1967a55edc801e005a312ad4261ace9f4f3c527caea75b9691b9b49196dde325|
|12.8|MATCH|1950900|44ec505d17c5c6c26a865abe66a30c487fcdbaeb31544439a80ce585b47a535c|bb481a07720ce91140f77cf09afcd181e2598e581d28f34556bfe7dfdfad054b|

원본은 기존 결과 JSON이 가리키는 Owner 실험 경로에서 확인. 과거 GitHub ZIP 404 및 .gitignore 제외는 보존. 실제 바이너리 SHA256은 이번 최초 기록이며 과거 독립 ZIP digest와 일치했다는 주장을 하지 않는다. manifest 비교는 GitHub 본문을 SHA256 해시한 뒤 host 값과 비교. 원본 체크포인트의 ZIP/schema/안전한 로딩 및 실제 추론, 배포 권리 검증은 미완료. 기존 결과는 성능 성공 증거가 아니다. 신규 학습 금지.

## 독립 Ch10 최신 JOIN
4b7bfc9f35f00a94fdffde24f61899902f74136a: G06_DYNAMIC_CANDIDATE_CI_PENDING, WAIT_G06_CI_TERMINAL_JOIN. 기존 CI 원본 검수된 G02 valid 4064/negative24/error0, G03 3360 targets, G04 fixture ROS 4944 commands, G05 scoped physics PASS; G06 CI 48193493552 pending at ledger. WSL2 8행 HOLD 유지. 독립 개발 재사용, 중복 구현/CI 금지.

## 실제 실행 제한
새 core 설치/Viewer 후보 스크립트는 container bash -n 및 embedded Python AST 통과. 원격 업로드 요청은 안전 검사에서 차단되어 실행하지 않았으며 우회하지 않는다. 이 차단은 Agent 권한 문제가 아님. 신규 CI/학습/제품 runtime 0. 신규 read-only preflight 1. 기존 15 runtime runs 보존. W07 R1~R3 및 W08~W10 미완료. 다음은 지원되는 검수 경로로 W07_CORE admission 완료 후 기존 모델 replay/ROS integration. main/reader repo/전역 환경 변경 없음.
