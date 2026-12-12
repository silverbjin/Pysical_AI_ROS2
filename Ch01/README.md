# 1장. ROS 2 시작하기

ROS 2 설치부터 패키지 생성·빌드·실행과 의존성 관리까지 익힙니다.

[전체 목차](../README.md)

## 학습 목표

ROS 2 설치부터 패키지 생성·빌드·실행과 의존성 관리까지 익힙니다. 실행 과정과 실제 관찰 결과를 구분합니다.

## 선행 학습

Linux 터미널과 Python 기초. 최초 설치는 1.2절을 따릅니다.

## 공통 환경 및 준비

1.2에서 Jazzy 설치와 통신을 확인한 뒤 1.4의 독립 workspace를 사용합니다. 1.5~1.7의 제공 패키지는 `robot_ws/src/my_robot_controller`입니다. `robot_monitor`는 선택 예제입니다.

## 실습 목록

| 실습 | 주제 | 구분 |
|---|---|---|
| [1.1](docs/LAB_1_1_GUIDE_KO.md) | ROS 2의 개요 | 절별 기본 범위 |
| [1.2](docs/LAB_1_2_GUIDE_KO.md) | ROS 2 Jazzy와 Ubuntu 설치 | 절별 기본 범위 |
| [1.3](docs/LAB_1_3_GUIDE_KO.md) | 노드·메시지·인터페이스 | 절별 기본 범위 |
| [1.4](docs/LAB_1_4_GUIDE_KO.md) | 워크스페이스와 overlay | 절별 기본 범위 |
| [1.5](docs/LAB_1_5_GUIDE_KO.md) | colcon과 패키지 생성 | 절별 기본 범위 |
| [1.6](docs/LAB_1_6_GUIDE_KO.md) | 첫 Python 노드 | 절별 기본 범위 |
| [1.7](docs/LAB_1_7_GUIDE_KO.md) | 의존성 관리 | 절별 기본 범위 |

## 완료 확인·종료·문제 해결

talker/listener 메시지와 노드 실행을 직접 확인합니다. 다른 장 overlay를 섞지 않고 실행 터미널에서 Ctrl+C로 종료합니다. 오류와 성공 여부는 해당 절의 실제 완료 조건을 따릅니다. 명령이나 화면이 존재한다는 이유만으로 성공을 판정하지 않습니다.

## 다음 학습

[다음 장](../Ch02/README.md)
