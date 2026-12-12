# 9장. 4족 보행 로봇 모델링

12관절 Xacro 모델, 관성·충돌, Gazebo 브리지, 기립과 단일 다리 제어를 확인합니다.

[전체 목차](../README.md)

## 실습 목표

12관절 Xacro 모델, 관성·충돌, Gazebo 브리지, 기립과 단일 다리 제어를 확인합니다.

## 선행 학습

Ch03~Ch05의 모델링·좌표·관절 제어.

## 공통 환경 및 준비

Ubuntu 24.04/Jazzy/Harmonic. Ch09/ros2_ws의 my_quadruped_bot만 source하고 실제 package prefix를 확인합니다.

각 절에서 사용하는 실제 패키지·빌드·실행 명령을 해당 가이드에서 확인합니다. 아래 공통 준비 후에는 다른 장의 overlay를 함께 source하지 않습니다.

```bash
source /opt/ros/jazzy/setup.bash
cd ~/physical_ai_ros2/Ch09/ros2_ws
rosdep install --from-paths src --ignore-src -r -y --rosdistro jazzy
colcon build --symlink-install --packages-select my_quadruped_bot
source install/setup.bash
ros2 pkg prefix my_quadruped_bot
```

## 실습 목록

| 실습 | 주제 | 실습 구분 |
|---|---|---|
| [9.1](docs/LAB_9_1_GUIDE_KO.md) | 4족 로봇 12자유도와 링크 구조 | 절별 기본 범위 |
| [9.2](docs/LAB_9_2_GUIDE_KO.md) | Xacro 매크로와 4개 다리 자동 생성 | 절별 기본 범위 |
| [9.3](docs/LAB_9_3_GUIDE_KO.md) | 관성 텐서·질량 중심·충돌 형상 | 절별 기본 범위 |
| [9.4](docs/LAB_9_4_GUIDE_KO.md) | Gazebo Harmonic 플러그인과 ROS–Gz 브리지 | 절별 기본 범위 |
| [9.5](docs/LAB_9_5_GUIDE_KO.md) | 시뮬레이션 론치·스폰·TF 검증 | 절별 기본 범위 |
| [9.6](docs/LAB_9_6_GUIDE_KO.md) | 기립 노드와 P·I·D 위치 제어 튜닝 | 절별 기본 범위 |
| [9.7](docs/LAB_9_7_GUIDE_KO.md) | 단일 다리 사인파 제어·제어권 충돌 | 절별 기본 범위 |
| [9.8](docs/LAB_9_8_GUIDE_KO.md) | ROS 2 시뮬레이션 시각과 관절 TF의 실제 검수 | 절별 기본 범위 |

## 완료 확인·종료·문제 해결

12개 관절의 실측 초기값, 단일 명령 소유권, 기립과 단일 다리의 범위를 확인합니다. Ch10 보행 성공과 동일하게 취급하지 않습니다.

[정오표](../BOOK_ERRATA_KO.md) · [라이선스](../LICENSE_POLICY_KO.md)

## 다음 학습

[이전 장](../Ch08/README.md) · [다음 장](../Ch10/README.md) · [전체 목차](../README.md)
