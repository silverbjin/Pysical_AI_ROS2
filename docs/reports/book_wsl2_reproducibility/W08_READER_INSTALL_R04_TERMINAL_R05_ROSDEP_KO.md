# W08 R04 종료 및 R05 rosdep 보완

R04 run 48234940370 / job 148067573925 / PIN 7b09521483a0fec1c183a88fdf57990d264a9db9. 265초, failure. artifact 16251623140 / ZIP 88,645 bytes / SHA256 b2ab5d8ba38e5d6a27c4ba1e92186227603f59b4ce379bd98301c18c58fa8a88. 독립 CRC 및 내부 31/31 해시 검증.

- R03에 이어 BT 5/5 exact SHA, 외부 94/94, 8개 build/설치 audit PASS. R04 신규 성공: pip check No broken requirements found, 설치 prefix 8/8, BT 실제 API/mock/ROS snapshot 14/14(0.65초).
- rosdep 원문 FAIL: 6개 ament_python 해석 실패 및 ros-jazzy-mujoco-ros2-control-msgs apt 미설치. ament_python은 package.xml의 build type이며 Ch14 Dockerfile의 선행 검수와 같은 원칙으로 시스템 setuptools/colcon_core/colcon_ros import, 실제 8개 build/prefix를 증명한 뒤 해당 키만 skip. 미설치 메시지는 integrated_robot_vision/package.xml의 실제 선언, native_pose.py의 FreeJointStateArray import로 확인. 일반 독자 apt 목록에 메시지 패키지 추가하고 시스템 import/ROS prefix 검사. 정상 메시지 의존성은 skip하지 않음. 전체 MuJoCo ROS plugin/Ch13.2~4 실행 적격성을 의미하지 않음.
- BT의 2개 재빌드본 exact lock/기존 추론 freeze/런타임 소스와 과거 동결 manifest 변경 없음. 사용자 명령 배포 전 R05 독립 JOIN. Owner/신규 OS/권리 HOLD 유지. 신규 과금/메인 변경 없음.
