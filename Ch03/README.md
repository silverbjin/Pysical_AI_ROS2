# 3장. 로봇 모델링과 시뮬레이션 환경

URDF, Xacro, Gazebo 월드, 브리지, 관절 제어와 텔레오퍼레이션을 연결합니다.

[전체 목차](../README.md)

## 실습 목표

URDF, Xacro, Gazebo 월드, 브리지, 관절 제어와 텔레오퍼레이션을 연결합니다.

## 선행 학습

Ch01~Ch02의 ROS 2 노드·Topic·Launch.

## 공통 환경 및 준비

Ubuntu 24.04/Jazzy/Gazebo Harmonic. Ch03/ros2_ws의 my_robot_description을 사용합니다. GUI는 WSLg 또는 Ubuntu 데스크톱에서 별도 확인합니다.

각 절에서 사용하는 실제 패키지·빌드·실행 명령을 해당 가이드에서 확인합니다. 아래 공통 준비 후에는 다른 장의 overlay를 함께 source하지 않습니다.

```bash
cd ~/physical_ai_ros2/Ch03/ros2_ws
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install --packages-select my_robot_description
source install/setup.bash
ros2 pkg prefix my_robot_description
```

## 실습 목록

| 실습 | 주제 | 실습 구분 |
|---|---|---|
| [3.1](docs/LAB_3_1_GUIDE_KO.md) | URDF로 첫 강체와 관절 정의하기 | 절별 기본 범위 |
| [3.2](docs/LAB_3_2_GUIDE_KO.md) | 2-DOF 로봇 팔을 RViz에서 움직이기 | 절별 기본 범위 |
| [3.3](docs/LAB_3_3_GUIDE_KO.md) | Xacro로 2-DOF 팔을 재사용 가능한 설계로 바꾸기 | 절별 기본 범위 |
| [3.4](docs/LAB_3_4_GUIDE_KO.md) | Gazebo Harmonic 월드를 직접 실행하고 검증하기 | 절별 기본 범위 |
| [3.5](docs/LAB_3_5_GUIDE_KO.md) | 로봇 외형과 실제 충돌 범위 비교 | 절별 기본 범위 |
| [3.6](docs/LAB_3_6_GUIDE_KO.md) | ros_gz_bridge에서 시계·관절 토픽 연결 | 절별 기본 범위 |
| [3.7](docs/LAB_3_7_GUIDE_KO.md) | 한 번의 Launch로 Gazebo에 로봇 스폰 | 절별 기본 범위 |
| [3.8](docs/LAB_3_8_GUIDE_KO.md) | PID 위치제어로 Gazebo 2축 관절 움직이기 | 절별 기본 범위 |
| [3.9](docs/LAB_3_9_GUIDE_KO.md) | 키보드로 2축 로봇 팔 조작하기 | 절별 기본 범위 |

## 완료 확인·종료·문제 해결

시각 형상과 충돌 형상, /clock 및 joint state, 명령과 실제 관절 상태를 구분합니다. 각 실습의 시뮬레이터와 제어기를 정상 종료합니다.

[정오표](../BOOK_ERRATA_KO.md) · [라이선스](../LICENSE_POLICY_KO.md)

## 다음 학습

[이전 장](../Ch02/README.md) · [다음 장](../Ch04/README.md) · [전체 목차](../README.md)
