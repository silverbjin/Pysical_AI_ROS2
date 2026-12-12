# LAB 2.1 — 첫 클래스 기반 ROS 2 노드 실습

[장 목차](../README.md) · [전체 목차](../../README.md)

> 저장소 위치와 실습별 환경을 먼저 확인합니다. 아래의 실행 명령과 정상 결과 및 제한 사항을 함께 읽습니다.

## 학습 목표
`rclpy.node.Node` 상속, 상태 변수, `create_timer(1.0, callback)`, `spin()`, `destroy_node()`를 연결한다. **로그 출력**과 **토픽 발행**은 다르다는 점을 구분한다.

**빌드 선행조건**: 이 저장소에는 2.6 액션 인터페이스가 처음부터 포함되어 있으므로, 현재 `my_robot_interfaces/package.xml`과 `my_robot_system/package.xml`에 `action_msgs` 의존성이 이미 반영되어 있다. 과거 2.5절 브랜치의 변경을 다시 적용하지 않는다.

## 환경과 경로
Ubuntu 24.04 + ROS 2 Jazzy(또는 대응되는 배포판). 저장소 clone 후 다음 워크스페이스가 기준이다. 원고의 `~/ros2_ws`는 예시이며 이 저장소에는 **`Ch02/ros2_ws`**가 있다.

```bash
git clone --branch main --single-branch https://github.com/silverbjin/physical_ai_ros2.git
cd physical_ai_ros2/Ch02/ros2_ws
source /opt/ros/jazzy/setup.bash
ros2 --help >/dev/null
colcon build --symlink-install
source install/setup.bash
ros2 pkg prefix my_robot_system
```

기존 저장소가 있다면 clone을 반복하지 말고 해당 경로로 이동한다. Ubuntu 22.04/Humble 사용 시 `jazzy` 대신 `humble`을 사용한다. 다른 장의 `install/setup.bash`와 중복 source하지 않는다.

## 따라 하기

**실습 A — 실행과 로그**
```bash
ros2 run my_robot_system joint_sensor
```
예상: 최초 시작 로그 후 약 1초마다 `Joint Angle: ... rad, Battery: ...%`. 각도는 난수여서 교재 예시 수치와 일치할 필요가 없다. 배터리는 0 아래로 떨어지지 않는다. Ctrl+C 종료.

**실습 B — 노드 그래프 관찰** (실습 A 실행 중 다른 터미널)
```bash
source /opt/ros/jazzy/setup.bash
source ~/physical_ai_ros2/Ch02/ros2_ws/install/setup.bash
ros2 node list
ros2 node info /joint_sensor
```
`/joint_sensor`가 보이며 사용자 정의 토픽 publisher는 없다. 콘솔 로그만 출력하는 노드임을 설명하라.

**실습 C — 상태 변경과 실행 주기**
`joint_sensor_node.py`의 타이머 주기를 1.0→0.2초로 변경하고 `colcon build --symlink-install` 후 다시 실행한다. 약 5Hz라는 **관찰값**과 타이머 설정값을 구분한다. 실습 후 1.0초로 되돌리고 `git diff`를 확인한다.

## 점검 질문·합격 기준
1. `JointSensorNode(Node)`의 상속이 제공하는 기능을 설명한다.
2. `self.joint_angle`와 지역 변수 `noise`의 생존 범위를 구별한다.
3. 타이머와 `rclpy.spin()`이 콜백을 실행하는 관계를 설명한다.
4. 3회 이상 로그 발생, 노드 이름 확인, Ctrl+C 정상 종료를 기록한다.

## 문제 해결
- `Package 'my_robot_system' not found`: 작업 위치와 `source install/setup.bash`, `ros2 pkg prefix` 확인.
- `No module named rclpy`: 시스템 Python/ROS 환경 source 확인; 임의 venv와 ROS Python 혼용 금지.
- 다른 절의 `my_robot_system`이 실행됨: `ros2 pkg prefix my_robot_system`의 실제 설치 경로를 확인.
- WSL에서는 이 절에 그래픽 디스플레이가 필요하지 않다.

## 정리
로그 3줄, `ros2 node info` 출력, 주기 변경 관찰을 Evidence로 남긴다. 본 실습은 가상 센서 상태 변화일 뿐 물리적 센서·관절 제한 검증은 아니다. 리뷰: [SECTION_2_1_REPORT_KO.md](SECTION_2_1_REPORT_KO.md).

## R14 원고 대조 보충 (기존 검수 범위 유지)

노드는 그래프의 논리적 실행 단위이며 프로세스와 1:1이 아니다. 노드 분리 자체는 장애 격리/물리 안전을 보증하지 않는다. 현재 timer_period=1.0, 로그 전용, battery 포화 0, 종료 시 rclpy.ok() 조건. 기존 두 패키지를 새로 생성하지 않는다. SingleThreadedExecutor에서 콜백이 직렬 처리된다는 뜻이며 DDS 스레드까지 하나라는 뜻은 아니다.

## 다음 학습

[다음 실습](LAB_2_2_GUIDE_KO.md) · [장 목차](../README.md)
