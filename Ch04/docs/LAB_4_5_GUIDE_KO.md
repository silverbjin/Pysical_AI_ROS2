# LAB 4.5 — JointState → RSP → TF → RViz

[장 목차](../README.md) · [전체 목차](../../README.md)

> 저장소 위치와 실습별 환경을 먼저 확인합니다. 아래의 실행 명령과 정상 결과 및 제한 사항을 함께 읽습니다.

**중요:** 현재 Ch04에는 `my_robot_description` 패키지가 **없다**. Ch03의 예제를 활용하며, 현재 Ch03 display launch에는 model 인자와 올바른 기본값이 있으므로 과거 파일명 수정 작업을 다시 수행하지 않는다.

## 1. 학습 목표·데이터 흐름

```text
two_dof_arm.urdf.xacro ──xacro──> robot_description ──┐
                                                    robot_state_publisher ──> /tf, /tf_static
joint_state_publisher_gui ──────────> /joint_states ───┘
                                                              └──> RViz TF·RobotModel
```

GUI는 실제 로봇 상태가 아닌 mock 입력이다. Gazebo와는 **동시에 같은 /joint_states를 발행하지 않는다.**

## 2. 파일/의존성 사전 검사

```bash
source /opt/ros/jazzy/setup.bash
cd ~/physical_ai_ros2
ls Ch03/ros2_ws/src/my_robot_description/urdf
grep urdf_file Ch03/ros2_ws/src/my_robot_description/launch/display.launch.py
ros2 pkg prefix robot_state_publisher
ros2 pkg prefix joint_state_publisher_gui
ros2 pkg prefix xacro
```

현재 `display.launch.py`의 `model` 기본값은 `two_dof_arm.urdf`이며, Xacro 모델을 사용하려면 `model:=two_dof_arm.urdf.xacro`를 명시한다. 과거 잘못된 `robot.urdf.xacro` 참조는 해결 이력이다.

## 3. 현재 코드 실행(사용자 로컬 검증용)

```bash
cd ~/physical_ai_ros2
source /opt/ros/jazzy/setup.bash
cd Ch03/ros2_ws
rosdep install --from-paths src --ignore-src -r -y
colcon build --packages-select my_robot_description --symlink-install
source install/setup.bash
ros2 launch my_robot_description display.launch.py model:=two_dof_arm.urdf.xacro
```

현재 원격 소스에 이미 model 인자가 반영되어 있다. `xacro $(ros2 pkg prefix my_robot_description)/share/my_robot_description/urdf/two_dof_arm.urdf.xacro >/tmp/ch04_arm.urdf`로 URDF 확장을 별도 점검할 수 있다.

## 4. 검증 (새 터미널)

```bash
source /opt/ros/jazzy/setup.bash
source ~/physical_ai_ros2/Ch03/ros2_ws/install/setup.bash
ros2 topic echo --once /joint_states
ros2 topic info /robot_description -v
ros2 run tf2_ros tf2_echo base_link link2
ros2 run tf2_tools view_frames
```

- GUI에서 `joint1`, `joint2` 슬라이더를 움직인다.
- `/joint_states`의 `name`·`position` 배열이 같은 순서인지 확인한다.
- RViz Fixed Frame은 `base_link`; RobotModel이 비어 있으면 `/robot_description` 수신 QoS를 점검한다.
- RViz에서 `Description Source: Topic` 사용 시 `Durability Policy: Transient Local` 필요 여부를 확인한다.
- `base_link→link1→link2` TF가 관절 입력에 따라 달라지는지 본다.

## 5. 고장 주입·원인 분석

| 고장 | 관측 예상 | 원인 |
|---|---|---|
| 존재하지 않는 model 파일명 지정 | xacro 파일 없음·launch 실패 | 잘못된 URDF 경로 |
| GUI 노드 종료 | /joint_states 업데이트 중단 | 가상 관절 소스 부재 |
| Fixed Frame `world` 사용 | Fixed Frame 없음 가능 | URDF는 world→base_link 미생성 |
| RSP 중지 | /tf 갱신 중단 | 정운동학 노드 부재 |

## 6. 제출물

`xacro` 성공 로그, `git diff`(수정 필요 시), `/joint_states` 실제 출력, RViz 슬라이더 전후 캡처, `view_frames` 트리, 미해결 로그. 실습용 사본 외의 원본 파일을 변경하지 않는다.

[리뷰 보고서](SECTION_4_5_REPORT_KO.md)


## 출판사 3교 정오표 — R16
원고 127–129쪽 축약 launch로 기존 파일을 덮어쓰지 않는다. 실제 Ch03 display.launch.py는 ParameterValue(Command(...), value_type=str)로 XML을 전달하며 model 인자와 설치된 display.rviz를 사용한다. 기본 모델은 정적 two_dof_arm.urdf, Xacro는 model:=two_dof_arm.urdf.xacro로 명시한다. JointState velocity/effort는 비어 있을 수 있으며 있는 배열은 name과 대응해야 한다. RSP는 가동 관절 상태가 없으면 동적 TF 갱신을 보장하지 않으며, 고정 TF는 별도로 존재할 수 있다. TF 파일명과 broadcaster 표시 문자열은 실제 view_frames 출력에 따른다. GUI는 mock이므로 물리 움직임과 구분한다.

## 종료 및 복구

해당 절에서 안내한 종료 절차를 우선합니다. 실습에서 직접 실행한 프로세스만 종료하고, 다른 장 또는 실물 로봇과 연결하지 않습니다. 별도 가상환경을 활성화했다면 종료 후 해제합니다.

## 다음 학습

[이전 실습](LAB_4_4_GUIDE_KO.md) · [다음 실습](LAB_4_6_GUIDE_KO.md) · [장 목차](../README.md)
