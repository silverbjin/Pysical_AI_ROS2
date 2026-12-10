# W09 R05 인계 이후 실행·교육용 중간보고서

- 인계 SHA: 155c0709381e9cc3cc288757b02d131714101d77
- 실행 소스: 280f456112674f3dedb5b331a3ccd5aa31d7486e (Ch05–08 tree 동일)
- 실제 환경: Ubuntu-24.04-BookQA, non-root uid 1000. 기존 환경/설정 변경 없음.

## Ch05: 관측과 인과 추론 구분
R01 무동작은 보존한다. R03 진단기 자체 오류(중복 t 키워드)는 제품 실패가 아니며 별도 FAIL이다. R04–R06 준비 확인 후 명령 5개씩 실제 실행 3/3 성공. joint2 최대 0.494449 / 0.498996 / 0.497095 rad; R05/06 TF 최대 0.497388 / 0.494039 rad. 원 명령 0.5 rad 대비 반응 확인. clock, controllers, DDS endpoint, reference/output, joint state, TF를 구분한다. 원인 가설은 readiness/명령 수신 타이밍이며 R01 원본 시간축 부재로 인과 확정하지 않는다. 각 run의 소유 그룹/ROS graph/Gazebo transport 복구 및 title 후보 창 ID 잔류 없음. Gazebo Vendor -2는 원문 RED로 유지. PID 기반 GUI 소유 증명과 수동 시각 판정은 미완료.

## Ch06/07
기존 CI 48237078250, 48239895341과 동일한 관련 chapter tree. 현재 rosdep -s 양쪽 rc0. MoveIt 필수 10개 명시 패키지 설치 영향 43개 신규, upgrade/remove 0. 실제 설치는 로컬 OS sudo 인증 필요; 원격 root 실행하지 않음. MongoDB warehouse 선택 HOLD 유지. 실제 CV/MoveIt 기능은 설치 이후 검수.

## Ch08
R02에서 pip check가 통과해도 실제 import에서 typing_extensions 누락 실패. 원래 snapshot의 typing_extensions==4.15.0 추가한 9개 고정 subset으로 R03 실제 import 성공. 원본 run_mujoco.py 두 번 실행; 각각 신규 PID 소유 WM_DELETE_WINDOW 지원 창을 확인하여 정상 닫기, RC0, 그룹/창 정리 및 다음 실행 성공. R01 SIGINT -2, R02 FAIL 그대로 보존. 수동 화면 확인 및 전체 lock/Torch 범위 PASS 아님.

## 원고 정합성
기존 19개에 신규 4개, 23/110 집중 검토, 87개 남음. PDF 원본 바이트 재해시하지 않음; 공개 저장소에 원고/발췌 원문 미커밋. 아래는 기술 정오표 후보이며 출판사 승인 및 전체 감사 별도.

- Ch01/1.1 (인쇄 3–6, PDF 29–32): talker/listener 및 /chatter QoS/discovery 실습 의미 일치. ROS1 master discovery와 데이터 직접 전송 구분, zero-copy 조건 및 무조건 CPU-free 표현의 정정 권고. 실제 zero-copy/실시간 검수 아님.
- Ch01/1.3 (인쇄 10–15, PDF 36–41): Topic/Service/Action 개념 및 turtlesim 예시 연결. 원고 SensorData/AddTwoInts/MoveRobot은 설명용 스키마; Ch01 생성 타입과 동일하다고 주장하지 않음. Spawn 실제 응답 공백 및 동기/비동기 설명 보완.
- Ch01/1.6 (인쇄 24–28, PDF 50–54): test_node, /my_robot_node, 1초 timer 일치. 코드 Count와 실제 Heartbeat/출력 예시를 일치시키고 rclpy.ok 종료 guard 반영 권고. 0.5초/2Hz 확장은 별도 범위.
- Ch01/1.7 (인쇄 28–31, PDF 54–57): my_ai_robot_pkg/OpenCV/NumPy/launch/config는 설명용 예시, 실제 my_robot_controller 구조와 구분. rosdep -r은 전 항목 성공 보장 아님; jazzy 명시 및 라이선스 TODO 범위 구분. 제품 결함 확인되지 않음.

## 증거와 제한
신규 raw는 named distro 내 경로 및 manifest SHA256, 즉시 host rehash를 receipt에 기록. 독립 off-host 원본 회수와 기존 Ch10/Ch14 원본 HOLD 유지. SentinelX 복구 추가 개발 금지. 제품 코드/가이드 변경 없음, CI 중복 실행 없음. 기존 A01–A08, D01–D09 판정 승격 없음. 

재개: W09_BOOKQA_CH02_SERVICE_CH04_DYNAMIC_TF_AND_CH06_CH07_ADMIN_INSTALL_REQUIRED_GAP_JOIN
