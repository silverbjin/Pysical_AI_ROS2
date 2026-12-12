# 6장. 역운동학

역운동학, MoveIt 설정, 가상 제어기와 실제 Gazebo 물리 연동을 비교합니다.

[전체 목차](../README.md)

## 학습 목표

역운동학, MoveIt 설정, 가상 제어기와 실제 Gazebo 물리 연동을 비교합니다. 실행 과정과 실제 관찰 결과를 구분합니다.

## 선행 학습

Ch03~Ch05의 모델·관절 상태·제어기 개념.

## 공통 환경 및 준비

각 절의 workspace/의존성 명령을 따릅니다. 6.4와 6.5는 FakeSystem 전용이고 6.6은 공식 고정 소스 기반 격리 MoveIt overlay를 사용하는 실제 Gazebo 경로입니다. DB는 선택 기능이며 `warehouse_ros_mongo`만 가이드 조건에서 제외합니다.

## 실습 목록

| 실습 | 주제 | 구분 |
|---|---|---|
| [6.1](docs/LAB_6_1_GUIDE_KO.md) | 2자유도 역운동학 | 절별 기본 범위 |
| [6.2](docs/LAB_6_2_GUIDE_KO.md) | IK 솔버와 플래너 | 절별 기본 범위 |
| [6.3](docs/LAB_6_3_GUIDE_KO.md) | MoveIt Setup Assistant | 절별 기본 범위 |
| [6.4](docs/LAB_6_4_GUIDE_KO.md) | 가상 제어기에서 계획·실행 | 절별 기본 범위 |
| [6.5](docs/LAB_6_5_GUIDE_KO.md) | Pilz LIN 사각형 경로 | 절별 기본 범위 |
| [6.6](docs/LAB_6_6_GUIDE_KO.md) | Gazebo 실제 물리 연동 | 절별 기본 범위 |
| [6.7](docs/LAB_6_7_GUIDE_KO.md) | IK 문제 해결 | 절별 기본 범위 |

## 완료 확인·종료·문제 해결

계획 결과와 실제 관절 오차를 따로 관찰합니다. 6.6의 종료 순서를 따르고 실물 로봇이나 mock 전용 종료 옵션을 혼용하지 않습니다. 오류와 성공 여부는 해당 절의 실제 완료 조건을 따릅니다. 명령이나 화면이 존재한다는 이유만으로 성공을 판정하지 않습니다.

## 다음 학습

[이전 장](../Ch05/README.md) · [다음 장](../Ch07/README.md)
