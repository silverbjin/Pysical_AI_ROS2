# LAB 11.5 — SLAM Toolbox 2D 지도 생성

[장 목차](../README.md) · [전체 목차](../../README.md)

> 저장소 위치와 실습별 환경을 먼저 확인합니다. 아래의 실행 명령과 정상 결과 및 제한 사항을 함께 읽습니다.

## 1. 이번 절의 목표
단일 TF 소유자, SLAM lifecycle 실행 파일 포함, 센서 정합성을 고려한 스캔 필터 경로가 존재한다. 통합 launch의 지도 생성·저장은 실제 BookQA WSL2에서 기능 범위로 확인했다. 아래 분리 launch의 전체 재실행, 수동 주행 및 loop closure 품질은 별도 검수 범위다.

실제 연결: 시뮬레이션+단일 EKF → /odom, odom→base_footprint 및 /scan. slam_scan_filter → /scan/slam → slam_toolbox (lifecycle activated) → /map + map→odom TF. 지도 저장은 nav2_map_server map_saver_cli 경로.

## 2. 사전 준비
- Ubuntu 24.04, ROS 2 Jazzy, Gazebo Harmonic, WSL2 기준.
- Conda/venv, Ch07~Ch10 overlay를 해제하고 새 터미널을 열 것.
- 다음 예제의 저장소 위치가 다르면 ~/Pysical_AI_book을 실제 경로로 변경할 것.

~~~bash
cd ~/physical_ai_ros2
source /opt/ros/jazzy/setup.bash
cd Ch11/ros2_ws
rosdep install --from-paths src --ignore-src -r -y --rosdistro jazzy
colcon build --symlink-install --packages-up-to my_quadruped_bot
source install/setup.bash
ros2 pkg prefix my_quadruped_bot
~~~

반드시 Ch11 install을 가리켜야 한다. 새 터미널마다 Jazzy 및 Ch11의 install/setup.bash를 source한다. 실험별 ROS_DOMAIN_ID 및 GZ_PARTITION으로 다른 장과 분리한다.

## 3. 실습 순서
~~~bash
# 터미널 A: 시뮬레이션+EKF (추가 localization 실행 금지)
ros2 launch my_quadruped_bot SLAM_simulation.launch.py start_rviz:=false
# 터미널 B: SLAM+지도 RViz (단일 인스턴스)
ros2 launch my_quadruped_bot slam.launch.py
# 터미널 C: lifecycle/토픽/TF
ros2 lifecycle get /slam_toolbox
ros2 topic info /scan/slam -v
ros2 topic echo /map --once
ros2 run tf2_ros tf2_echo map odom
# 터미널 D: 천천히 키보드 제어 (보행 중 충돌 관찰)
ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p speed:=0.05 -p turn:=0.15 -p stamped:=false
# 터미널 D의 teleop을 종료하고 다른 /cmd_vel publisher가 없는지 확인
ros2 topic info /cmd_vel -v
# 제어가 끝나면 명시적으로 영속도 명령을 발행하고 실제 정지를 관찰
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist '{linear: {x: 0.0}, angular: {z: 0.0}}'
# 터미널 C: 동일 domain/overlay에서 공식 Nav2 CLI로 지도 저장
mkdir -p "$HOME/Pysical_AI_maps"
MAP_PREFIX="$HOME/Pysical_AI_maps/section_11_5_$(date +%Y%m%d_%H%M%S)"
ros2 run nav2_map_server map_saver_cli -f "$MAP_PREFIX" --ros-args \
  -p save_map_timeout:=15.0 -p map_subscribe_transient_local:=true
test -s "$MAP_PREFIX.yaml" && test -s "$MAP_PREFIX.pgm"
~~~

프로세스는 각기 다른 터미널에서 실행한다. 시뮬레이션·EKF·SLAM을 중복 실행하지 않는다. 움직이는 데모는 정지 명령과 터미널 종료 방법을 미리 확보하고 안전한 시뮬레이션에서만 수행한다.

## 4. 관찰 항목
slam_toolbox 상태는 active, /map은 nav_msgs/OccupancyGrid, map→odom TF가 유효해야 한다. 저장 후 MAP_PREFIX에 대응하는 .pgm과 .yaml이 실제 생겼는지 확인한다. YAML의 image 경로가 PGM을 가리키는지 확인한다. 영속도 발행 자체는 물리 정지 증거가 아니므로 실제 자세·속도를 관찰한다. 벽/장애물 특징과 루프 재방문을 통한 정렬은 GUI 실험으로만 평가한다.

## 5. 문제 해결
맵이 비면 /scan와 /scan/slam의 주기/헤더/frame을 확인하고 /clock 및 robot tf tree를 재점검. RViz Map QoS는 reliable/transient local 여부 확인. 중복 SLAM 또는 EKF 프로세스 제거.

## 6. 회귀 테스트
저장소 루트에서 실행한다. 테스트 PASS는 수치 로직/소스 계약에 한정된다.

~~~bash
cd ~/physical_ai_ros2
python3 -m unittest discover -s Ch11/tests -p test_slam_mapping.py -v
~~~

## 7. 응용 과제 및 수용 기준
주행 전·후 /map 크기, 해상도, 탐사 영역 변화를 기록하고 저장 맵을 Gazebo 벽 배치와 겹쳐 직선성·중복 벽 여부를 평가한다.

체크: [ ] Ch11 prefix [ ] colcon 빌드 [ ] 타입/QoS/TF [ ] 정상 출력 [ ] 실패 입력 [ ] 로그·그래프·맵 [ ] 알고리즘 한계 설명.

## 8. 기존 구현 문서
[SLAM_MAPPING_11_5_GUIDE_KO.md](SLAM_MAPPING_11_5_GUIDE_KO.md) · [절별 코드 리뷰](SECTION_11_5_REPORT_KO.md).

**검증 범위 주의 (2026-12-10):** R07-R02 통합 launch(탐사 비활성)에서는 197×197 지도, known 1,580셀, 공식 CLI RC0을 확보했다. Gazebo 종료 -15 RED, 안전 정지·후속 실습 복구 및 이 분리 launch 경로의 전체 재검수는 미완료다. 기존 10초 편의 래퍼는 공식 CLI 검수와 구분한다. 이 문서 수정은 정적 정합성 개선이며 신규 실행 PASS가 아니다.

## R14 기존 안전·지도 증거의 정확한 범위

`command_timeout=0.5`는 명령 freshness의 wall-clock age 기준이며 제어 타이머에서 검사한다. 물리적 몸체가 0.5초 이내 정착한다는 뜻이나 독립 하드웨어 E-stop이 아니다. FSM은 이전 보행 주기를 마친 후 STAND로 전환할 수 있다. R10 관측에서 transition 관찰 창은 2.958초, 이후 zero/expiry 정착 관찰 창은 각각 1.972/2.006초였다. 이는 **정지까지 걸린 시간**이 아니라 관측 구간 길이다. 정착 구간 최대 속도 각각 0.000418/0.000419m/s, 변위 0.107/0.096mm이며 해당 실험 범위에 한정된다. 실제 분리 launch R10(137×137 지도, known 1502, active TF, 제품 RC0, same-boot 다음 ROS 데모 성공)은 정지 상태 증거이며, 수동 GUI·주행·지도 저장을 한 번에 입증한 것은 아니다. 독자는 안전한 시뮬레이션에서 실제 정착을 관찰하고 저장 파일·정상 제품 종료 및 후속 실습을 확인한다. Gazebo vendor RED 및 수동 미검수는 보존한다.

## 종료 및 복구

해당 절에서 안내한 종료 절차를 우선합니다. 실습에서 직접 실행한 프로세스만 종료하고, 다른 장 또는 실물 로봇과 연결하지 않습니다. 별도 가상환경을 활성화했다면 종료 후 해제합니다.

## 다음 학습

[이전 실습](LAB_11_4_GUIDE_KO.md) · [다음 실습](LAB_11_6_GUIDE_KO.md) · [장 목차](../README.md)
