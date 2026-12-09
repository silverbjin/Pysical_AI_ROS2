# W09-R04 실제 GUI 종료 및 후속 실습 복구 R01~R03

Ch03 source tree 동일 3/3, 기존 설치 재사용, 신규 제품 변경/CI 없음. 실제 GUI DISPLAY=:0. R01은 RViz 초기 implicit CLI message type inference 실패, R02는 명시 JointState 수신 성공 후 늦은 tf_static CLI timeout. 기존 W03 TF Buffer/Listener를 prelaunch 등록하여 R03에서 실제 base_link→link2 [0,0,0.6]m 및 joint1/2, 새 RViz main window 1200x846 확인. 동일 boot에서 R02 Gazebo 58 samples, sim span 5.729s, RC0 SIGINT, graph/transport/window/residual 복구. R02 직후 RViz startup 확인했고 R03은 성공 Gazebo를 반복하지 않고 후속 RViz 관측 재검수. R03 RC0, RSP/RViz clean, joint_state_publisher_gui -2 after SIGINT 보존. 전후 owned active/graph/transport 0, Weston baseline 복원. XML visual box/collision cylinder, origin [0,0,.25] 일치. 수동 collision 표시/슬라이더/스크린샷 내용 검수 NOT_RUN. 단일 uninterrupted R03 전체 pair라고 주장 금지. 65/65 원본 호스트 독립 재해시, 외부 원본 반출 없음. 원래 R01/R02 FAIL 및 기존 vendor RED 보존.

교육적 시사점: 창 이름/프로세스 생성만으로 ROS 기능 준비를 보장하지 않음. 먼저 타입 추론 실패를 typed observer로 분리하고, 실제 동적 TF의 Buffer lookup을 구독 선행으로 검증. Gazebo 자체 기능/정상 종료와 observer 실패를 구별. vendor-only 예외를 다른 노드에 자동 적용하지 않음.

다음: W09_REQUIRED_ORIGINAL_ACCESS_MANUSCRIPT_AND_FRESH_OS_ADMISSION_W10_REVIEW.
