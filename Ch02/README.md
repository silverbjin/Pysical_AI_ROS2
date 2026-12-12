# 2장. ROS 2 통신 시스템

노드·CLI·Topic·Service·Action·Launch·QoS를 순서대로 학습합니다.

[전체 목차](../README.md)

## 실습 목표

노드·CLI·Topic·Service·Action·Launch·QoS를 순서대로 학습합니다.

## 선행 학습

Ch01의 Jazzy 설치 및 패키지 생성 실습.

## 공통 환경 및 준비

Ubuntu 24.04/Jazzy. Ch02/ros2_ws 전용 overlay, turtlesim과 필요 시 rqt_graph. 2.1 및 2.5의 패키지와 의존성 준비를 먼저 확인합니다.

각 절에서 사용하는 실제 패키지·빌드·실행 명령을 해당 가이드에서 확인합니다. 아래 공통 준비 후에는 다른 장의 overlay를 함께 source하지 않습니다.

```bash
cd ~/physical_ai_ros2/Ch02/ros2_ws
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
ros2 pkg prefix my_robot_system
ros2 pkg prefix my_robot_interfaces
```

## 실습 목록

| 실습 | 주제 | 실습 구분 |
|---|---|---|
| [2.1](docs/LAB_2_1_GUIDE_KO.md) | 첫 클래스 기반 ROS 2 노드 실습 | 절별 기본 범위 |
| [2.2](docs/LAB_2_2_GUIDE_KO.md) | turtlesim을 CLI로 관찰하고 진단하기 | 절별 기본 범위 |
| [2.3](docs/LAB_2_3_GUIDE_KO.md) | Topic 통신: 속도 발행과 위치 구독 | 절별 기본 범위 |
| [2.4](docs/LAB_2_4_GUIDE_KO.md) | 요청/응답 서비스와 예외 경로 | 절별 기본 범위 |
| [2.5](docs/LAB_2_5_GUIDE_KO.md) | 메시지·서비스·액션 인터페이스 생성하기 | 절별 기본 범위 |
| [2.6](docs/LAB_2_6_GUIDE_KO.md) | Action 목표·피드백·취소 실습 | 절별 기본 범위 |
| [2.7](docs/LAB_2_7_GUIDE_KO.md) | ROS 2 Launch·파라미터·리매핑 실험 | 절별 기본 범위 |
| [2.8](docs/LAB_2_8_GUIDE_KO.md) | QoS 호환성: '보내는데 왜 안 받지?' | 절별 기본 범위 |

## 완료 확인·종료·문제 해결

서비스 응답, 액션의 수락·취소·종료, QoS 호환성을 각각 관찰합니다. ROS 그래프에 다른 장의 노드를 혼용하지 않습니다.

[정오표](../BOOK_ERRATA_KO.md) · [라이선스](../LICENSE_POLICY_KO.md)

## 다음 학습

[이전 장](../Ch01/README.md) · [다음 장](../Ch03/README.md) · [전체 목차](../README.md)
