# ROS 2로 구현하는 피지컬 AI — 독자 실습 저장소

도서 Ch01~Ch14의 실습 코드, 실행 안내와 정상 결과 확인 방법을 제공합니다. 시뮬레이션에서 학습하며 실물 로봇에 그대로 명령을 보내지 않습니다.

## 실습 환경

Ubuntu 24.04 (Windows WSL2 포함), ROS 2 Jazzy, 시스템 Python 3.12를 기본으로 합니다. Gazebo Harmonic, MuJoCo, MoveIt 2 및 별도 Python 환경은 필요한 장의 가이드를 따릅니다. GUI 실습은 WSLg 또는 Ubuntu 데스크톱을 준비합니다. GPU 전용 경로 및 실제 로봇은 별도 검증 범위입니다.

## 다운로드와 첫 실습

Linux 홈 디렉터리에서 다음 명령을 실행합니다. Git이 없다면 Ubuntu에서 `sudo apt update && sudo apt install git`으로 준비합니다.

```bash
cd "$HOME"
git clone --branch main --single-branch https://github.com/silverbjin/physical_ai_ros2.git
cd physical_ai_ros2
git rev-parse HEAD
```

이미 복제한 폴더가 있으면 덮어쓰지 말고 기존 변경과 버전을 확인합니다. 먼저 [1.2 환경 설치](Ch01/docs/LAB_1_2_GUIDE_KO.md), [1.4 워크스페이스](Ch01/docs/LAB_1_4_GUIDE_KO.md)를 읽습니다. 각 장은 독립된 overlay를 사용합니다. 새 터미널에서 ROS underlay와 해당 장의 overlay를 순서대로 source하며 다른 장의 overlay를 섞지 않습니다. 각 실습의 실제 작업 디렉터리와 명령을 우선합니다.

## 챕터별 목차

| 장 | 주제 | 가이드 |
|---|---|---|
| 1 | ROS 2 시작하기 | [실습 목록](Ch01/README.md) |
| 2 | ROS 2 통신 시스템 | [실습 목록](Ch02/README.md) |
| 3 | 로봇 모델링과 시뮬레이션 환경 | [실습 목록](Ch03/README.md) |
| 4 | 로봇 상태 관리 및 좌표 변환 | [실습 목록](Ch04/README.md) |
| 5 | 매니퓰레이션 기초 | [실습 목록](Ch05/README.md) |
| 6 | 역운동학 | [실습 목록](Ch06/README.md) |
| 7 | 물체 인식 및 조작 | [실습 목록](Ch07/README.md) |
| 8 | 강화학습 기반 매니퓰레이션 | [실습 목록](Ch08/README.md) |
| 9 | 4족 보행 로봇 모델링 | [실습 목록](Ch09/README.md) |
| 10 | 보행 패턴 생성 및 제어 | [실습 목록](Ch10/README.md) |
| 11 | 센서 정보 처리 및 위치 추정 | [실습 목록](Ch11/README.md) |
| 12 | 강화학습 기반 4족 보행 | [실습 목록](Ch12/README.md) |
| 13 | 복합 시스템 구축 | [실습 목록](Ch13/README.md) |
| 14 | AI 모델 최적화 및 배포 | [실습 목록](Ch14/README.md) |

## 정오표

[도서 실습 정오표](BOOK_ERRATA_KO.md)를 확인하고 원고의 개념 예시와 실제 실행 코드를 구분합니다. 실습의 완료 기준은 각 가이드의 관찰 결과입니다.

## 모델 및 외부 자산

[필수 자산 취득 안내](Ch14/docs/READER_ASSET_ACQUISITION_KO.md)를 참고합니다. 공식 원본 직접 취득, 로컬 생성, 승인된 고정 모델을 구분합니다. 해시 또는 권리를 확인할 수 없는 모델은 사용하지 않습니다. G07 영구 배포 URL은 실제 발행 전에는 제공되지 않습니다.

## 실습 범위 및 안전

Ch07의 기본은 계획 검증과 독립 그리퍼 개폐, Ch08은 학습·평가 기능과 정책 성능의 구분, Ch13은 Level2 Basic 이동·관측·안전 종료, Ch14는 CPU 추론과 제한된 정책 연동입니다. 자동 파지·운반 전체 미션, 안정 보행, 실기 및 GPU 성능은 기본 성공으로 간주하지 않습니다. 오류 시 해당 실습의 종료 절차로 소유 프로세스를 회수하고 다른 ROS 그래프나 실기와 연결하지 않습니다.

기존 검수의 성공 범위와 제한은 [독자 실습의 검수 범위와 한계](BOOK_READER_VALIDATION_SCOPE_KO.md)에서 확인합니다.

## 라이선스 및 문의

[라이선스 적용 정책](LICENSE_POLICY_KO.md)을 참고합니다. 파일별 기존 권리 표시를 우선하며 모든 파일을 하나의 라이선스로 간주하지 않습니다.

실습 문의: [silverbjin@gmail.com](mailto:silverbjin@gmail.com). 장·절, Git SHA, 환경, 명령과 오류 출력을 함께 알려 주세요.
