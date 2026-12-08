# W00 가이드 의미·실행 계약 감사 — 우선 발견 및 W02 계약

기준 1931cac92585fc155357880b584c72c76d67257c. 102개 비-HOLD 가이드의 literal ros2 run/launch 명령과 기준 소스 후보 대조; Ch10 8개는 문서 목록화만. 165개 명령 등장 위치(중복·부정 예·생성 실습 포함). 전체 경로/모든 shell/Python/동적 인자/실제 의존성 및 정상 종료 입증 아님.

## 실제 문맥 확인
- Ch01 1.5 line28 simple_controller는 새 ros2 pkg create 초기 생성물, 원본 완성본 test_node와 분리. 1.7 line55는 명시적 부정 예; line88 asset_demo.launch.py는 복사본에 추가한 fixture, 원본 설치 아님. 1.4 publisher_member_function은 setup.py의 인접 문자열 리터럴로 실제 등록됨(2a3d6f7cf5c8cd5035ea1fa9e38f7bba349e61ab). 정규식 단일 문자열 색인의 누락을 문맥에서 해결. Ch04 4.7 line76 joint_position_cli는 문서가 명시한 실패 예; Ch03 대체 joint_control_cli. Ch13 13.4 line107 camera_plugin_probe는 C++ add_executable 및 install(TARGETS ... lib/${PROJECT_NAME}) 등록 확인(CMake blob 0b048bfc7c15024f022aa0e5f38097cff695aa16). 빌드/실행은 별도.
- Ch01 1.2 .bashrc 변경 생략, 현 환경 재설치 금지; 1.6 최신 main과 역사적 feature branch 명령 혼재, 1.7 moving main/old feat 지시. 고정 checkout에서 실행하지 말고 검수 가이드에 분리. 1.4 rm -rf는 검수 원장 소유 디렉터리에서만 허용. Ch02 2.1 action_msgs 수정 반영 지시는 기준 manifest에서 이미 해결. 사용자용 가이드 수정 후보, W00에서 원본 코드/가이드 변경 없음.
- Ch07 7.7 문서 bb88a7c054885422a9fc177d4fc497a64c0d27bf는 옛 mission entry 없음/상수 move_arm/target_object 대기를 현재 상태로 기술. 실제 setup.py 5d40ec41b288abb7e50424ff27ed6bc7430b9644에 entry 있고 mission_controller.py c71fe512e925c6ece56d14b1107ea646861005ed는 /camera/target_valid 및 /camera/target_3d_base를 구독하여 TargetGate 적용 후 /ch07_77/target_ready·pregrasp_candidate를 발행, Goal 0. Gate b9f1525b822da29921c9d4126deb176b246d482c. 이 개선을 문서에 반영하되 G02/G03/G04A/E2 이력과 전체 파지 BLOCKED 유지(#173 open). 새 파지 개발 금지. W04 이전 최소 가이드 수정 대상.
- Ch14 14.1/14.4는 코드 울타리 없는 인라인 명령의 정상 문서임을 직접 확인. CPU default, GPU 별도, 권리 승인 별도. G09 CPU Headless 범위 반복 금지.

## W02 공통 실행 계약
|절|공통 실행 그룹|기존 가이드에서 추출한 계약|
|---|---|---|
|1.1|COMMON_TALKER_LISTENER|Jazzy; C++ talker/Python listener matching 3+; 2 nodes, chatter type/QoS; owned stop|
|1.2|COMMON_INSTALL_AND_TALKER_LISTENER|24.04/Python3.12/Jazzy; ros2/colcon/rclpy; 3 matched messages; existing install skip reinstall; no .bashrc mutation|
|1.3|COMMON_TURTLESIM_GUI|pose>=5, Spawn named lab_turtle, RotateAbsolute accepted feedback/result; GUI/manual observation separate|
|1.4|CH01_ISOLATED_EXAMPLE_BUILD|one copied examples_rclpy_minimal_publisher, publisher_member_function, /topic>=3, overlay path; no cleanup outside run root|
|1.5|CH01_GENERATED_AND_FINAL_BUILD|fresh generated simple_controller and separately copied final test_node; selected build/entrypoint differences; no overwrite|
|1.6|CH01_HEARTBEAT_CHANGED_SOURCE|test_node /my_robot_node, heartbeat>=3, SIGINT cleanup; optional 0.5s copy 5 intervals 0.30–0.85s historical CI timing reference, not new WSL hard timing gate|
|1.7|CH01_FINAL_BUILD_AND_ROSDEP|rosdep resolved, test_node, manifest installed, rclpy; no fabricated launch/config; temporary data_files fixture only if evidence gap|
|2.1|CH02_SHARED_BUILD|joint_sensor >=3 logs, /joint_sensor, Ctrl+C; timer variation exercise copy only|
|2.2|COMMON_TURTLESIM_GUI|2 nodes incl teleop, pose/hz, named Spawn, Twist; focus/arrow/manual screenshot separate|
|2.3|COMMON_TURTLESIM_GUI|Twist /turtle1/cmd_vel, changing actual pose, endpoint type, 2Hz nominal; stop C/B/A|
|2.4|COMMON_TURTLESIM_GUI_AND_SERVICE|Spawn robot_turtle, duplicate/cleanup; 5+10=15; absent server bounded failure|
|2.5|CH02_SHARED_BUILD|three interface definitions and Python objects, HardwareStatus actual 3 fields; ComputeRectangleArea server not implemented|
|2.6|CH02_ACTION|accepted target5 feedback1..5/result5 SUCCEEDED, invalid target/period rejected, actual CANCELED, no-server error exit; 4.5–10s historical negative wall reference not unsafe relaxation|
|2.7|COMMON_TURTLESIM_GUI|three nodes; normal, intentional mismatch, both-end remap restored and pose change; readiness vs process start; ordered stop|
|2.8|CH02_QOS|BEST_EFFORT pub>=3; RELIABLE sub no receipt + endpoint mismatch; BEST_EFFORT sub>=3; stop B/A|

새 디렉터리, ROS_DOMAIN_ID 격리, 기존 프로세스 무종료, 명령/증거 고정, 각 session<=1200s. WSL2 일반 timing은 참고; 안전/기능 timeout은 유지. 43172324152 source 비교: Ch01 문서 2개 + simple_controller.py 1개만 변경, Ch02 문서 2.6 1개만 변경(양쪽 recursive tree not truncated). Ch01 종료 경로 변화 확인, Ch02 source 동일; 원본 artifact 목록 비어 있으므로 역사적 scoped 판정 보존, Local representative로만 보완. no runtime launched.
