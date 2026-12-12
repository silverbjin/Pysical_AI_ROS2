# 5장. 매니퓰레이션 기초

ros2_control과 Gazebo의 관절 제어를 구성하고 실제 JointState 및 RViz 표시를 비교합니다.

[전체 목차](../README.md)

## 실습 목표

ros2_control과 Gazebo의 관절 제어를 구성하고 실제 JointState 및 RViz 표시를 비교합니다.

## 선행 학습

Ch03~Ch04의 URDF, TF 및 시뮬레이션.

## 공통 환경 및 준비

Ubuntu 24.04/Jazzy/Harmonic. Ch05/ros2_ws의 manipulation_basics 패키지를 절별 가이드에 따라 준비합니다.

각 절에서 사용하는 실제 패키지·빌드·실행 명령을 해당 가이드에서 확인합니다. 아래 공통 준비 후에는 다른 장의 overlay를 함께 source하지 않습니다.

## 실습 목록

| 실습 | 주제 | 실습 구분 |
|---|---|---|
| [5.1](docs/LAB_5_1_GUIDE_KO.md) | 기초 제어 패키지 준비와 정적 매핑 | 절별 기본 범위 |
| [5.2](docs/LAB_5_2_GUIDE_KO.md) | Gazebo 소환과 컨트롤러 활성화 | 절별 기본 범위 |
| [5.3](docs/LAB_5_3_GUIDE_KO.md) | Python JointTrajectory 발행 | 절별 기본 범위 |
| [5.4](docs/LAB_5_4_GUIDE_KO.md) | JointState 실측·오차 검증 | 절별 기본 범위 |
| [5.5](docs/LAB_5_5_GUIDE_KO.md) | Gazebo와 RViz 상태 미러링 | 절별 기본 범위 |
| [5.6](docs/LAB_5_6_GUIDE_KO.md) | 사인파 Hello Robot 검증 프로젝트 | 절별 기본 범위 |

## 완료 확인·종료·문제 해결

제어기 active, 목표·실측 오차, 시작 자세 확인 및 정상 종료를 확인합니다. 실물 로봇에서 실행하지 않습니다.

[정오표](../BOOK_ERRATA_KO.md) · [라이선스](../LICENSE_POLICY_KO.md)

## 다음 학습

[이전 장](../Ch04/README.md) · [다음 장](../Ch06/README.md) · [전체 목차](../README.md)
