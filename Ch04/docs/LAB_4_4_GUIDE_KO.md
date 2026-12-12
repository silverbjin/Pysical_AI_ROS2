# LAB 4.4 — TF 리스너로 움직이는 프레임 추적

[장 목차](../README.md) · [전체 목차](../../README.md)

> 저장소 위치와 실습별 환경을 먼저 확인합니다. 아래의 실행 명령과 정상 결과 및 제한 사항을 함께 읽습니다.

**목표:** 4.3절의 `turtle_frame` 위치를 `world` 기준으로 1초마다 읽고 평면 거리 2m를 검증한다. **현재 코드에는 `police_bot`이라는 프레임이 없음**을 먼저 확인한다.

## 1. 환경·빌드

```bash
source /opt/ros/jazzy/setup.bash
cd ~/physical_ai_ros2/Ch04/ros2_ws
colcon build --packages-select my_robot_tf --symlink-install
source install/setup.bash
ros2 pkg executables my_robot_tf
```

각 터미널에서 `source /opt/ros/jazzy/setup.bash`와 같은 워크스페이스 `source install/setup.bash`를 실행한다.

## 2. 두 노드 순서대로 실행

터미널 A (4.3 방송):

```bash
ros2 run my_robot_tf dynamic_tf_broadcaster
```

터미널 B (4.4 리스너):

```bash
ros2 run my_robot_tf tf_listener
```

터미널 C (독립 관찰):

```bash
ros2 run tf2_ros tf2_echo world turtle_frame
ros2 topic hz /tf
```

## 3. 예상 로그와 검증

```text
[INFO] [...] Detected: Turtle is at (1.xx, y.yy), Distance: 2.00m
```

이 로그는 **패턴 예시이며 실제 실행 기록이 아니다.** 좌표값은 계속 변하지만 반경이 일정하므로 평면 거리 `2.00m` 부근을 예상한다. 프레임 이름 `world`는 방송 노드의 부모이고 `turtle_frame`은 자식이다. 리스너는 `lookup_transform(target='world',source='turtle_frame',time=Time())`을 호출한다.

## 4. '경찰 로봇' 실험을 정확하게 확장하기

현재 `world` 원점에서 관찰하므로 '경찰 로봇이 world 원점에 있다'는 **개념 가정**이다. 실제 `police_bot` TF가 필요하다면 새 터미널에서 아래 명령을 실행한다.

```bash
ros2 run tf2_ros static_transform_publisher \
  --x 0 --y 0 --z 0 --roll 0 --pitch 0 --yaw 0 \
  --frame-id world --child-frame-id police_bot
ros2 run tf2_ros tf2_echo police_bot turtle_frame
```

`police_bot`을 world 원점과 동일하게 둔 상태에서는 world 기준 값과 동일해야 한다. Python 리스너도 `self.target_frame='police_bot'`으로 바꾸면 같은 계약을 테스트할 수 있지만 **원본 코드의 기본 실행은 world**다. 자식 `police_bot`을 이미 발행 중이면 중복 방송 금지.

## 5. 예외 및 시간 처리

- 방송 전에 listener만 켜면 처음에 `Could not transform` 로그가 예상된다. 프레임이 연결되면 다음 조회가 성공해야 한다.
- 방송을 종료해도 버퍼에 최근 데이터가 일부 남을 수 있다. '즉시 에러'를 합격 조건으로 삼지 않는다.
- `rclpy.time.Time()`은 특수한 최신 공통시각 요청이지 네트워크에서 정확히 지금 순간의 측정값을 요구하는 것이 아니다.
- 센서 프레임으로 조회할 때는 `Time.from_msg(msg.header.stamp)`를 이용하고, 시간원 `/clock`·`use_sim_time`를 통일한다. 동기 timeout을 콜백 안에서 남용하지 않는다.

## 6. 비교 실습과 제출물

`tf2_echo turtle_frame world` 역변환을 확인한다. 자식 프레임이 회전하고 있으므로 역변환 translation의 x,y가 단순히 정방향 값의 부호만 반대로 나오지 않을 수 있다.

| 검증 | 합격 조건 |
|---|---|
| TF 발행·수신 | `/tf`와 listener 로그 확인 |
| 거리 | 출력 2.00m 부근 유지 |
| 예외 처리 | 미수신 시 프로세스 정상 유지 |
| 확장 | `world→police_bot` 추가 후 동등한 결과 |
| 종료 | 두 Python 노드와 static CLI를 Ctrl+C로 정리 |

실행 OS/명령/`tf2_echo` 출력/대표 로그 5개/실패 로그를 남긴다. [4.4절 리뷰 보고서](SECTION_4_4_REPORT_KO.md).

---

## 4.4 실제 TF2 Listener의 원운동 관측 및 종료 검수

원본 tf_listener를 broadcaster와 독립 프로세스로 실행하고, 실제 TF2 버퍼의 lookup_transform 결과를 반영한 `Detected: Turtle is at (x, y), Distance: 2.00m` 로그가 적어도 3건 이상 존재해야 한다. 같은 CI에서 SIGINT 이후 두 노드 종료코드가 0이고 ROS 그래프에서 두 노드가 제거되는지도 확인한다.

원본 Python 두 파일은 ROS Jazzy의 Ctrl+C 처리 후 `rclpy.shutdown()` 중복 호출을 피하도록 `if rclpy.ok()`를 사용한다. 원운동/타이머/프레임/거리 계산은 변경하지 않았다.

공개 워크플로: 기존 자동검수. 기대 성공 마커: CH04_44_ORIGINAL_TF_LISTENER_REAL_LOOKUP_DISTANCE_PASS, CH04_43_44_ACTUAL_ROS_DYNAMIC_TF_LISTENER_CLEAN_EXIT_SCOPED_PASS. 독립 원본 로그/receipt를 확인하기 전까지 PASS로 표시하지 않는다. RViz GUI는 현장 WSL2 별도; Ch10 HOLD.

## 다음 학습

[이전 실습](LAB_4_3_GUIDE_KO.md) · [다음 실습](LAB_4_5_GUIDE_KO.md) · [장 목차](../README.md)
