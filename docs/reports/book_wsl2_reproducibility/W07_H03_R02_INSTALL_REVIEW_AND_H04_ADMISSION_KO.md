# W07 H03 R02 실제 독자 설치 독립 검수 및 H04 선행 감사 (2026-12-09)

## 실제 설치 성공
수정 실행 PIN f114714ec66b3bfdb3676512e39b8f849207eba7; 기존 작업공간 재사용. 사용자 직접 일반 독자 설치, 원격 업로드/실행 0. SentinelX 기존 읽기 허용 증거 경로 w07-reader-install-r02.7stjK6sW. 10:02:06~10:03:17 KST evidence mtime 기준 71초; 실제 시작/종료 monotonic duration 아님. 종료0. 원본 16개 SHA256 독립 재계산 16/16 일치, manifest SHA256 09c1a3d3387d7563ce127a54ae37a0a9d5e2a878d66c123095978bbf73ab7d98. 원본은 사용자 PC 보존, 민감한 전체 pip 로그 공개하지 않는다. 기존 R01 종료2 및 ament_python 결함 보존. 수정 뒤 rosdep 전체 시스템 의존성 만족. Ch11 2 packages 12.4s, Ch12 1 package 2.45s. 두 overlay prefix 모두 신규 작업공간. Python3.12.3, NumPy1.26.4, MuJoCo3.3.7, Gym1.2.1, torch2.5.1+cpu, SB3 2.7.1, pytest8.4.2, cv2 4.6.0 및 rclpy import PASS, package0.8.0. pybind11 system dist-info warning 보존. Editable source import이며 wheel-only 아님. 기존 runtime15 집계 유지; 별도 사용자 설치2회 집계. R1 8행 범위 한정 증거만 반영, overall/R2/R3/R4 및 A01~A08 변경 없음.

## H04 선행 감사
기존 147 PASS raw log, 90 PASS 원본 2개 및 independent review 재조회. 기존 WSL/NumPy1.26.4 독립 리뷰에 실제 DDS 중복 publisher 회귀 포함. 기존 물리 결과 MuJoCo401/Gazebo334, Gazebo pause 미검수 유지. 현재 환경의 실행으로 승격하지 않는다. 12.4 dependencies.txt blob a9a63be59dc87d2fa888ca93f8ce3e646d4f21cc에 NumPy2.5.4 명시. 기존 Goal CLI manifest에는 NumPy 없음; chapter-level 근거를 exact bundle provenance로 단정하지 않으며 NumPy1 ROS 환경에서 그대로 로딩하지 않는다. 불필요한 별도 venv/학습 요청 없음. 12.8 locomotion candidate 유지. Wheel-only 기존 증거 v0.8.0 있으나 current editable은 wheel 증명 아님. 현재 sparse checkout에 Ch12/config 제외되어 12.5/6/7 guide path는 최종 R0 JOIN 필요; 저장소에 실제 goal config 확인. 사용자에게 전체 설치 반복 요청 금지.

## 독립 Ch10 최신 원장
68c74e51c61746637b93a4647ec186147fdb4b54, G08_REPAIR_PHYSICAL_CI_PENDING, WAIT_G08_REPAIR_PHYSICAL_CI_TERMINAL_JOIN. CI 48196633656 preview 및 mission scoped PASS. G08 repair physical CI pending; L3 FOUNDATION_PASS_WITH_RED_DYNAMIC_FAIL_FORCE_NOT_RUN; 8개 HOLD 유지. 기존 실패 및 독립 브랜치 보존.

## 다음
H04 남은 기능/GUI/추론/ROS 통합 검수의 기존 증거와 실제 독자 명령 경계를 추가 JOIN. 지원되지 않는 원격 호출 재시도/우회 없음. 꼭 필요한 사용자 직접 정상 실습만 최소 세션으로 요청; 사전 검수 없는 신규 블록 배포 금지. 이번 사용자 추가 실행 요청 없음. S04 remote HOLD 유지. W07 종료/새 OS/최종 인수 미완료. main/reader 변경 없음.
