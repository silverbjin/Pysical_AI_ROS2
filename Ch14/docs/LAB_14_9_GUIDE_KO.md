# LAB 14.9 — CPU headless 통합 확인
목표: 모델 변환, ROS 실행, 물리 피드백, 배포 환경의 성공 범위를 구분하고 자기 PC에서 재현한다. A(인지)와 B(강화학습 제어)는 독립 프로젝트이며 연결된 자율조작 제품이 아니다.
```mermaid
flowchart LR
 P[정확한 source SHA] --> D[환경 doctor]
 D --> B[깨끗한 CPU 설치/빌드]
 B --> A[선택 A: Gazebo RGB-D]
 B --> R[선택 B: 동일 G07 actor]
 R --> M[MuJoCo / Gazebo]
 A --> E[실제 evidence]
 M --> E
 E --> O[Owner review / PASS or HOLD]
```
## 사전 조건
WSL2 Ubuntu24.04 x86_64, Python3.12, Docker Engine 또는 Docker Desktop WSL integration 한 가지, Linux 파일시스템, 충분한 공간, 네트워크/권리 확인. Docker headless 인수 후보이며 WSLg GUI·native ROS 설치 검증은 별도다. 선택 GPU/TensorRT는 미실행, 14-5 구현 없음. 실제 HW 금지. 원래 14.9 체크리스트의 비상정지 시 토크0은 실물 HW 검수이며 이 도서의 위치 hold 검수로 대체하거나 PASS 표시하지 않는다.
## 실행 방법
기존 개발 저장소의 고정 다운로드 명령은 현재 독자 배포 형상에 그대로 적용하지 않는다. 아래는 기존 `verify_ch14.sh`의 명시적 SHA·clean checkout 검사 계약을 이용하는 독자 후보 경로이다. 최종 배포 SHA와 실행 의존성 검수가 완료되기 전에는 실행 가능 판정하지 않는다. 배포 후 승인된 SHA와 현재 HEAD가 일치하는 깨끗한 독자 checkout에서만 실행한다.

```bash
cd "$HOME/physical_ai_ros2"
: "${CH14_READER_RELEASE_SHA:?승인된 독자 배포 SHA 필요}"
test "$(git rev-parse HEAD)" = "$CH14_READER_RELEASE_SHA" && \
  bash Ch14/scripts/verify_ch14.sh --source-sha "$CH14_READER_RELEASE_SHA" --profile cpu --headless --check build
```
SHA 불일치 또는 dirty checkout이면 실행하지 않는다. 기존 원격 bootstrap은 독자 배포 대상과 고정 SHA 검수가 완료될 때까지 사용하지 않는다. build는 6개 package clean install-space 검수이며 실제 센서 실행을 의미하지 않는다. 실제 A는 --check perception --acknowledge-assets (AGPL과 3D asset 사용 조건 확인 후); B는 --check mujoco 또는 gazebo --reuse /absolute/original-G07.zip --enable-sim-control. all은 세 실제 경로와 build를 각각 1회 순차 수행하며 두 승인 옵션과 원본 ZIP 필수. --gui는 지원하지 않으며 조용히 headless로 변경하지 않는다. --check build는 CPU install-only. 14.1~14.8의 개별 manual command는 기존 가이드의 범위를 참조한다. run_lab.sh 14.n --guide는 가이드 조회, 실행 성공이 아님. 자동 실행은 14.4, 14.8, 14.9에 한정.
## 증거·판정
G07 원본 artifact 15090667475 ZIP SHA256 c8defc1a154c3d0ec92ddd3a7fbd70f8d3b012dc21d375acde9f5c5f9be9641d. Actions 보존 기간 30일: 원본은 허용된 로컬 저장소에 보관. 만료/해시 오류 시 BLOCKED; 재학습 없음. 출력 evidence.tar.gz와 .sha256을 제출한다. 0은 요청한 경로만 성공, 2는 BLOCKED, 130 취소, 기타 실패. owner-result의 WSL2_OWNER_REVIEW_REQUIRED는 사용자 L3 자동 PASS가 아니다. 소스/스크립트 SHA, 실제 로그, 결과, 해시를 검토한 뒤 승인한다. GUI 품질은 별도 기록. 
## 학습 과제
1. G01 원본과 변환 모델이 같은 오검출을 내는 이유를 설명한다.
2. 20ms 제어 주기와 추론 P95·max를 구분하고 Gazebo의 headerless Float64 수신 비교 한계를 설명한다.
3. 모델 미확보·잘못된 SHA·비활성 제어에서 어떤 단계가 중단되는지 확인한다.
4. G05 heartbeat와 ROS age, G06 replay와 실제 가상 센서, G08 smoke policy와 보행 품질을 비교한다.
## 인수 범위
현재 G09 OWNER_L3_SCOPED_PASS (Linux 독립 4경로 및 WSL2 실제 --check all 성공). 전체 권리/의미 탐지/일반 종료/최종 원고 QA 조건은 원장에 따릅니다. 소스 main 통합 승인과 전체 출판/외부 자산 재배포 승인은 구분합니다.

## 기존 검수 범위
기존 고정 소스에서 headless Docker 네 경로 및 WSL2 사용자 L3 범위 한정 검수가 이루어졌다(82/82 해시, 4/4 경로). 독자 후보의 새로운 실행 성공은 아니다. GUI·실물·GPU 및 전체 자율조작은 별도 범위이다.


> 자산 취득: [독자 취득 가이드](READER_ASSET_ACQUISITION_KO.md)를 우선한다. 정확한 G07 원본 및 승인된 영구 취득 경로가 없으면 중단. Ch12 신규 smoke는 G07 대체물이 아니다.
