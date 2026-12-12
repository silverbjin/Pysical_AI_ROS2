# 4장. 로봇 상태 관리 및 좌표 변환

static/dynamic TF, 좌표 변환과 Robot State Publisher의 역할을 실제 로봇 모델에 연결합니다.

[전체 목차](../README.md)

## 실습 목표

static/dynamic TF, 좌표 변환과 Robot State Publisher의 역할을 실제 로봇 모델에 연결합니다.

## 선행 학습

Ch02의 통신, Ch03의 로봇 모델링.

## 공통 환경 및 준비

ROS 2 Jazzy. 4.1~4.4의 TF 실습과 4.5~4.7에서 사용하는 Ch03 모델·Ch04 코드의 준비 경로를 구분합니다.

각 절에서 사용하는 실제 패키지·빌드·실행 명령을 해당 가이드에서 확인합니다. 아래 공통 준비 후에는 다른 장의 overlay를 함께 source하지 않습니다.

## 실습 목록

| 실습 | 주제 | 실습 구분 |
|---|---|---|
| [4.1](docs/LAB_4_1_GUIDE_KO.md) | 좌표계·TF2 최소 실험 | 절별 기본 범위 |
| [4.2](docs/LAB_4_2_GUIDE_KO.md) | 변하지 않는 센서 좌표 방송 | 절별 기본 범위 |
| [4.3](docs/LAB_4_3_GUIDE_KO.md) | 2m 원운동 TF 방송 | 절별 기본 범위 |
| [4.4](docs/LAB_4_4_GUIDE_KO.md) | TF 리스너로 움직이는 프레임 추적 | 절별 기본 범위 |
| [4.5](docs/LAB_4_5_GUIDE_KO.md) | JointState → RSP → TF → RViz | 절별 기본 범위 |
| [4.6](docs/LAB_4_6_GUIDE_KO.md) | Gazebo 관절 상태를 RViz와 동기화 | 절별 기본 범위 |
| [4.7](docs/LAB_4_7_GUIDE_KO.md) | Gazebo 2축 로봇팔 위치 제어 | 절별 기본 범위 |

## 완료 확인·종료·문제 해결

TF tree의 연결과 실측 관절 값, 시각화가 서로 다른 확인 기준임을 구분합니다. 다른 장 overlay 혼용을 피합니다.

[정오표](../BOOK_ERRATA_KO.md) · [라이선스](../LICENSE_POLICY_KO.md)

## 다음 학습

[이전 장](../Ch03/README.md) · [다음 장](../Ch05/README.md) · [전체 목차](../README.md)
