# 10장. 보행 패턴 생성 및 제어

보행 위상, 발끝 궤적, URDF 기반 IK/FK 및 통합 저속 보행을 연결합니다.

[전체 목차](../README.md)

## 실습 목표

보행 위상, 발끝 궤적, URDF 기반 IK/FK 및 통합 저속 보행을 연결합니다.

## 선행 학습

Ch09의 12관절 모델·기립·제어.

## 공통 환경 및 준비

Ubuntu 24.04/Jazzy/Harmonic. Ch10/ros2_ws 전용 overlay. 실제 URDF 관절 원점·길이와 검수된 IK를 사용합니다.

각 절에서 사용하는 실제 패키지·빌드·실행 명령을 해당 가이드에서 확인합니다. 아래 공통 준비 후에는 다른 장의 overlay를 함께 source하지 않습니다.

```bash
source /opt/ros/jazzy/setup.bash
cd ~/physical_ai_ros2/Ch10/ros2_ws
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
ros2 pkg prefix my_quadruped_bot
```

## 실습 목록

| 실습 | 주제 | 실습 구분 |
|---|---|---|
| [10.1](docs/LAB_10_1_GUIDE_KO.md) | 보행 제어 개요와 노드 구조 | 절별 기본 범위 |
| [10.2](docs/LAB_10_2_GUIDE_KO.md) | 보행 계획기: 위상과 듀티 팩터 | 절별 기본 범위 |
| [10.3](docs/LAB_10_3_GUIDE_KO.md) | 발끝 궤적과 착지점 생성 | 절별 기본 범위 |
| [10.4](docs/LAB_10_4_GUIDE_KO.md) | 다리 역운동학 및 FK 교차 검증 | 절별 기본 범위 |
| [10.5](docs/LAB_10_5_GUIDE_KO.md) | 트롯 보행과 FSM 통합 | 기본·심화 구분 확인 |
| [10.6](docs/LAB_10_6_GUIDE_KO.md) | 페이싱·바운딩·크롤 및 전이 | 기본·심화 구분 확인 |
| [10.7](docs/LAB_10_7_GUIDE_KO.md) | ROS 2 통합 제어 노드 | 절별 기본 범위 |
| [10.8](docs/LAB_10_8_GUIDE_KO.md) | Gazebo 보행·안정성 통합 검증 | 기본·심화 구분 확인 |

## 완료 확인·종료·문제 해결

기존 L4 검수는 범위 한정 결과입니다. 도달 불가 IK 처리, 단일 제어권, 명령 만료 및 안전 정지를 유지합니다. 고속·외란·실물·모든 보행 유형의 성공은 보장하지 않습니다.

[정오표](../BOOK_ERRATA_KO.md) · [라이선스](../LICENSE_POLICY_KO.md)

## 다음 학습

[이전 장](../Ch09/README.md) · [다음 장](../Ch11/README.md) · [전체 목차](../README.md)
