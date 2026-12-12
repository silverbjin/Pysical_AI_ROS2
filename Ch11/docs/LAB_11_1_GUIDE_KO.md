# LAB 11.1 — 위치 추정·추측 항법

[장 목차](../README.md) · [전체 목차](../../README.md)

> 저장소 위치와 실습별 환경을 먼저 확인합니다. 아래의 실행 명령과 정상 결과 및 제한 사항을 함께 읽습니다.

## 1. 목표와 핵심 개념
교육용 명령 적분과 운영용 Gazebo 모델 관측 경로가 분리되어 있다. 교육용 명령 적분은 BookQA WSL2 실제 ROS 검수에서 범위 한정 통과했다. Gazebo 관측·SLAM 및 물리 안전정지는 별도 판정한다.

데이터 흐름: 교육 데모: /demo/cmd_vel (Twist) → command_odometry_demo → /demo/odom (Odometry). 실제 시뮬레이션 추정: /simulation/odom → sim_odometry → /odom/raw → EKF → /odom. TF는 EKF가 odom → base_footprint 단독 발행.

## 2. 시작 전 점검
Ubuntu 24.04 / ROS 2 Jazzy / Gazebo Harmonic / WSL2 기준. Conda·venv·Ch07~Ch10 다른 장의 overlay를 해제하고 새 터미널을 연다. 저장소가 ~/physical_ai_ros2 이외의 경로라면 변경한다.

~~~bash
cd ~/physical_ai_ros2
source /opt/ros/jazzy/setup.bash
cd Ch11/ros2_ws
rosdep install --from-paths src --ignore-src -r -y --rosdistro jazzy
colcon build --symlink-install --packages-up-to my_quadruped_bot
source install/setup.bash
ros2 pkg prefix my_quadruped_bot
~~~

각 터미널에 Jazzy 및 Ch11 install/setup.bash를 source한다. 동일 시스템에서 다른 장의 Gazebo를 실행할 경우 ROS_DOMAIN_ID와 GZ_PARTITION도 분리한다.

## 3. 따라 하기
~~~bash
# 터미널 A: 시뮬레이터 없는 교육용 적분 노드
ros2 run my_quadruped_bot command_odometry_demo --ros-args -p use_sim_time:=false
# 터미널 B: 10 Hz 명령, 몇 초 후 Ctrl+C
ros2 topic pub -r 10 /demo/cmd_vel geometry_msgs/msg/Twist '{linear: {x: 0.2}, angular: {z: 0.0}}'
# 터미널 C: 적분 결과 확인
ros2 topic echo /demo/odom
~~~

## 4. 기대 결과 및 판정
정상 시 /demo/odom의 x 값이 명령 입력 동안 증가하고, 마지막 명령 이후 0.2초를 초과하면 약 30Hz 타이머의 다음 계산에서 보고 속도가 0으로 바뀐다. slip_factor=0.9는 교육용 고정 계수이며 실측 슬립 보정이 아니다. 이 노드는 /demo/cmd_vel만 구독하고 TF를 발행하지 않는다. 적분 거리 = 실제 로봇 주행 거리라는 뜻은 아니다. 별도 실험에서는 SLAM_simulation.launch.py를 단독 실행하여 /simulation/odom과 /odom/raw를 비교한다.

## 5. 오류 진단
토픽이 없으면 ros2 pkg executables my_quadruped_bot와 ros2 node info를 확인한다. 프레임/시간 문제가 있다면 다른 장의 install overlay, /clock, TF 발행자 수를 검사한다.

## 6. 자동 검사
아래 명령은 저장소 루트에서 실행한다. 단위 테스트가 성공해도 ROS 토픽, GPU LiDAR, 실제 물리 응답 검증은 별도이다.

~~~bash
cd ~/physical_ai_ros2
python3 -m unittest discover -s Ch11/tests -p test_localization_contract.py -v
~~~

## 7. 응용 과제
직진 및 회전 명령을 각 5초씩 적용하여 모델 예상 x/y/yaw와 실제 데모 출력을 비교하고, 시간 경과와 slip_factor가 측정 가능한 지표인지 토론한다.

## 8. 제출물과 한계
- [ ] Ch11 패키지 prefix 및 빌드 로그
- [ ] 핵심 토픽 타입·시각·메시지/그래프 캡처
- [ ] 정상 조건과 오류 조건의 관찰 메모
- [ ] 미검증 항목과 재실행 환경 표기

상세 구현 가이드 [CH11_LOCALIZATION_FIX_REPORT_KO.md](CH11_LOCALIZATION_FIX_REPORT_KO.md) · [절별 코드 리뷰](SECTION_11_1_REPORT_KO.md).

R06 기존 BookQA WSL2 실제 결과: 119개 odom, x 초기 0m, 최종 0.534590m, 마지막 publish 후 최초 보고속도 0 관측 0.230425초, 노드 RC0 및 소유 프로세스/graph 정리. 이는 명령 적분 데모의 범위 한정 실측이며 Gazebo 실제 이동거리 또는 0.2초 물리 정지 보증이 아니다. R10 실제 물리 정지 관측과 R11 복구 증거는 별도이며 통합 안전·수동 GUI·vendor RED 판정은 미완료다. R12에서 이 데모를 재실행하지 않았다.

## 종료 및 복구

해당 절에서 안내한 종료 절차를 우선합니다. 실습에서 직접 실행한 프로세스만 종료하고, 다른 장 또는 실물 로봇과 연결하지 않습니다. 별도 가상환경을 활성화했다면 종료 후 해제합니다.

## 다음 학습

[다음 실습](LAB_11_2_GUIDE_KO.md) · [장 목차](../README.md)
