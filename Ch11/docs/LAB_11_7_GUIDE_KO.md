# LAB 11.7 — 자율 매핑·지도 저장 프로젝트

[장 목차](../README.md) · [전체 목차](../../README.md)

> 저장소 위치와 실습별 환경을 먼저 확인합니다. 아래의 실행 명령과 정상 결과 및 제한 사항을 함께 읽습니다.

## 1. 이번 절의 목표
통합 월드·준비 확인·시간 제한 탐사·정지 및 지도 저장 구조가 구현되어 있다. Nav2/frontier 기반 완전 탐사가 아니라 bounded reactive 탐사이며 지도 완성 보장은 없다.

실제 연결: mapping_total.launch.py: Gazebo maze_room + EKF + FSM + IMU + stabilizer + SLAM; start_explorer 기본 false. readiness 확인 후 autonomous_explorer가 /scan 및 /scan_stabilized·/map·TF를 감시하며 /cmd_vel 제어. 저장은 종료·운영자 요청·BLOCKED 시 시도되고 PGM/YAML 품질 검토는 별도.

## 2. 사전 준비
- Ubuntu 24.04, ROS 2 Jazzy, Gazebo Harmonic, WSL2 기준.
- Conda/venv, Ch07~Ch10 overlay를 해제하고 새 터미널을 열 것.
- 다음 예제의 저장소 위치가 다르면 ~/Pysical_AI_book을 실제 경로로 변경할 것.

~~~bash
cd ~/physical_ai_ros2
export BOOK_REPO="$(pwd)"    # 저장소 루트. 이후 cd Ch11/ros2_ws에서도 유지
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
# 방법 A: 초기에는 탐사 비활성 상태
ros2 launch my_quadruped_bot mapping_total.launch.py
# 다른 터미널: 센서·SLAM 준비 진단
ros2 lifecycle get /slam_toolbox
ros2 topic info /scan_stabilized -v
ros2 topic info /odom -v
ros2 run tf2_ros tf2_echo map base_footprint
# 방법 A가 실행 중인 상태에서 수동 지도 저장 (필수 경로)
# 별도 터미널에서 같은 ROS_DOMAIN_ID, Jazzy와 Ch11 overlay 사용
# 아래 '검수 판정 및 재현 명령의 실제 경계' 절의 공식 Nav2 CLI를 정상 저장 경로로 사용
mkdir -p "$HOME/Pysical_AI_maps"
MAP_PREFIX="$HOME/Pysical_AI_maps/section_11_7_$(date +%Y%m%d_%H%M%S)"
ros2 run nav2_map_server map_saver_cli -f "$MAP_PREFIX" --ros-args \
  -p save_map_timeout:=15.0 -p map_subscribe_transient_local:=true
test -s "$MAP_PREFIX.yaml" && test -s "$MAP_PREFIX.pgm"
~~~

프로세스는 각기 다른 터미널에서 실행한다. 방법 A의 지도 저장을 위해 방법 B를 실행할 필요는 없다. 시뮬레이션·EKF·SLAM을 중복 실행하지 않는다. 움직이는 데모는 정지 명령과 터미널 종료 방법을 미리 확보하고 안전한 시뮬레이션에서만 수행한다.

## 검수 판정 및 재현 명령의 실제 경계 (2026-11-14)

**원본 `/slam_toolbox/save_map` 서비스의 결과는 `255`로 FAIL**이며, 해당 경로를 교재의 정상 지도 저장 예제로 간주하지 않습니다(기존 검수 기록). 반대로 실제 통과한 경로는 **공식 Nav2 Map Saver CLI**입니다. 기존 검수 기록에서 실제 `/map`을 저장한 YAML·PGM과 138×137 셀, 비미확인 셀 1,500개를 확인했습니다. 이는 map 품질/loop closure, 전체 탐사나 GUI 합격을 의미하지 않습니다.

최종 헤드 증거 기존 검수 기록의 YAML SHA256은 `58089d42ea176340c80506158411c6a1cbd9ab6fddb9d87076822183aa877d94`, PGM SHA256은 `475efa95609f26bad9df07a77baf97f4174560c7da0e007ee303f73412888304`입니다. **이전 #43234487169의 YAML SHA를 최신 HEAD 증거에 혼용하지 않습니다.**

실제 검증됐던 CLI 옵션을 사용하는 **검증 기준 명령**은 다음과 같습니다. 먼저 Gazebo+SLAM이 실행 중이고 `/map` 발행을 확인해야 합니다. 별도 모니터링 터미널에서 Jazzy와 Ch11 overlay를 동일하게 source합니다.

~~~bash
# 별도 터미널에서는 이전 터미널의 BOOK_REPO 환경변수가 자동 전달되지 않음
export BOOK_REPO="${BOOK_REPO:-$HOME/Pysical_AI_book}"  # 실제 checkout 위치에 맞춰 변경
test -d "$BOOK_REPO/Ch11/ros2_ws"
source /opt/ros/jazzy/setup.bash
source "$BOOK_REPO/Ch11/ros2_ws/install/setup.bash"
ros2 topic info -v /map
mkdir -p "$HOME/Pysical_AI_maps"
MAP_PREFIX="$HOME/Pysical_AI_maps/book_map_$(date +%Y%m%d_%H%M%S)"
ros2 run nav2_map_server map_saver_cli -f "$MAP_PREFIX" --ros-args \
  -p save_map_timeout:=15.0 -p map_subscribe_transient_local:=true
test -s "$MAP_PREFIX.yaml" && test -s "$MAP_PREFIX.pgm"
~~~

기존 `Ch11/scripts/save_slam_map.sh`는 이름 중복을 거부하는 편의용 래퍼이고 자체 timeout은 **10초**입니다. R02 정상 수동 저장 경로는 위 공식 CLI로 통일하며, 래퍼와 자동 저장 서비스는 별도 미검수/실패 범위로 유지합니다. W06 실제 WSL2 R01에서도 CLI rc0, 68×68 지도, known cells 1,705, PGM 4,637 bytes를 확인했습니다(탐사 비활성). 이번 문서 변경 자체의 독자 명령 재실행 및 자동 탐사 검수는 아직 미실행입니다. 이 스크립트의 모든 경로를 새로 실측한 것은 아니므로, 위의 **15초 CLI 실측 PASS와 스크립트 자체 PASS를 혼동하지 않습니다**. 지도 정확도, 5분 자동 탐사 3회, 지도 재로딩 및 실제 Nav2 주행은 여전히 `NOT_RUN`입니다.

실습을 끝낼 때는 원본 `mapping_total.launch.py` 터미널에서 Ctrl+C로 종료하고, 토픽/TF/프로세스가 해제됐는지 확인합니다. 첫 번째 launch를 종료하지 않은 채 두 번째 launch를 중복 실행하면 안 됩니다.

## 선택 응용: 방법 B (시간 제한 자율 탐사)

필수 지도 저장(방법 A)을 마친 뒤 기존 launch를 정상 종료하고 잔류 및 실제 정지를 확인한 경우에만 별도로 시도한다. 두 launch를 동시에 실행하지 않는다. 새 터미널의 domain/partition을 일치시킨다.

~~~bash
ros2 launch my_quadruped_bot mapping_total.launch.py start_explorer:=true duration:=300.0 output_dir:="$HOME/Pysical_AI_maps"
# 별도 터미널
ros2 topic echo /exploration/status
~~~

2026-12-10 R07-R02 BookQA 실제 실행에서는 방법 A에서 197×197 지도, known 1,580셀, 공식 CLI RC0을 확인했다. Gazebo 종료 -15 RED가 남아 있으며 실제 안전 정지·후속 실습 복구 및 방법 B는 미검수다. 필수 공식 CLI 계약과 5분 탐사 응용 과제는 구분한다.

## 4. 관찰 항목
준비 완료 이전에는 /cmd_vel 탐사 명령이 나오지 않아야 한다. 탐사가 진행되면 전방 장애물에서 회전 및 정지 판단을 하고, 제한 시간이 지났거나 BLOCKED이면 명령이 0으로 돌아가야 한다. 지도는 partial일 수 있고 저장 파일의 실재·내용 검사까지 수행해야 한다.

## 5. 문제 해결
ready 상태가 되지 않으면 /clock, /odom 단독 publisher, map→base_footprint TF, /scan_stabilized 및 초기 기립을 순서대로 확인. 지도 저장 실패 시 nav2_map_server, 대상 폴더 쓰기 권한과 map_saver timeout 확인. 이동 장애는 /exploration/status의 이유를 추적하고 무작정 속도를 올리지 않는다.

## 6. 회귀 테스트
저장소 루트에서 실행한다. 테스트 PASS는 수치 로직/소스 계약에 한정된다.

~~~bash
cd ~/physical_ai_ros2
python3 -m unittest discover -s Ch11/tests -p test_autonomous_mapping.py -v
~~~

## 7. 응용 과제 및 수용 기준
5분 시뮬레이션 3회에서 BLOCKED 횟수·미지 격자 비율·지도 보존·로봇 위치와 장애물 접촉 여부를 기록한다. 알고리즘의 완전성/미검증 항목을 정직하게 기술한다.

체크: [ ] Ch11 prefix [ ] colcon 빌드 [ ] 타입/QoS/TF [ ] 정상 출력 [ ] 실패 입력 [ ] 로그·그래프·맵 [ ] 알고리즘 한계 설명.

## 8. 기존 구현 문서
[AUTONOMOUS_MAPPING_11_7_GUIDE_KO.md](AUTONOMOUS_MAPPING_11_7_GUIDE_KO.md) · [절별 코드 리뷰](SECTION_11_7_REPORT_KO.md).

**검증 범위 주의:** 이번 문서화 작업에서는 새 WSL2 Gazebo 통합 실행을 수행하지 않았다. 이전 evidence의 단위 테스트 통과와 실물/물리 시뮬레이션의 실측 결과를 구분한다.


## R17 실제 BookQA WSL2 검수 (2026-12-11)

기존 실행 소스와 동일한 빌드를 재사용하여 하나의 통합 mapping 세션에서 실제 Gazebo/RViz 창, 0.05m/s 명령에 따른 운동, 명시적 영속도와 명령 만료 후 정착, 공식 `map_saver_cli` 저장, 동일 부팅 환경의 후속 ROS 실습을 확인했다. 지도 197×197셀(0.05m/cell), 알려진 셀 1580개, PGM 38824 bytes, 저장 RC0. 정착 관찰 구간에서 최대 속도는 명시적 영속도 0.000384151m/s, 명령 만료 0.000140603m/s, 최대 변위 각각 0.108372mm, 0.078265mm였다. 관찰 길이 1.972s/1.938s는 정지까지의 시간이 아니다. 0.5s watchdog은 명령 만료 기준이지 물리 정지 시간 보증이 아니다. 제품 ROS 노드 종료 로그 및 잔류 그룹/ROS Graph/Gazebo transport 복구, 후속 `command_odometry_demo` 실행과 동일 boot ID를 확인했다. 원본 Gazebo vendor SIGTERM(-15)과 RViz GLSL link 오류를 보존하며, 실제 지도 화면의 사람에 의한 시각 검수는 미수행이다. 따라서 지도 저장·정착·복구 범위의 실측 성공이며 전체 GUI/종료/최종 인수 PASS가 아니다.

## 종료 및 복구

해당 절에서 안내한 종료 절차를 우선합니다. 실습에서 직접 실행한 프로세스만 종료하고, 다른 장 또는 실물 로봇과 연결하지 않습니다. 별도 가상환경을 활성화했다면 종료 후 해제합니다.

## 다음 학습

[이전 실습](LAB_11_6_GUIDE_KO.md) · [다음 장](../../Ch12/README.md) · [장 목차](../README.md)
