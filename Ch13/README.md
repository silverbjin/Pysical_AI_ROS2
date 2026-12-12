# 13장. 복합 시스템 구축

4족 로봇과 팔을 통합하고 관측, 이동, 작업 계획 및 임무 제어를 이해합니다.

[전체 목차](../README.md)

## 학습 목표

4족 로봇과 팔을 통합하고 관측, 이동, 작업 계획 및 임무 제어를 이해합니다. 실행 과정과 실제 관찰 결과를 구분합니다.

## 선행 학습

Ch09~Ch12 및 MoveIt, ROS 2 액션·TF의 개념.

## 공통 환경 및 준비

13.1~13.4의 독립 `ros2_ws`와 13.5 이후 공개 플랫폼 경로를 구분합니다. 13.8은 시작 가이드의 고정 upstream 94자산, 전용 venv, 인터페이스 및 실행 패키지 빌드를 사용합니다. 다른 장 overlay를 source하지 않습니다.

## 실습 목록

| 실습 | 주제 | 구분 |
|---|---|---|
| [13.1](docs/LAB_13_1_GUIDE_KO.md) | 모바일 매니퓰레이션 | 절별 기본 범위 |
| [13.2](docs/LAB_13_2_GUIDE_KO.md) | 통합 로봇 모델링 | 절별 기본 범위 |
| [13.3](docs/LAB_13_3_GUIDE_KO.md) | 노드 아키텍처 | 절별 기본 범위 |
| [13.4](docs/LAB_13_4_GUIDE_KO.md) | 시각 정보 처리 | 절별 기본 범위 |
| [13.5](docs/LAB_13_5_GUIDE_KO.md) | 이동·접근 검증 | 기능·심화 범위 확인 |
| [13.5](docs/LAB_13_5_REUSE_GUIDE_KO.md) | 공개 플랫폼 준비 | 지원 |
| [13.5](docs/LAB_13_5_REUSE_R2_GUIDE_KO.md) | 공개 플랫폼 추가 준비 | 지원 |
| [13.6](docs/LAB_13_6_REUSE_GUIDE_KO.md) | MoveIt 작업 계획 | 기능·심화 범위 확인 |
| [13.7](docs/LAB_13_7_BT_GUIDE_KO.md) | 행동 트리 | 기능·심화 범위 확인 |
| [13.8](docs/LAB_13_8_SYSTEM_VALIDATION_GUIDE_KO.md) | 통합 검수 지원 | 지원 |
| [13.8](docs/START_HERE_13_8_KO.md) | Level2 Basic 시작 | 절별 기본 범위 |

## 완료 확인·종료·문제 해결

Level2 Basic은 이동·관측·정착·안전 종료이며 pick/return/place를 하지 않습니다. 다른 엔진과 중복 구동하지 않고 소유 runner에서 정상 종료합니다. 전체 임무는 심화 과제입니다. 기존 MuJoCo fixture 파지와 Gazebo fixture 파지 실패를 일반 파지 성공으로 해석하지 않습니다. 오류와 성공 여부는 해당 절의 실제 완료 조건을 따릅니다. 명령이나 화면이 존재한다는 이유만으로 성공을 판정하지 않습니다.

## 다음 학습

[이전 장](../Ch12/README.md) · [다음 장](../Ch14/README.md)
