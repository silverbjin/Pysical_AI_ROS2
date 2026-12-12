# 8장. 강화학습 기반 매니퓰레이션

MuJoCo·Gymnasium 환경, 보상, PPO 학습·저장·평가를 연결합니다.

[전체 목차](../README.md)

## 실습 목표

MuJoCo·Gymnasium 환경, 보상, PPO 학습·저장·평가를 연결합니다.

## 선행 학습

Python 기초, Ch05의 관절 제어와 Ch06의 기구학.

## 공통 환경 및 준비

Ch08/ros2_ws의 전용 Python 환경과 절별 라이브러리 버전을 사용합니다. 시스템 ROS Python을 임의로 변경하지 않습니다.

각 절에서 사용하는 실제 패키지·빌드·실행 명령을 해당 가이드에서 확인합니다. 아래 공통 준비 후에는 다른 장의 overlay를 함께 source하지 않습니다.

## 실습 목록

| 실습 | 주제 | 실습 구분 |
|---|---|---|
| [8.1](docs/LAB_8_1_GUIDE_KO.md) | 강화학습과 고전적 제어의 역할 비교 | 절별 기본 범위 |
| [8.2](docs/LAB_8_2_GUIDE_KO.md) | MuJoCo 설치, MJCF 검사, 낙하 시뮬레이션 | 절별 기본 범위 |
| [8.3](docs/LAB_8_3_GUIDE_KO.md) | MuJoCoArmEnv의 Gymnasium 5-반환값 검사 | 절별 기본 범위 |
| [8.4](docs/LAB_8_4_GUIDE_KO.md) | 6자유도 ReachEnv 관측·물리계약 검증 | 절별 기본 범위 |
| [8.5](docs/LAB_8_5_GUIDE_KO.md) | 보상 구성 요소 분해 및 경계 테스트 | 절별 기본 범위 |
| [8.6](docs/LAB_8_6_GUIDE_KO.md) | PPO 스모크 학습, 저장 및 재로드 | 절별 기본 범위 |
| [8.7](docs/LAB_8_7_GUIDE_KO.md) | PPO 평가 지표의 결측 오류 제거와 실제 목표 거리 측정 | 기존 모델 권리·평가 한계 확인 |
| [8.8](docs/LAB_8_8_GUIDE_KO.md) | 오프라인 정책 Action 안전 필터 실제 검수 | 절별 기본 범위 |

## 완료 확인·종료·문제 해결

스모크 학습 및 평가 기능과 정책 성능을 구분합니다. 기존 PPO 평가 0/10 실패를 유지하며 RGB 녹화·실물 안정성은 별도 범위입니다.

[정오표](../BOOK_ERRATA_KO.md) · [라이선스](../LICENSE_POLICY_KO.md)

## 다음 학습

[이전 장](../Ch07/README.md) · [다음 장](../Ch09/README.md) · [전체 목차](../README.md)
