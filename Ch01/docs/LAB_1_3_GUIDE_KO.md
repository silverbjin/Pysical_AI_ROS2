# LAB 1.3 — 노드·메시지·인터페이스

## 실습 목표
turtlesim에서 Topic, Service, Action의 차이를 직접 관찰합니다.


**환경:** Ubuntu 24.04 / ROS 2 Jazzy / Python 3.12. 

## STEP 1. 교육용 로봇 설치 및 시작
```bash
source /opt/ros/jazzy/setup.bash
sudo apt install -y ros-jazzy-turtlesim
ros2 run turtlesim turtlesim_node
```

터미널 B에서 Jazzy를 다시 source하고:
```bash
ros2 node list
ros2 node info /turtlesim
ros2 topic list -t
ros2 interface show turtlesim/msg/Pose
```

## STEP 2. Topic = 비동기 스트림
```bash
ros2 topic echo /turtle1/pose
ros2 topic info -v /turtle1/pose
ros2 topic hz /turtle1/pose
```
`/turtle1/pose` 메시지 최소 5개 관찰 후 Ctrl+C. Message 필드, QoS, 관찰 주기 구분.

## STEP 3. Service = 요청과 응답
```bash
ros2 service list -t
ros2 interface show turtlesim/srv/Spawn
ros2 service call /spawn turtlesim/srv/Spawn "{x: 5.0, y: 5.0, theta: 0.0, name: 'lab_turtle'}"
```
**기대:** 응답에 이름 `lab_turtle` 표시 및 GUI 거북이 추가. 중복 이름이면 고유 이름으로 다시 요청한다.

## STEP 4. Action = 목표·피드백·결과
```bash
ros2 action list -t
ros2 interface show turtlesim/action/RotateAbsolute
ros2 action send_goal /turtle1/rotate_absolute turtlesim/action/RotateAbsolute "{theta: 1.57}" --feedback
```
**기대:** goal 수락/회전 피드백/결과. 취소는 action server 구현에 따르며 자동 보장하지 않는다.

## STEP 5. 원고의 커스텀 인터페이스 대조
```bash
find ~/physical_ai_ros2/Ch01 -type f \( -name '*.msg' -o -name '*.srv' -o -name '*.action' \)
```
원고의 SensorData, AddTwoInts, MoveRobot은 예시 스키마이고 **빌드 가능한 패키지 파일은 없음**. 실제 사용자 정의 인터페이스를 컴파일하려면 별도 rosidl 패키지/의존성/빌드가 필요하다.

**완료 조건:** Node 1개 확인, Topic pose 5회, Spawn 응답, RotateAbsolute 피드백/결과, 통신 패턴의 차이 설명. GUI/DDS의 독자 환경 결과는 별도로 확인합니다.

## 결과 기록

실습 환경, Git SHA, 실행 출력, 오류와 복구 결과를 기록합니다. 초기 문서의 미실행 표시는 기존 개발 검수 기록에 보존되며, 독자의 실측 결과는 직접 확인합니다.

## 종료 및 복구

실행 중인 해당 실습 노드와 관찰 명령은 각 터미널에서 Ctrl+C로 종료하고 셸 프롬프트 복귀를 확인합니다. 다른 장 overlay와 혼용했다면 새 터미널에서 해당 실습의 source 순서를 다시 적용합니다.

[이전 실습](LAB_1_2_GUIDE_KO.md) · [다음 실습](LAB_1_4_GUIDE_KO.md) · [1장 목차](../README.md)
