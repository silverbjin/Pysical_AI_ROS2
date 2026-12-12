# 11장. 센서 정보 처리 및 위치 추정

IMU, LiDAR, EKF, SLAM 지도 생성·저장 및 오류 판독을 학습합니다.

[전체 목차](../README.md)

## 실습 목표

IMU, LiDAR, EKF, SLAM 지도 생성·저장 및 오류 판독을 학습합니다.

## 선행 학습

Ch04의 TF2, Ch09~Ch10의 4족 모델과 제어.

## 공통 환경 및 준비

Ubuntu 24.04/Jazzy/Harmonic. Ch11/ros2_ws 전용 overlay와 해당 절의 센서·SLAM 설정을 준비합니다.

각 절에서 사용하는 실제 패키지·빌드·실행 명령을 해당 가이드에서 확인합니다. 아래 공통 준비 후에는 다른 장의 overlay를 함께 source하지 않습니다.

## 실습 목록

| 실습 | 주제 | 실습 구분 |
|---|---|---|
| [11.1](docs/LAB_11_1_GUIDE_KO.md) | 위치 추정·추측 항법 | 절별 기본 범위 |
| [11.2](docs/LAB_11_2_GUIDE_KO.md) | IMU 자세 추정·상보 필터 | 절별 기본 범위 |
| [11.3](docs/LAB_11_3_GUIDE_KO.md) | LiDAR 거리·장애물 감지 | 절별 기본 범위 |
| [11.4](docs/LAB_11_4_GUIDE_KO.md) | EKF 오도메트리 보정 | 절별 기본 범위 |
| [11.5](docs/LAB_11_5_GUIDE_KO.md) | SLAM Toolbox 2D 지도 생성 | 절별 기본 범위 |
| [11.6](docs/LAB_11_6_GUIDE_KO.md) | 4족 SLAM 최적화·스캔 안정화 | 절별 기본 범위 |
| [11.7](docs/LAB_11_7_GUIDE_KO.md) | 자율 매핑·지도 저장 프로젝트 | 기본·심화 구분 확인 |

## 완료 확인·종료·문제 해결

LiDAR 경고는 실제 물리 비상 정지가 아닙니다. EKF·SLAM의 지도 저장과 전체 자율 탐사 성공을 구분하고 종료·복구 절차를 따릅니다.

[정오표](../BOOK_ERRATA_KO.md) · [라이선스](../LICENSE_POLICY_KO.md)

## 다음 학습

[이전 장](../Ch10/README.md) · [다음 장](../Ch12/README.md) · [전체 목차](../README.md)
