# LAB 2.6 — Action 목표·피드백·취소 실습

[장 목차](../README.md) · [전체 목차](../../README.md)

> 저장소 위치와 실습별 환경을 먼저 확인합니다. 아래의 실행 명령과 정상 결과 및 제한 사항을 함께 읽습니다.

## 실습 목표
`CountUntil.action`의 Goal(`target_number`, `period`), Result(`reached_number`), Feedback(`current_number`)를 클라이언트·서버·ROS CLI로 검증한다. 서비스와 달리 **진행 상태**와 **취소 요청**이 있음을 확인한다.

## 준비
이 절은 **2.5절의 `action_msgs` 의존성 수정 반영 후** 실시한다.

```bash
cd ~/physical_ai_ros2/Ch02/ros2_ws
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
ros2 interface show my_robot_interfaces/action/CountUntil
```

## 실습 A — 서버 + CLI
터미널 A:
```bash
ros2 run my_robot_system count_until_server
```
터미널 B (동일 환경 source):
```bash
ros2 action list -t
ros2 action info /count_until
ros2 action send_goal /count_until my_robot_interfaces/action/CountUntil "{target_number: 5, period: 1.0}" --feedback
```
목표 ACCEPT 후 current_number 1~5와 최종 reached_number=5, status=SUCCEEDED에 해당하는 결과가 관측되는지 확인한다. 숫자의 정확한 출력 형식은 ROS 배포판에 따라 다르다.

## 실습 B — Python 클라이언트
터미널 C:
```bash
ros2 run my_robot_system count_until_client
```
기본값 5회 × 0.5초. 서버가 없으면 약 5초 이내에 오류 로그 후 클라이언트가 종료되어야 한다(실제 wall time과 구현 측정 분리).

## 실습 C — 목표 거절
```bash
ros2 action send_goal /count_until my_robot_interfaces/action/CountUntil "{target_number: 0, period: 1.0}"
ros2 action send_goal /count_until my_robot_interfaces/action/CountUntil "{target_number: 5, period: -1.0}"
```
둘 다 Goal 거절을 기대한다. 1001 이상의 target, `period: 0.0`도 거절됨을 확인할 수 있다.

## 실습 D — 취소의 올바른 검증
CLI `send_goal`에서 Ctrl+C만 누르면 **CLI 프로세스만 종료**될 수 있으므로 결과 CANCELED를 보장하지 않는다. 아래는 별도 검증 스크립트이며 서버는 계속 실행 상태로 둔다.

```python
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from action_msgs.msg import GoalStatus
from my_robot_interfaces.action import CountUntil

rclpy.init()
node = Node('cancel_lab_client')
client = ActionClient(node, CountUntil, '/count_until')
assert client.wait_for_server(timeout_sec=5.0)
goal = CountUntil.Goal(target_number=20, period=0.5)
sent = client.send_goal_async(goal)
rclpy.spin_until_future_complete(node, sent, timeout_sec=5.0)
handle = sent.result()
assert handle.accepted
cancel_future = handle.cancel_goal_async()
rclpy.spin_until_future_complete(node, cancel_future, timeout_sec=5.0)
assert cancel_future.result().goals_canceling, '취소 수락되지 않음'
result_future = handle.get_result_async()
rclpy.spin_until_future_complete(node, result_future, timeout_sec=5.0)
assert result_future.result().status == GoalStatus.STATUS_CANCELED
print('CANCELLED', result_future.result().result.reached_number)
node.destroy_node()
rclpy.shutdown()
```

스크립트를 `/tmp/ch02_cancel.py` 등으로 저장하고 `python3 /tmp/ch02_cancel.py`로 실행한다. 실제 취소 판정은 **GoalStatus.STATUS_CANCELED** 및 부분 카운트 값으로 한다. `CancelResponse.ACCEPT`는 요청 수락이지 물리적 정지 완료 인증이 아니다.

## 검증 질문·PASS
- `call_async`와 `send_goal_async`의 목적 차이 설명.
- 정상 결과, 두 가지 거절, 서버 부재 타임아웃, 취소 최종 상태를 증거로 제시.
- `ReentrantCallbackGroup` 없이 MultiThreadedExecutor만 두었을 때 위험을 설명.
- 이 코드는 교육용 숫자 카운터이다. 물리 로봇의 정지/안전 인터록을 입증하지 않는다.

[코드 리뷰·수정 보고서](SECTION_2_6_REPORT_KO.md).

---

## 서버 부재 시 원본 Action Client의 제한시간 실제 검수 (추가)

기존 정상 Goal/Feedback/Result, Goal 거절 및 취소 검수는 보존하며 다시 실행하지 않는다. 이번 작업은 본문의 **서버가 없는 경우 5초 내외 종료**가 실제 구현에서 성립하는지만 확인한다.

공개 CI 기존 자동검수 에서 ROS 2 Jazzy와 Ch02의 원본 두 패키지(my_robot_interfaces 및 my_robot_system)를 빌드한다. 먼저 ros2 action list에서 /count_until 서버가 없는지 확인한 후, 다음 교재 명령만 실행한다.

~~~bash
ros2 run my_robot_system count_until_client
~~~

예상 로그는 Waiting for action server (up to 5 s)... 다음 Action server unavailable이다. 실제 wall time 4.5~10초, 클라이언트 종료 코드 0, Sending goal 및 Goal accepted 문자열 부재를 확인한다. 실행 후 ros2 action list에서도 /count_until 서버가 없어야 한다.

실행기: ci/ch02_26_no_server_once.sh. 실제 PASS는 Actions run ID, 소스 SHA, result.json의 wall time, 원본 client.log와 종료 코드로 판정한다. 서버 부재 오류는 **예상된 제어 흐름**이지 실기 로봇의 안전 정지나 목표 취소를 보장하지 않는다. GUI 및 Ch10은 실행하지 않는다.

## 종료 및 복구

해당 절에서 안내한 종료 절차를 우선합니다. 실습에서 직접 실행한 프로세스만 종료하고, 다른 장 또는 실물 로봇과 연결하지 않습니다. 별도 가상환경을 활성화했다면 종료 후 해제합니다.

## 다음 학습

[이전 실습](LAB_2_5_GUIDE_KO.md) · [다음 실습](LAB_2_7_GUIDE_KO.md) · [장 목차](../README.md)
