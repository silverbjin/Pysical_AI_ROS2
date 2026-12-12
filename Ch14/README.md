# 14장. AI 모델 최적화 및 배포

CPU 기반 AI 변환·추론, ROS 2 인지 노드, Docker와 강화학습 정책 연동을 익힙니다.

[전체 목차](../README.md)

## 학습 목표

CPU 기반 AI 변환·추론, ROS 2 인지 노드, Docker와 강화학습 정책 연동을 익힙니다. 실행 과정과 실제 관찰 결과를 구분합니다.

## 선행 학습

Ch01 ROS 환경, Ch08·Ch12 정책과 관측 계약.

## 공통 환경 및 준비

Ubuntu 24.04/Jazzy/Python 3.12, CPU lock 및 실습별 venv/overlay. [필수 자산 취득](docs/READER_ASSET_ACQUISITION_KO.md)을 먼저 확인합니다. Docker는 WSL 통합 또는 WSL 내부 Engine 중 하나를 사용합니다. G07 정확한 원본이 없으면 14.8/14.9 해당 경로를 중단합니다.

## 실습 목록

| 실습 | 주제 | 구분 |
|---|---|---|
| [14.1](docs/LAB_14_1_GUIDE_KO.md) | CPU PyTorch 계측 | 절별 기본 범위 |
| [14.2](docs/LAB_14_2_GUIDE_KO.md) | ONNX 변환 | 절별 기본 범위 |
| [14.3](docs/LAB_14_3_GUIDE_KO.md) | CPU 추론 엔진 비교 | 절별 기본 범위 |
| [14.4](docs/LAB_14_4_GUIDE_KO.md) | ROS 2 RGB-D 추론 | 절별 기본 범위 |
| [14.5](docs/LAB_14_5_GUIDE_KO.md) | 동적 파라미터와 모델 교체 | 절별 기본 범위 |
| [14.6](docs/LAB_14_6_GUIDE_KO.md) | 프로파일링 | 절별 기본 범위 |
| [14.7](docs/LAB_14_7_GUIDE_KO.md) | Docker 배포 | 절별 기본 범위 |
| [14.8](docs/LAB_14_8_GUIDE_KO.md) | 강화학습 정책 연동 | 자산 필요·제한 실습 |
| [14.9](docs/LAB_14_9_GUIDE_KO.md) | CPU headless 통합 확인 | 자산 필요·제한 실습 |

## 완료 확인·종료·문제 해결

CPU ONNX/ORT/OpenVINO 및 Shadow와 제한적 물리 제어를 구분합니다. 원본 YOLO의 필수 표적 탐지 실패, 안정 보행 미검수, GPU/실기·WSLg GUI 선택 범위를 유지합니다. 제어기는 기본 disabled이며 실제 시뮬레이션에서만 별도 enable합니다. 가이드의 controller→bridge→engine 종료 순서를 따릅니다. 오류와 성공 여부는 해당 절의 실제 완료 조건을 따릅니다. 명령이나 화면이 존재한다는 이유만으로 성공을 판정하지 않습니다.

## 다음 학습

[이전 장](../Ch13/README.md) · [전체 목차](../README.md)
