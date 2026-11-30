# Physical AI ROS 2 — Ch16 Validation Engineering

《ROS 2로 구현하는 피지컬 AI》 16장, 요구사항 → 실행 → 관측 → 독립 판정 → KPI → 실패 분석 → 발표. **개발판 [Unreleased], Owner L3 및 공개 배포 HOLD.** 기존 Ch14·Ch15는 승인 범위에서만 계승합니다.

## 프로젝트 범위
- Mock: ROS 2 Jazzy의 실제 DDS, 논리 미션/Action/Watchdog 및 복구 관측. 전체 물리 미션 성공 아님.
- Gazebo Harmonic: 독립 RGB-D/조명 및 IMU 실험. 기존 Ch15 기본 주행은 역사적 증거만 인용.
- MuJoCo: 기존 Ch15 독립 관절 데이터 분석, 새 전체 물리 로봇 실험 아님.
- WSL2 Ubuntu 24.04 / Python 3.12 / ROS 2 Jazzy, CPU 기본; GPU·WSLg GUI는 Owner 별도 검수. 실제 보드/로봇 미사용.

## Installation & Usage
개발용 명령입니다. 최종 사용자용 SHA256 고정 원샷은 G09에서 제공하며, 아직 릴리스로 인정하지 않습니다. 이미 ROS 2 Jazzy가 설치된 격리 Ubuntu에서 실행합니다. 새 로컬 작업 폴더 사용, 다른 로봇과 도메인을 공유하지 마십시오. 기존 workspace를 덮어쓰지 않습니다.

```bash
# 실제 G05 합격 소스 PIN (G06 문서는 이후 커밋에 존재)
git clone https://github.com/silverbjin/Pysical_AI_ROS2.git ch16-dev
cd ch16-dev
git checkout --detach 76d4a066ddca6b94f30e6dcf7f7505b2ae627471
# 온라인/격리 CI용 의존성: 사용자 환경 apt 설치는 별도 승인 후
source /opt/ros/jazzy/setup.bash
```

필요 의존성은 [G05 CI 빌드 스크립트](scripts/g05_ci.sh) 및 [G02 CI 스크립트](scripts/g02_ci.sh)에 명시되어 있습니다. 스크립트 전체는 /repo·/evidence 마운트가 있는 CI 컨테이너 전용이며 호스트에서 그대로 실행하지 않습니다. 설치된 colcon, ROS 의존성, numpy/matplotlib 사용이 전제입니다. 아래는 기존 workspace를 수정하지 않는 개발용 수동 빌드입니다.

```bash
REPO="$PWD"
WS="$(mktemp -d)"
mkdir "$WS/upstream" "$WS/ch16"
cd "$WS/upstream"
colcon build --base-paths "$REPO/Ch15/ros2_ws/src" --packages-select ch15_interfaces ch15_adapters ch15_safety ch15_mission
source install/setup.bash
cd "$WS/ch16"
colcon build --base-paths "$REPO/Ch16/ros2_ws/src" --packages-select ch16_validation ch16_metrics ch16_fault_injection
source install/setup.bash
ros2 launch ch16_validation integrated_mission_v2.launch.py --show-args
cd "$REPO"
# 명시적 격리 Mock 전용; 150~152 도메인에 다른 세션이 없어야 함
export CH16_ISOLATED_DDS=1 CH16_SOURCE_SHA="$(git rev-parse HEAD)"
export CH15_SOURCE_SHA=adce72ae049598324c49b94bbb8327b1895226c8
python3 Ch16/python/auto_stress_test.py --count 3 --seed 42 --out "$WS/stress"
# 실제 표준 10회 기존 자료 분석: 새 미션 반복 불필요
python3 Ch16/python/analyze_performance.py Ch16/evidence/g03/attempts.csv "$WS/analysis"
```

호스트에서 위 조합의 최종 WSL2 검수는 NOT_RUN. CI에서 동일 패키지·실행기·분석기를 각각 검수했습니다. 사용자 배포 전 G09의 clean build 및 원샷 인수를 따릅니다. 기존 Ch15의 설명은 [LAB 15.3](../Ch15/docs/LAB_15_3_GUIDE_KO.md) 참고.

## Architecture
[Mock 시스템 Mermaid](docs/system_architecture.mmd) · [독립 물리 그래프](docs/physical_architecture.mmd) · [Mock ICD](docs/ICD_KO.md) · [물리 ICD](docs/PHYSICAL_ICD_KO.md) · [TF 관측](docs/TF_TREE_KO.md). 실습 16.4는 [문서화 가이드](docs/LAB_16_4_GUIDE_KO.md)를 사용합니다. Mock 제어 명령은 Arbiter 단독으로 /cmd_vel에 전달하며, 관측자는 명령을 발행하지 않습니다.

## Validation & Evidence
[인수 원장](docs/CH16_ACCEPTANCE_LEDGER.md) · [G05 결과](evidence/g05_v3_receipt.json) · [S04 결과](evidence/g05_v2_relay_receipt.json) · [표준 10회 원장](evidence/g03/attempts.csv) · [물리 센서 실험](evidence/g04_receipt.json). Run ID / Scenario / Profile / Seed / PIN / scope / artifact SHA256을 함께 보존합니다. 원본 실패와 정제 영수증을 구분합니다. 실제 데모 GUI와 최종 릴리스 태그는 G09 이후입니다.

## Known Issues / Troubleshooting
[실패 분석 및 정오표](docs/KNOWN_ISSUES_KO.md). 전체 물리 Pick–Return–Place 및 물리 F01 BLOCKED; WSLg/PlotJuggler 및 새 Owner NOT_RUN. 시간 계통 및 Remote QA 추가 개발 동결. 환경 문제를 숨기기 위한 안전 제한 완화 금지.

## License / Asset Rights
[자산 권리 원장](docs/ASSET_RELEASE_REGISTER_KO.md) 확인. root LICENSE 미확인, 권리/출판 HOLD. 외부 모델·94개 native 자산·원본 MCAP·Owner 로그의 재배포 금지. 신규 코드 버전 0.1.0은 개발용 패키지 버전이며 출판 릴리스가 아닙니다. [변경 이력](CHANGELOG.md).

G07 개발판: [16.5 Debug Overlay 및 OBS 실습](docs/LAB_16_5_GUIDE_KO.md). 실제 카메라와 synthetic status fixture 분리, scoped L0/L1/L2 PASS ([receipt](evidence/g07_v2_receipt.json)). Owner GUI NOT_RUN.

G08: [Q1–Q12 해설](docs/EXERCISE_GUIDE_KO.md), [STAR 발표 10장](portfolio/PRESENTATION_OUTLINE_KO.md), [RCA](portfolio/RCA_TEMPLATE_KO.md), [기술 부채](TODO_List.md). G08 scoped L0 PASS ([receipt](evidence/g08_receipt.json)); Owner 승인 전 배포 HOLD.
