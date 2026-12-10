# W09 R08 — Ch11/Ch12 독자 명령 및 원고 정합성 보강 (부분 완료)

- Parent: b8f82ca5f676639aa5f6775e02f7802ac036b251
- 실제 기존 Source PIN: 280f456112674f3dedb5b331a3ccd5aa31d7486e
- Receipt: W09_R08_GUIDE_AND_PROOF_PARTIAL_RECEIPT.json
- 판정: 문서 개선 완료, 신규 실제 실행 0, W10 HOLD 유지.

## 독자 가이드 수정
- Ch11.5: 기존 상대경로 10초 래퍼 대신 R07 기능 성공 근거와 동일한 공식 CLI 15초/transient-local 옵션. teleop 종료와 publisher 확인, 실제 정지 관찰을 구분. 분리 launch의 재실행은 미검수.
- Ch11.7: 필수 정지 상태 지도 저장 방법 A를 먼저 완료, 5분 탐사를 별도 응용 방법 B로 이동. 원래 REQUIRED_OFFICIAL_CLI_ONLY 계약 유지. R07 R02 197×197, 1,580 known, CLI RC0, Gazebo -15 RED, 잔여 복구 HOLD.
- Ch12.8: 학습 NumPy 2.x와 ROS NumPy 1.26.4 환경 분리, setup 이전 nounset 오류 주의, pip check 및 이미지 ABI roundtrip 진단 추가. rclpy import 및 메모리 변환만으로 ROS Graph/제어 성공을 판정하지 않음. 실제 ABI 미실행.
- 변경 블록 복사본 Bash -n 3/3, Python AST 1/1. 실제 ROS 런타임 또는 원격 실행 성공 아님. 제품 runtime 소스 변경 없음.

## 원고 정합성
Ch12.2 p397–400 모델 패키지/31차원/50Hz, Ch12.3 p403–407 45→48, Ch12.5 p416–417 목표 특성 2→3 및 정확한 관측 위치/진척도, Ch12.6 p420–425 3→5m 및 장애물 전용 ray/접촉 처리/seed. 모두 기존 가이드와 실제 소스 blob 대조. 기존 34행에 신규 4행 추가하여 38/110 targeted, 72 pending. PDF 전체 원본 재해시 요청은 허용된 raw-byte materialization 경로 부재로 실패했다. PDF 자체를 저장소에 배포하지 않음.

## 남은 필수 사항
R07 후속 ABI/복구 요청의 도구 안전 차단을 우회하지 않음. 이번 회차 신규 실제 실행 없음. Ch11 안전 정지 및 후속 실습 복구, Ch12 ROS ABI/GUI 및 필수 보호 계약, Ch13 D07/D09, Ch10/14 원본 offhost 검증, 잔여 필수 실습/원고 72행, 모델 권리 및 배포 최종 검수 HOLD. 원본 접근 상태는 기존 zero-root HOLD 유지(이번 재조회 없음).

Matrix/Index 110행, 번호 107행 기존 판정 차이 0, 지원 3행. 기존 FAIL/HOLD/RED/NOT_RUN 보존. A08 미승인, main/reader 변경 없음. 신규 유료 자원 없음.

다음: W09_R08_CH11_POST_FUNCTION_RECOVERY_CH12_ROS_ABI_AND_REQUIRED_PROOF_GAP_JOIN
