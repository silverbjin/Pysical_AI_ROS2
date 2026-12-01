# Physical AI ROS 2 — Ch16 Validation Engineering

《ROS 2로 구현하는 피지컬 AI》 16장, 요구사항 → 실행 → 관측 → 독립 판정 → KPI → 실패 분석 → 발표. **Owner L3 범위 한정 최종 인수 PASS(7/7), 출판·재배포 HOLD.** [최종 인수 보고서](docs/reports/G09_FINAL_OWNER_CLOSEOUT_KO.md). 기존 Ch14·Ch15는 승인 범위에서만 계승합니다.

## 프로젝트 범위
- Mock: ROS 2 Jazzy의 실제 DDS, 논리 미션/Action/Watchdog 및 복구 관측. 전체 물리 미션 성공 아님.
- Gazebo Harmonic: 독립 RGB-D/조명 및 IMU 실험. 기존 Ch15 기본 주행은 역사적 증거만 인용.
- MuJoCo: 기존 Ch15 독립 관절 데이터 분석, 새 전체 물리 로봇 실험 아님.
- WSL2 Ubuntu 24.04 / Python 3.12 / ROS 2 Jazzy, CPU 기본; GPU는 별도, WSLg Overlay는 Owner 검수 완료. 실제 보드/로봇 미사용.

## Installation & Usage
[**G09 사용자 인수 가이드 — SHA256 고정 원샷**](docs/OWNER_ACCEPTANCE_GUIDE_KO.md). 기능 PIN `20683938537bcc6c2a5bfb2a5bcdae5c1e4d8b8d`, Bootstrap SHA256 `407a4ec37729cf73616a7f12e11647370402e9a0d71184b1988dfcf0eb2619fd`. WSL2 Ubuntu24.04 / Python3.12 / Docker (Jazzy/Harmonic in container). 실제 Linux CI에서 세 자동 모드와 headless camera, 원격 다운로드, 아카이브가 성공했습니다. Owner WSLg Overlay 및 L3 범위 한정 PASS. 로컬 검수 완료 범위이며 출판 릴리스가 아닙니다. 호스트 sudo/서비스/clock/network 수정 없음.
[8절 가이드](docs/LAB_16_1_GUIDE_KO.md) · [연습문제](docs/EXERCISE_GUIDE_KO.md) · [최종 도서 범위](docs/FINAL_BOOK_RELEASE_KO.md).

## Architecture
[Mock 시스템 Mermaid](docs/system_architecture.mmd) · [독립 물리 그래프](docs/physical_architecture.mmd) · [Mock ICD](docs/ICD_KO.md) · [물리 ICD](docs/PHYSICAL_ICD_KO.md) · [TF 관측](docs/TF_TREE_KO.md). 실습 16.4는 [문서화 가이드](docs/LAB_16_4_GUIDE_KO.md)를 사용합니다. Mock 제어 명령은 Arbiter 단독으로 /cmd_vel에 전달하며, 관측자는 명령을 발행하지 않습니다.

## Validation & Evidence
[인수 원장](docs/CH16_ACCEPTANCE_LEDGER.md) · [G05 결과](evidence/g05_v3_receipt.json) · [S04 결과](evidence/g05_v2_relay_receipt.json) · [표준 10회 원장](evidence/g03/attempts.csv) · [물리 센서 실험](evidence/g04_receipt.json). Run ID / Scenario / Profile / Seed / PIN / scope / artifact SHA256을 함께 보존합니다. 원본 실패와 정제 영수증을 구분합니다. 실제 WSLg Overlay 사용자 확인 완료; 출판 릴리스 태그 없음.

## Known Issues / Troubleshooting
[실패 분석 및 정오표](docs/KNOWN_ISSUES_KO.md). 전체 물리 Pick–Return–Place 및 물리 F01 BLOCKED; PlotJuggler GUI 미검증; WSLg Overlay Owner PASS. 시간 계통 및 Remote QA 추가 개발 동결. 환경 문제를 숨기기 위한 안전 제한 완화 금지.

## License / Asset Rights
[자산 권리 원장](docs/ASSET_RELEASE_REGISTER_KO.md) 확인. root LICENSE 미확인, 권리/출판 HOLD. 외부 모델·94개 native 자산·원본 MCAP·Owner 로그의 재배포 금지. 신규 코드 버전 0.1.0은 개발용 패키지 버전이며 출판 릴리스가 아닙니다. [변경 이력](CHANGELOG.md).

G07 개발판: [16.5 Debug Overlay 및 OBS 실습](docs/LAB_16_5_GUIDE_KO.md). 실제 카메라와 synthetic status fixture 분리, scoped L0/L1/L2 PASS ([receipt](evidence/g07_v2_receipt.json)). Owner WSLg Overlay PASS.

G08: [Q1–Q12 해설](docs/EXERCISE_GUIDE_KO.md), [STAR 발표 10장](portfolio/PRESENTATION_OUTLINE_KO.md), [RCA](portfolio/RCA_TEMPLATE_KO.md), [기술 부채](TODO_List.md). G08 scoped L0 PASS ([receipt](evidence/g08_receipt.json)); Owner 기술 인수 완료; 출판·재배포 HOLD.
