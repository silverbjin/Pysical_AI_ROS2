# 7장. 물체 인식 및 조작

RGB-D, OpenCV, CameraInfo와 TF, 그리퍼 및 인식 기반 계획의 연결을 학습합니다.

[전체 목차](../README.md)

## 실습 목표

RGB-D, OpenCV, CameraInfo와 TF, 그리퍼 및 인식 기반 계획의 연결을 학습합니다.

## 선행 학습

Ch03~Ch06의 Gazebo, TF, 제어 및 MoveIt.

## 공통 환경 및 준비

Jazzy/Harmonic과 시스템 Python용 cv_bridge·OpenCV. Ch07/ros2_ws 및 각 카메라/MoveIt 준비 가이드를 사용합니다.

각 절에서 사용하는 실제 패키지·빌드·실행 명령을 해당 가이드에서 확인합니다. 아래 공통 준비 후에는 다른 장의 overlay를 함께 source하지 않습니다.

## 실습 목록

| 실습 | 주제 | 실습 구분 |
|---|---|---|
| [7.1](docs/LAB_7_1_GUIDE_KO.md) | 로봇 비전의 개요와 실무 적용 분야 | 절별 기본 범위 |
| [7.2](docs/LAB_7_2_GUIDE_KO.md) | 실제 OGRE2 RGB-D Image / CameraInfo 발행 실습 | 절별 기본 범위 |
| [7.3](docs/LAB_7_3_GUIDE_KO.md) | 실제 ROS Image, cv_bridge 및 OpenCV Canny 실습 | 절별 기본 범위 |
| [7.4](docs/LAB_7_4_GUIDE_KO.md) | ROS 2 HSV 빨강 물체 검출: 0/1/2개 테스트 | 절별 기본 범위 |
| [7.5](docs/LAB_7_5_GUIDE_KO.md) | 픽셀·Depth·CameraInfo·TF를 이용한 3D 좌표 변환 | 절별 기본 범위 |
| [7.6](docs/LAB_7_6_GUIDE_KO.md) | Gazebo 그리퍼 액션: 두 손가락 관절 열기·닫기 | 절별 기본 범위 |
| [7.7](docs/LAB_7_7_GUIDE_KO.md) | 인식 기반 조작 파이프라인 설계와 계획 검증 (Basic) | 기본·심화 구분 확인 |

## 완료 확인·종료·문제 해결

7.7 기본은 RGB-D 목표 후보의 계획 전용 확인과 7.6의 독립 그리퍼 동작입니다. 전체 자동 파지·운반·배치는 심화 과제이며 기본 성공을 뜻하지 않습니다. 유효하지 않은 깊이·TF는 실제 목표로 사용하지 않습니다.

[정오표](../BOOK_ERRATA_KO.md) · [라이선스](../LICENSE_POLICY_KO.md)

## 다음 학습

[이전 장](../Ch06/README.md) · [다음 장](../Ch08/README.md) · [전체 목차](../README.md)
