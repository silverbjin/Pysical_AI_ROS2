# LAB 7.7 — 인식 기반 조작 파이프라인 설계와 계획 검증 (Basic)

[장 목차](../README.md) · [전체 목차](../../README.md)

> 저장소 위치와 실습별 환경을 먼저 확인합니다. 아래의 실행 명령과 정상 결과 및 제한 사항을 함께 읽습니다.

> 2026-12-11 저자 지시: 검증된 기능 중심으로 기존 7.7절 변경. Ubuntu 24.04 / ROS 2 Jazzy / Gazebo Harmonic, 시뮬레이션 전용. **전체 자동 파지·운반·배치는 심화 프로젝트이며 BLOCKED 이력 보존.** 출판사 교정 반영 및 W10 최종 인수는 별도. 기존 [Full Mission 가이드](archive/LAB_7_7_PRE_BASIC_FULL_MISSION_KO.md)는 역사적 기록이다.

## 1. 학습 목표
실제 RGB-D → 픽셀/Depth/CameraInfo → 촬영 시각 TF → base_link(m) → G01 목표 수용 → MoveIt 계획을 이해한다. 원통 표면점과 물체 중심, 손목 및 TCP의 차이를 구별한다. 각 계획은 독립 plan_only 요청이며 실행 가능한 연속 궤적을 보장하지 않는다. 그리퍼 액션은 **별도의 물체 없는 시뮬레이터**에서 실행한다.

```mermaid
flowchart LR
 A[RGB-D] --> B[검출과 3D 변환]
 B --> C[유효 목표 G01]
 C --> D[3개 MoveIt 계획 후보]
 D --> E[계획 결과 기록]
 C -->|invalid 또는 stale| F[목표 거부]
 E --> G[Basic 종료: motor Goal 0]
```

## 2. 설치 (독립 복제본)

독자용 저장소 출고 전에는 개발 브랜치 검수용이며 승인되지 않은 공개 경로를 안내하지 않는다. 현재 검수용 clone에서 새 터미널을 열고 ROS Jazzy 및 Gazebo Harmonic, rosdep, colcon을 준비한다. Ch06 설명 패키지만 소스로 함께 빌드한다. 다른 장 overlay를 source하지 않는다.

~~~bash
source /opt/ros/jazzy/setup.bash
cd Ch07/ros2_ws
rosdep install --from-paths src ../../Ch06/ros2_ws/src/my_robot_description --ignore-src -y --rosdistro jazzy --skip-keys warehouse_ros_mongo
cd ../..
python3 -m unittest discover -s ci/tests -p test_ch07_77_e2_sensor_moveit_contract.py -v
~~~

warehouse_ros_mongo는 선택 DB 기능 전용이며 다른 필수 의존성 누락은 해결해야 한다. L0 테스트는 실제 ROS/Gazebo 실행 증거가 아니다.

## 3. Basic A — 실제 RGB-D → MoveIt plan_only

~~~bash
# 리포지토리 루트, 다른 실습 종료 후 새 터미널
# 78이 이미 사용 중이면 별도 미사용 domain 지정
OUT="$HOME/ch07-basic-plan-$(date +%Y%m%d-%H%M%S)"
CH07_READER_DOMAIN=78 bash ci/ch07_77_reader_plan_once.sh "$OUT"
~~~

실행기는 새로운 output/build/install, 실제 OGRE2 headless 시험 월드(24mm red cylinder), 동일 expanded Gazebo URDF, 실제 G01과 MoveGroup을 사용한다. 테스트 전용 fixture이며 일반 파지 보정이 아니다. 다른 노드에서 모터 Goal을 보내지 않는다. 모드는 observe 또는 plan_only만 가능하며 기본 observe, 실행 모드에서는 plan_only=True. 실물 로봇 연결 금지.

### 결과 확인

~~~bash
python3 -m json.tool "$OUT/e2_moveit_plan_receipt.json"
python3 -m json.tool "$OUT/result.json"
cat "$OUT/graph-after.txt"
~~~

합격 조건: 실제 sensor timestamp/xyz → G01 → 세 계획 후보 인과 일치, MoveGroup SUCCESS 및 계획 points >0, 팔·그리퍼 motor Goal 0, 안전 차단, 소유 프로세스 및 그래프 회수. 시뮬레이터의 실제 GUI 관찰을 주장하지 않는다. 초기 CI #43914056590의 E2 scoped PASS를 계승하며, 현재 독자 실행기의 새 환경 검수 결과는 W10 원장을 참조한다.

## 4. Basic B — 독립 그리퍼 동작
Basic A를 종료하고 [7.6절 가이드](LAB_7_6_GUIDE_KO.md)의 새 세션에서 실제 두 손가락 open(0.005m)/close(0.020m), Action 결과 및 joint feedback을 확인한다. 기존 R12 실제 WSL2 job_c5744450a8d1의 범위 한정 PASS를 재사용한다. 이 실습은 물체를 잡거나 운반하지 않는다.

## 5. 심화 프로젝트 — 자동 집기·운반·배치
설계 상태 머신 IDLE→DETECT→PLAN→APPROACH→GRASP→VERIFY_GRASP→LIFT→PLACE→VERIFY_PLACE→DONE/RECOVERY를 설명한다. Basic 구현은 PLAN에서 종료한다. 심화는 별도의 안전한 구현 과제이며 동작 명령 실행 체크리스트가 아니다. 원본의 상태 머신, trajectory 실행, 접촉·lift·hold·place 검증은 미완성이다.

### 실패 분석
기존 수직 파지 후보 손목 거리 1.601125m > 1.5m; 배치 손목 요구 2.451307rad > 1.5708rad. C17/C18/C19 금지 wrist–rod 접촉 648/620/535건. 측면 배치 공간 부족 약 5.66mm. 이 특정 후보의 실패이며 모든 파지가 불가능하다는 증거가 아니다. [기술 실패 분석](../../ci/docs/CH07_77_STEP1_SINGLE_OVERHEAD_MVP_DISPOSITION_20261117_KO.md). URDF 한계 완화, 물체 순간 이동, 강제 attach, 충돌 무시는 금지한다.

## 6. 제출물 및 판정
실제 센서/목표/계획 결과 JSON, 명령과 소스 SHA, 7.6 개별 동작 결과와 종료 기록. plan_only SUCCESS와 실제 물체 파지를 구분한다. 기존 Full Mission BLOCKED 및 과거 FAIL/RED/NOT_RUN을 보존한다. Basic 인수는 기존 E2 및 새 독자 실행기 검수와 W10 승인으로 별도 판정한다.


## W10 R21 실제 독자 Basic 검수
BookQA WSL2, source `9c3f0279efed0f501ee2ebc59ed3b311ed09cad9`, SentinelX `job_c39bc2585c1b`, RC0 67.8s. 7/7 unit tests, 3 packages build, 실제 RGB-D/G01→MoveGroup plan_only 3/3 (57/57/58 points), motor goals 0, Gazebo 자연 exit0, graph empty, 10/10 host hash. R12 별도 그리퍼 실제 동작 증거 재사용. 세 계획은 독립 후보이며 물리 Full Mission 성공이 아니다. 최초 staging 실패 job_d7fa8d95cfed RC127 보존.

## 종료 및 복구

해당 절에서 안내한 종료 절차를 우선합니다. 실습에서 직접 실행한 프로세스만 종료하고, 다른 장 또는 실물 로봇과 연결하지 않습니다. 별도 가상환경을 활성화했다면 종료 후 해제합니다.

## 다음 학습

[이전 실습](LAB_7_6_GUIDE_KO.md) · [다음 장](../../Ch08/README.md) · [장 목차](../README.md)
