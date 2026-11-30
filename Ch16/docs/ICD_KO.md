# Mock ICD — Ch16 read-only observation
기준 [Ch15 ICD](../../Ch15/docs/ICD_KO.md), [launch](../../Ch15/ros2_ws/src/ch15_mission/launch/mission.launch.py), [QoS 소스](../../Ch15/ros2_ws/src/ch15_adapters/ch15_adapters/qos_profiles.py). R=Reliable, BE=Best Effort, V=Volatile, TL=Transient Local, depth. 아래 12개 토픽은 G06 실제 idle DDS probe에서 publisher 1개 및 type/reliability/durability/depth 모두 일치 확인. [실제 영수증](../evidence/g06_receipt.json).

| Endpoint | Type | QoS | Publisher / 역할 |
|---|---|---|---|
| /scan | sensor_msgs/msg/LaserScan | BE/V/1 | MockServers → watchdog/readiness |
| /ch15/ready | ch15_interfaces/msg/ReadyState | R/V/1 | ReadinessMonitor |
| /ch15/stop_request | std_msgs/msg/Bool | R/V/10 | SensorWatchdog |
| /ch15/cmd_vel_in | geometry_msgs/msg/TwistStamped | R/V/1 | MockServers |
| /cmd_vel | geometry_msgs/msg/Twist | R/V/1 | CommandArbiter 단독 |
| /ch15/safety_state | ch15_interfaces/msg/SafetyState | R/TL/10 | CommandArbiter |
| /ch15/mission_state | ch15_interfaces/msg/MissionStatus | R/TL/10 | MissionExecutor |
| /ch15/mission_event | ch15_interfaces/msg/MissionEvent | R/V/100 | MissionExecutor |
| /ch15/mission_block | std_msgs/msg/Bool | R/V/10 | MissionExecutor |
| /ch15/target_observation | ch15_interfaces/msg/TargetObservation | R/V/1 | MockServers |
| /ch15/target_pose | geometry_msgs/msg/PoseStamped | R/V/1 | MissionExecutor |
| /ch15/gait_state | std_msgs/msg/String | R/TL/1 | MockServers |

Action: /navigate_to_pose (nav2_msgs/action/NavigateToPose), /pick_object, /place_object (ch15_interfaces/action/PickObject, PlaceObject). Ch16은 새로운 제어 Goal을 직접 발행하지 않습니다. /switch_gait는 기존 서비스이며 Ch16 호출 금지. /ch15/start_mission, /ch15/cancel_mission, /ch15/reset_safety는 std_srvs/srv/Trigger; integrated_mission_v2는 auto_start=false, READY 확인 후 시험기만 start/cancel, 자동 reset 금지. /tf_static은 map→base_link. 기본 Mock에 Gazebo /clock을 만들지 않습니다.

G05 주입은 별도의 Mock 세션에서 **publisher만** /ch16/injection/scan_in으로 remap, relay가 /scan 단독 발행 BE/V/1. 안전 제어 토픽 remap 금지. [S04 실측](../evidence/g05_v2_relay_receipt.json).

시간: source steady와 receive monotonic의 clock domain을 구분; ROS stamp는 sensor/TF/epoch용; UTC는 추적용. 서로 다른 clock domain으로 elapsed를 계산하지 않습니다. [14열 logger](../ros2_ws/src/ch16_metrics/ch16_metrics/metric_logger.py) 참조.
