# W07 H03 R01 — 실제 독자 설치 실패 및 최소 명세 수정

2026-12-09. 사용자 실행 원본 7개를 SentinelX 읽기 전용으로 회수. Source PIN 8760e776203830c28eae8b6534c6aeba824bafbf 일치. 종료 코드 2, rosdep ERROR[quadruped_rl_ros]: Cannot locate rosdep definition for [ament_python]. 'All system dependencies have been satisfied' 출력과 별개로 미정의 키가 존재. venv/pip/build/ABI 미실행.

공식 Jazzy Python 예제의 package.xml(ros2/examples jazzy, blob a89680793c388c2f069ffe38dbd64ef173fb0097)은 export/build_type으로 ament_python을 선언하고 buildtool_depend ament_python은 두지 않는다. Ch12의 잘못된 선언 한 줄 제거. 12개 exec_depend 및 build type, 이름, 버전 유지. 실제 컨테이너 XML 파싱/정적 regression PASS, 실제 rosdep 재검수 필요. ignore key 사용 금지. 원본 실패/미실행 범위 보존.

기존 사용자 작업공간을 유지하고 최소 변경 SHA로 이어서 정상 독자 설치. 원격 업로드 장애 해결 아님. 신규 CI/원격 실행/신규 학습/유료 자원 없음. H03 완료 미판정; A01~A08 및 110행 판정 유지. 원본 파일 해시 미수집(초기 가이드 한계) 별도 보존.
