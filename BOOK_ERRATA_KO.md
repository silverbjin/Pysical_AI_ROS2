# 도서 실습 정오표 — Ch01~Ch14 (W10 R23 인수 후보)

이 문서는 출판사 3교 교정본과 실제 저장소 사이에서 확인한 필수 기술 차이를 설명한다. 인수 후보 브랜치의 수정 사항이며 전체 W10 승인 및 독자 저장소 배포는 아직 완료되지 않았다. 원고 원본을 복제하지 않는다. 실습 명령은 링크의 가이드를 우선한다. 기존 성공 범위를 확장하거나 미검수 항목을 PASS로 표시하지 않는다.

| 원고 절 | 수정할 기술 사항 | 독자 실행 경로 / 현재 범위 |
|---|---|---|
| 6.5 (195~196쪽) | 원고의 0.2m Y-Z 사각형 및 compute_cartesian_path 예시는 현재 구현과 다르다. 실제 Pilz PTP 준비 후 0.04m X-Z 네 LIN 구간, 계획/실측 FK 직선도 및 폐합 검수. | [6.5 가이드](Ch06/docs/LAB_6_5_GUIDE_KO.md), mock 전용. |
| 7.7 (237~244쪽) | 본문 move_arm의 Constraints/Goal 전송과 named target은 생략된 개념 골격이고 고정 좌표·sleep만으로 파지를 검증할 수 없다. 실제 G01 목표 수용은 계획·파지·배치 미션 전체 성공이 아니다. 243쪽 실행 예시와 244쪽 완료 주장도 정정 대상으로 보존한다. | [7.7 가이드](Ch07/docs/LAB_7_7_GUIDE_KO.md): 기본은 R21 계획 전용 3/3 및 별도 그리퍼 검수 범위. 과거 G01·전체 물리 미션 BLOCKED 이력 유지; 자동 집기·운반·배치는 심화 구현 과제. |
| 8.4 (260~267쪽) | 현재 ReachEnv는 6DOF, 관측 18, 행동 6. 목표는 마지막 3개([15:18]), [6:9]는 속도 일부. | [8.4 가이드](Ch08/docs/LAB_8_4_GUIDE_KO.md). R10 시연 출력 수정, 실제 수정본 GUI는 미검수. |
| 10.4 (339~342쪽) | thigh/calf 각 0.25m, URDF pitch 원점 +1.2/-2.4rad. IK는 도달 불가 시 None; clamp 성공으로 처리하지 않는다. | [10.4 가이드](Ch10/docs/LAB_10_4_GUIDE_KO.md). 별도 L4 인수 범위만 재사용. |
| 11.2 (369~371쪽) | /imu/data_raw BEST_EFFORT, header.stamp dt, /imu/rpy_filtered 진단. alpha .98은 보편 최적값이 아니다. | [11.2 가이드](Ch11/docs/LAB_11_2_GUIDE_KO.md). |
| 11.3 (372~375쪽) | **E1: LiDAR 경고는 자동 비상 정지가 아니다.** /lidar_safety/status의 OBSTACLE/CLEAR/UNKNOWN/STALE JSON 진단이며 /cmd_vel을 발행하지 않는다. | [11.3 가이드](Ch11/docs/LAB_11_3_GUIDE_KO.md). 실제 안전 장치 대체 금지. |
| 11.4 (376~379쪽) | EKF 30Hz, /simulation/odom→/odom/raw 및 /imu/data_raw→/odom. 교육용 EKF 별도. 보정된 실제 엔코더·슬립 추정 아님. | [11.4 가이드](Ch11/docs/LAB_11_4_GUIDE_KO.md). |
| 11.6 (384~386쪽) | 센서 timestamp·frame·TF gate, /scan_stabilized, profile은 검증된 성능 최적값 아님. | [11.6 가이드](Ch11/docs/LAB_11_6_GUIDE_KO.md). |
| 11.7 (387~393쪽) | 공식 Nav2 CLI 15초/transient local 저장 경로. 자동 탐사·완전 지도·재로딩 및 Nav2 주행 성공과 다름. | [11.7 가이드](Ch11/docs/LAB_11_7_GUIDE_KO.md). |
| 12.2 (397~400쪽) | packaged MJCF 사용, 각속도 qvel[3:6], 관측31과 50Hz 계약. | [12.2 가이드](Ch12/docs/LAB_12_2_GUIDE_KO.md). |
| 12.3 (403~407쪽) | 관측 요약 45가 아니라 48. 몸체 선/각속도, 중력, 명령, 관절 위치 잔차·속도, 행동 이력. | [12.3 가이드](Ch12/docs/LAB_12_3_GUIDE_KO.md). |
| 12.4 (408~413쪽) | 실제 학습/재생은 manifest와 번들 경로를 검증한다. 짧은 학습/재생은 안정 보행 성능 보장이 아니다. eval 간격은 총 전이 수. | [12.4 가이드](Ch12/docs/LAB_12_4_GUIDE_KO.md). |
| 12.5 (416~417쪽) | 거리/sin/cos 3개로 관측 명령 슬롯 대체, 총48. | [12.5 가이드](Ch12/docs/LAB_12_5_GUIDE_KO.md). |
| 12.6 (420~425쪽) | 실제 5m, 16/32 rays, obs64/80, 장애물 mask, 근접 페널티 및 충돌 판정. | [12.6 가이드](Ch12/docs/LAB_12_6_GUIDE_KO.md). 학습 성공 미입증. |
| 12.7 (430쪽) | 몸체 외력은 xfrc_applied[base_id,:3]이며 qfrc_applied는 일반화 힘(nv). 적용 후 해제. | [12.7 가이드](Ch12/docs/LAB_12_7_GUIDE_KO.md). |
| 12.8 (431~436쪽) | 이름 기반 FR/FL/RR/RL, 관측48·행동12, 실제 잔차 위치 명령·50Hz sim time, NumPy 1.26.4 ROS 환경 분리. 이미지 ABI는 별도 선택 진단. | [12.8 가이드](Ch12/docs/LAB_12_8_GUIDE_KO.md). 새 BookQA ROS ABI 미검수. |
| 13.2 (443~447쪽) | 실제 관절20(12+6+2), 위치 인터페이스. 원고의 18축 및 다리 effort는 설계 예시이며 이 실행 계약이 아니다. | [13.2 가이드](Ch13/docs/LAB_13_2_GUIDE_KO.md). |
| 13.3 (447~451쪽) | 50Hz 기립 기준 위치 명령, WALK 거부, lifecycle/측정 arm-safe/rollback, Pick dry-run 프로토콜. RT deadline/BT/PPO/MoveIt/실제 파지 보장 없음. | [13.3 가이드](Ch13/docs/LAB_13_3_GUIDE_KO.md). |
| 13.4 (451~456쪽) | 촬영 시각 TF의 odom 변환, 유효·freshness 조건. fixture 기하와 YOLO 의미 검증 분리. 기립 중 두 관절 추적은 선택; 이동 중 항상 정확한 위치·파지 보장 아님. | [13.4 가이드](Ch13/docs/LAB_13_4_GUIDE_KO.md). |
| 13.8 (473~475쪽) | 필수 범위는 Level2 Basic 이동·관측·종료. full pick/return/place, 10회90%,120초를 검증된 실습으로 주장하지 않는다. | [시작 가이드](Ch13/docs/START_HERE_13_8_KO.md). |
| 14.7~14.9 (506~514쪽) | 저장소 14.7 CPU Docker, 14.8 PPO→ONNX/Shadow, 14.9 보조 CPU headless 검수. 임의 zero fill 금지, 정확한 48/12 계약, GPU/TensorRT/HW 신규 검수 없음. | [14.7](Ch14/docs/LAB_14_7_GUIDE_KO.md), [14.8](Ch14/docs/LAB_14_8_GUIDE_KO.md), [14.9](Ch14/docs/LAB_14_9_GUIDE_KO.md). |
| 6.2 (177~183쪽) | 실제 KDL timeout 0.005s, position_only_ik 미설정. 원고 0.05s/위치 전용 예시 및 없는 audit 스크립트는 현재 실행 계약이 아니다. | [6.2 가이드](Ch06/docs/LAB_6_2_GUIDE_KO.md). 솔버 비교 실측 별도. |
| 6.3 (184~189쪽) | Ch06 모델과 SRDF의 실제 관절·체인을 사용하고 기존 설정은 덮어쓰지 않는다. 고정 virtual joint 및 ACM은 모델에 맞게 검토한다. | [6.3 가이드](Ch06/docs/LAB_6_3_GUIDE_KO.md). Setup Assistant GUI 미인수. |
| 6.6 (198~201쪽) | 실제 Gazebo_moveit.launch.py와 통합 CI 실행기 사용. hello_moveit 실행명 및 mock 전용 hello_node를 Gazebo 경로로 혼용 금지. | [6.6 가이드](Ch06/docs/LAB_6_6_GUIDE_KO.md). 기존 CI 최대 관절 오차 0.041380rad, GUI/destructor 별도. |
| 7.2 (211~214쪽) | 실제 RGB-D 모델, 월드 Sensors 한 개, Gazebo image→ROS image_raw remap, camera_link native cloud→optical TF. 30Hz 설정은 성능 보장 아님. | [7.2 가이드](Ch07/docs/LAB_7_2_GUIDE_KO.md). 기존 기하 검수 범위만 재사용. |
| 7.6 (232~236쪽) | 두 prismatic 관절 joint_finger1/2, 0.005/0.020m, gripper_group_controller/FJT, 결과·피드백 순차 확인. 단일 0.08m 목표·과도한 마찰 및 침투 권고는 현재 모델의 계약 아님. | [7.6 가이드](Ch07/docs/LAB_7_6_GUIDE_KO.md). R12 독자 headless 개폐 및 정상 종료 scoped PASS, 실제 물체 파지·힘 제어 미검수. |
| 8.2 (249~253쪽) | 축약 MJCF의 grid 정의 누락: 저장소의 완전한 hello_mujoco.xml 및 실제 run_mujoco.py 경로를 사용한다. | [8.2 가이드](Ch08/docs/LAB_8_2_GUIDE_KO.md). 기존 공 낙하 범위만 재사용. |
| 8.3 (254~259쪽) | 3DOF 관측12/행동3, 실제 0.01s×10=0.10s(10Hz), ctrl/gear/실제 토크 구별. 전역 RNG 및 시각 표적 한계 보존. | [8.3 가이드](Ch08/docs/LAB_8_3_GUIDE_KO.md). API 범위와 성능 별도. |
| 8.5 (268~272쪽) | 실제 calculate_reward: 거리1.0, 제어0.01, 변화량0.05, 접촉0.01, 보너스10, distance 실제 반환. 이전 누락 및 가짜 0.0 성능 이력 보존. | [8.5 가이드](Ch08/docs/LAB_8_5_GUIDE_KO.md). 신규 학습 없음. |
| 7.4 (218~225쪽) | 실제 vision_basics, PointStamped의 원본 header 및 contour 면적(px²), validity Bool. BEST_EFFORT 손실 방지/HSV 조명 불변/최대 면적=최근접을 보장하지 않는다. | [7.4 가이드](Ch07/docs/LAB_7_4_GUIDE_KO.md). 정상 디코딩 프레임 validity 및 freshness 범위. |
| 7.5 (226~232쪽) | 실제 PointStamped→/camera/target_3d_base; depth 누락 고정 0.5m 금지, 촬영 시각 TF 및 depth/K/프레임 검증. 관측 표면점과 물체 origin 구분. | [7.5 가이드](Ch07/docs/LAB_7_5_GUIDE_KO.md). 2mm 및 파지 성공 보장 없음. |
| 11.1 (364~368쪽) | 교육 명령 적분과 Gazebo 관측 분리. 고정 slip_factor=0.9 및 0.2초 명령 expiry는 물리 슬립 추정·실제 정지시간 보증 아님. | [11.1 가이드](Ch11/docs/LAB_11_1_GUIDE_KO.md). 기존 BookQA 119 odom 실측 범위 재사용. |
| 6.1 (173–176쪽) | 원고 배열 seed/in-place 대신 실제 scalar seed와 별도 배열, 출력 degree/반환 rad, 1번 .5m×2와 4번 1m×2 분리. pinv 및 None의 한계. | [가이드](Ch06/docs/LAB_6_1_GUIDE_KO.md). 신규 runtime PASS 없음. |
| 6.7 (201–205쪽) | rank/정방 det 구분, DLS와 TRAC-IK 구별, Servo 보호와 일반 planner 구분. ACM은 padding이 아니며 고정 여유·timeout·유일한 제어 해법 보장 금지. | [가이드](Ch06/docs/LAB_6_7_GUIDE_KO.md). 신규 runtime PASS 없음. |
| 7.1 (207–210쪽) | 광선+TF만으로 깊이 복원 불가. 실제 pixel/area·validity·depth/K/TF 인터페이스, 목표 후보와 파지 및 visual servoing 구분. | [가이드](Ch07/docs/LAB_7_1_GUIDE_KO.md). 신규 runtime PASS 없음. |
| 10.1 (319–324쪽) | 원고 /joint_commands JointState와 0.20m 링크는 개념 골격이다. 실제 100/50Hz 독립 진입점, 소문자 joint 12개 Float64 위치 명령, 측정 /joint_states. HIP_X=.25m, HIP_Y=.10m, lateral=.05m, thigh/calf=.25m, 원점 pitch +1.2/-2.4rad. ZMP는 지지면 수평축 전도 모멘트가 0인 점이며 단순 힘 평형이 아니다. 타이머는 실시간 보증 아님. | [가이드](Ch10/docs/LAB_10_1_GUIDE_KO.md). 기존 L4 범위 유지. |
| 10.2 (324–329쪽) | 기본 GaitPlanner는 trot/walk/pace를 제공하며 get_leg_states()는 다리별 (구간 정규화 phase,is_swing) dict를 반환한다. False=stance 명령; 원고 contacts/phases 쌍 및 True=stance와 혼용 금지. FL/FR/RL/RR walk offsets [0,.5,.75,.25]. 시간은 modulo 갱신. duty만으로 실제 접촉 개수/비행을 보증하지 않는다. 확장 gait는 별도 구현 및 기존 검수 범위만 재사용. | [가이드](Ch10/docs/LAB_10_2_GUIDE_KO.md). 기존 L4 범위 유지. |
| 10.3 (329–335쪽) | generate의 결과는 body 발끝 목표이며 IK 앞에서 hip 원점을 뺀다. 실제 generate_stance(nominal_pos,velocity_cmd,stance_phase,T_cycle,duty_factor) 및 stance_depth, swing 높이는 두 구간 cycloid이며 sin(pi*s)와 다르다. 기본 높이 .05m/stance_depth -.30m; test_trajectory.py는 별도 .10m/100샘플 예제, midpoint z=-.20m. 상대 swing 끝점 속도는 실제 무슬립이나 stance 경계 속도 연속성 보증이 아니다. | [가이드](Ch10/docs/LAB_10_3_GUIDE_KO.md). 기존 L4 범위 유지. |

| 2.1 (32–37쪽) | 노드는 그래프의 논리적 실행 단위이며 프로세스와 1:1이 아니다. 노드 분리 자체는 장애 격리/물리 안전을 보증하지 않는다. 현재 timer_period=1.0, 로그 전용, battery 포화 0, 종료 시 rclpy.ok() 조건. 기존 두 패키지를 새로 생성하지 않는다. SingleThreadedExecutor에서 콜백이 직렬 처리된다는 뜻이며 DDS 스레드까지 하나라는 뜻은 아니다. | [가이드](Ch02/docs/LAB_2_1_GUIDE_KO.md). 기존 실행 범위 유지. |
| 2.2 (37–43쪽) | CLI pub/service 인수는 YAML이며 JSON은 그 일부 문법이다. 노드 미발견·hz 미수신·정상 cmd_vel에도 미동작은 단독 원인 확정이 아니다. 동일 domain, discovery, 타입/QoS, 구독·제어권·정지 상태를 순서대로 확인한다. 키보드와 CLI 발행을 동시에 하지 않는다. turtlesim 전용 실습. | [가이드](Ch02/docs/LAB_2_2_GUIDE_KO.md). 기존 실행 범위 유지. |
| 2.3 (43–47쪽) | 실제 0.5초/2Hz, Twist x=2.0 wz=1.0, Pose subscription과 정상 종료 경로. QoS depth10은 KEEP_LAST history 범위이며 지연 상한/안전 보증이 아니다. reliable 재전송·리소스 제한 때문에 publish가 항상 비차단·무손실인 것은 아니다. 가벼운 콜백은 부하를 줄이지 유실을 제거하지 않는다. 단순 토픽 순환은 폐루프 제어 알고리즘이 아니다. | [가이드](Ch02/docs/LAB_2_3_GUIDE_KO.md). 기존 실행 범위 유지. |
| 2.7 (62–67쪽) | 실제 generate_launch_description 소문자 함수, ROS 2 Python 외 XML/YAML frontend도 존재. 실제 remap_test는 한쪽만 변경하여 의도 미동작, remap_fixed는 양쪽 이름 복구 및 구독자 포함. 토픽 이름 일치가 주파수 동기화는 아님. OnProcessStart는 준비 완료가 아니고 실제 spawn client는 5회×1초 discovery 및 응답 5초 제한을 둔다. | [가이드](Ch02/docs/LAB_2_7_GUIDE_KO.md). 기존 실행 범위 유지. |
| 2.8 (67–70쪽) | 실제 String video_stream 1Hz BEST_EFFORT/KEEP_LAST1/VOLATILE과 subscriber reliability 비교. Reliable은 모든 메시지 전달·시간 보장 아님; BEST_EFFORT도 언제나 더 빠르다고 보장하지 않는다. KEEP_ALL은 middleware 리소스 제한 적용. Transient Local late join은 호환 durability와 history 필요. Deadline/liveliness 이벤트는 고장 원인·비상 정지를 자동 확정하지 않는다. AUTOMATIC liveliness는 각 메시지에 heartbeat 첨부라는 뜻이 아니며 이 실습은 해당 이벤트를 구현하지 않는다. | [가이드](Ch02/docs/LAB_2_8_GUIDE_KO.md). 기존 실행 범위 유지. |

## R15–R16 추가 정오표

| 원고 절 | 수정할 기술 사항 | 독자 실행 경로 |
|---|---|---|
| 3.1 (74–75쪽) | 1개 가동 관절/2링크 예시, 현재 관성 중심과 대각 값 사용. | [가이드](Ch03/docs/LAB_3_1_GUIDE_KO.md) |
| 3.2 (76–79쪽) | 2개 가동 관절과 고정 EE, 링크 4개. RViz Fixed Frame은 물리 고정 아님. | [가이드](Ch03/docs/LAB_3_2_GUIDE_KO.md) |
| 3.5 (87–89쪽) | 정적 URDF visual/collision 형상과 Xacro를 구분한다. | [가이드](Ch03/docs/LAB_3_5_GUIDE_KO.md) |
| 3.7 (97–98쪽) | 원고 축약 LaunchDescription에 bridge 누락. 현재 전체 launch를 사용한다. | [가이드](Ch03/docs/LAB_3_7_GUIDE_KO.md) |
| 3.8 (99–102쪽) | E1: 실제 ROS /joint1/cmd_pos, /joint2/cmd_pos. Gazebo /model/my_robot/joint1/cmd_pos 등; YAML ros/gz 이름 분리, 50Hz 설정. | [가이드](Ch03/docs/LAB_3_8_GUIDE_KO.md) |
| 3.9 (103–106쪽) | E1: 현재 teleop publisher 경로 사용. Q 종료는 물리 정지/목표 취소 보장 아님. | [가이드](Ch03/docs/LAB_3_9_GUIDE_KO.md) |
| 4.1 (108–111쪽) | 회전·병진 변환, map/odom 연속성 및 TF 단일 부모/보간 범위 구분. | [가이드](Ch04/docs/LAB_4_1_GUIDE_KO.md) |
| 4.5 (125–129쪽) | Ch03 model 인자·실제 설치 파일·ParameterValue 사용. Mock JointState와 물리 상태 구분. | [가이드](Ch04/docs/LAB_4_5_GUIDE_KO.md) |
| 4.6 (130–135쪽) | E1: 실제 empty 세계 joint_state remap, two_dof_arm.urdf.xacro/display.rviz. 관절 TF만으로 전체 base pose나 넘어짐을 동기화하지 않는다. | [가이드](Ch04/docs/LAB_4_6_GUIDE_KO.md) |
| 5.1 (143–148쪽) | 기존 manipulation_basics 재사용. 4축 position 명령/position·velocity state, open_loop_control:true, 그리퍼는 미구동 설정. | [가이드](Ch05/docs/LAB_5_1_GUIDE_KO.md) |
| 5.4 (157–162쪽) | effort는 미선언, 빈 velocity의 0.0 출력은 측정값 아님. joint 이름과 index, 0.5rad 단위. | [가이드](Ch05/docs/LAB_5_4_GUIDE_KO.md) |
| 5.5 (162–167쪽) | E1: 패키지 루트 rviz/manipulation.rviz. 전체 pose/무지연 보장 없음. 늦은 description 수신 시 Transient Local 확인. | [가이드](Ch05/docs/LAB_5_5_GUIDE_KO.md) |
| 5.6 (167–171쪽) | E1: 현재 50Hz ROS clock, 3초 시작 ramp/실측 오차 gate 유지, 원고 축약 wall-time 노드로 대체 금지. use_sim_time:=true. | [가이드](Ch05/docs/LAB_5_6_GUIDE_KO.md) |
| 14.8 (가이드) | E1: Bash 줄 연결 역슬래시 4곳을 단일 문자로 교정. 기존 6개 파라미터 및 enabled=false 유지. 실제 ROS는 미실행. | [가이드](Ch14/docs/LAB_14_8_GUIDE_KO.md) |

## R18 Ch14 추가 정오표

| 원고 절 | 실제 실행 기준 | 독자 실행 경로 |
|---|---|---|
| 14.1 (477–482쪽) | CPU/명시 CUDA·실제 device와 forward 전용 시간 구분. 예상 성능 아님. | [가이드](Ch14/docs/LAB_14_1_GUIDE_KO.md) |
| 14.2 (482–486쪽) | CPU ORT lock, opset13, 고정 shape/hash. 미학습 MLP·semantic FAIL 보존. | [가이드](Ch14/docs/LAB_14_2_GUIDE_KO.md) |
| 14.3 (486–492쪽) | ORT/OpenVINO CPU FP32. TensorRT/FP16/INT8 미구현·선택 범위. | [가이드](Ch14/docs/LAB_14_3_GUIDE_KO.md) |
| 14.4 (492–496쪽) | 빈 메시지 템플릿이 아닌 실제 detector, RGB+Depth+CameraInfo/신선도/worker 종료. | [가이드](Ch14/docs/LAB_14_4_GUIDE_KO.md) |
| 14.5 (496–500쪽) | confidence_threshold/iou_threshold, atomic validator, 승인 registry swap terminal. | [가이드](Ch14/docs/LAB_14_5_GUIDE_KO.md) |
| 14.6 (500–506쪽) | CPU A/B/C, monotonic/ROS age 구분. Jetson/GPU 예시와 실제 CI 구분. | [가이드](Ch14/docs/LAB_14_6_GUIDE_KO.md) |

## R19 Ch08 추가 정오표

| 원고 절 | 기술 정정 및 필수 범위 |
|---|---|
| [8.1](Ch08/docs/LAB_8_1_GUIDE_KO.md) (246–249쪽) | agent.learn(state,action,reward,next_state)는 설명용 의사코드이며 SB3 API가 아니다. Gymnasium의 terminated와 truncated를 구분하고 둘 중 하나면 새 에피소드로 전환한다. 3DOF 12/3과 6DOF 18/6, ROS 불필요, 전역 RNG 한계. |
| [8.6](Ch08/docs/LAB_8_6_GUIDE_KO.md) (273–277쪽) | 원고 100만 스텝과 현재 full 200만은 다르다. 기본 256-step smoke, 300-step TimeLimit, 6DOF, 독립 저장/재로드 경로 사용. 버전 제약은 셸에서 인용한다. PPO clipping은 모든 정책 변화량의 절대 상한이나 수렴 보장이 아니다. |
| [8.7](Ch08/docs/LAB_8_7_GUIDE_KO.md) (278–280쪽) | 현재 smoke_runs의 tb 로그와 실제 거리 평가를 사용한다. PPO 0/10 성능 FAIL 유지. 이벤트 파일 생성과 브라우저 확인 분리. rgb_array 렌더링 미구현으로 RecordVideo는 BLOCKED, 핵심 평가와 별도의 선택 확장. |
| [8.8](Ch08/docs/LAB_8_8_GUIDE_KO.md) (280–283쪽) | reset 내부에서 직전 랜덤화 배열을 다시 복사하면 배율이 누적된다. 원본을 초기 한 번 저장하는 설계 과제이며 현재 랜덤화/지연 미구현. 실제 수치 필터 clip/EMA/latch와 물리 안전 구분. |

## 검수 및 배포 한계

- 원고의 전체 의미 검수와 실제 출판사 반영은 진행 중이다. 이 정오표는 이미 확인한 오류를 독자에게 알리기 위한 후보이며 원고 전체의 합격을 뜻하지 않는다.
- 모델과 영상·외부 자산은 명시된 취득 절차 및 권리를 확인한다. 해시는 재배포 허락이 아니다.
- 실물 안전 기능과 시뮬레이션 실습을 구분한다. 과거 오류, 종료 RED, 선택 범위 미검수는 원본 기록에 남긴다.


## R20 Ch09 원고 대조 및 독자 실행 정정 (2026-12-11)

- 9.1: 현재 URDF/Xacro의 12 회전/5 고정 관절, 18 링크, 총 12kg을 사용한다. 본문 질량 예시는 현재 모델값과 구분한다. thigh/calf 영점 원점 pitch가 다르다.
- 9.2: 실제 Xacro property `hip_min`/`hip_max`, 설치 share 경로를 사용한다. 다른 장 패키지의 RViz 설정 참조는 Ch09 자체 경로로 수정했다.
- 9.5: 현재 `simulation.launch.py`의 `use_sim_time=True`는 명시 설정이다. 기본 경로와 대안 런치는 동시 실행하지 않는다. 런치/GUI/브리지 의존성을 선언했다. 실제 GUI 재검수는 별도 증거를 참조한다.

원고 95/110 targeted 검토, 15개 남음. 원고 원본 전체 재해시는 하지 않았다. 기존 물리 모델 및 이전 실패 이력은 변경하지 않았다.


## W10 Ch07 §7.7 교육 범위 정정 (저자 지시 2026-12-11)

- 3교 인쇄면 237–244쪽: 제목을 「인식 기반 조작 파이프라인 설계와 계획 검증」으로 변경. 기존 전체 자동 집기/이동/배치 완료 표현을 삭제하고 아래 문안으로 대체할 것을 요청한다. 본문 상태 머신은 심화 설계 예시로, 실제 구현된 Basic은 RGB-D→3D→G01→MoveIt plan_only에서 종료한다. 7.6 독립 그리퍼 개폐는 실제 검수된 별도 실습이다.
- 대체 문안: 본 절은 인식된 목표의 좌표와 시각을 검증하고 MoveIt으로 pregrasp·approach·grasp 후보를 각각 계획한다. 계획 성공은 실제 팔이나 물체 이동을 보증하지 않는다. 별도 그리퍼 실습에서는 두 손가락 관절의 Action 결과와 피드백을 확인한다. 자동 파지·운반·배치는 심화 프로젝트이며 현재 물리 통합은 미완성이다. 물체 접촉·관절 제한·충돌·정지·실패 복구 기준을 충족한 경우에만 실제 조작 성공으로 판정한다.
- 원고의 move_arm/로그만 남기는 named target/단일 gripper_joint/sleep 예시는 실행 성공 예제로 배포하지 않는다. 실제 코드와 가이드는 Ch07 Basic 경로를 참조한다. 기존 충돌·기구학 실패를 해설로 보존한다. 실제 출판사 조판 수정 확인은 별도 HOLD이며 원본 PDF 자체를 수정하지 않았다.


## W10 R21 — 잔여 15개 행 집중 교정 (2026-12-11)

### Ch09/9.3 — 인쇄쪽 294–296
실제 thigh/calf 길이 .25m, 질량 .70/.50kg, 관성 원점 z=-.05m와 충돌 중심 z=-.125m를 구분한다. 균일 밀도 및 물리적 완벽성은 보장하지 않는다.

### Ch09/9.6 — 인쇄쪽 305–310
실제 hip=0, thigh=-.6, calf=+1.2rad, 10Hz. 최초 12관절 실측 후 6초 smoothstep. hip P/D/I=20/1/.1, thigh·calf=70/2/.1. 본문 PD/부호/100Hz 설명 정정.

### Ch09/9.7 — 인쇄쪽 310–314
ROS cmd_pos에는 /0/이 없고 Gazebo 쪽에만 있다. sine 중심 -.6, 진폭 .3rad, 요청 100Hz. JointState 이름으로 대응, stand_up 동시 실행 금지.

### Ch09/9.8 — 인쇄쪽 315–318
현재 9.5 기본 launch use_sim_time=True. base_footprint 및 실제 관절 이름·축을 확인한다. R20 12관절/4 foot TF 증거만 인정, 외란·동적 미끄럼 미검수.

### Ch10/10.5 — 인쇄쪽 342–346 (집중)
본문 미정의 변수와 문자열 R 판정(RL 포함), IK 실패 임의 자세 적용은 개념 예시. 실제 trot_controllerFSM, G08 프로파일 gait_period .8, step_height .07, crouch .06, x_bias .15 및 저속 .05m/s부터 확인.

### Ch10/10.6 — 인쇄쪽 346–353
위상표와 실제 중립 자세 전환을 구분. /set_gait my_robot_interfaces/srv/SetGait 요청 및 실제 적용 상태 확인. pace/bound/crawl 독립 동적 성능 미검수.

### Ch10/10.7 — 인쇄쪽 353–359
본문 문자열 인덱싱 및 /joint_commands JointState 예시는 실제 계약 아님. quadruped_controller_ros2 50Hz, 12 Float64 cmd_pos, .5초 명령 만료 및 파라미터 검증. 명령 적분 odom은 실측 이동과 다르다.

### Ch10/10.8 — 인쇄쪽 359–361
bridge 12 Float64 계약과 G08 프로파일 사용. 무명령 STAND와 제자리 보행 구분. .5m/s 고속·10/50N 외란 성공 보장하지 않으며 기존 FAIL/HOLD/NOT_RUN 유지.

### Ch13/13.1 — 인쇄쪽 439–442
통합 구조는 설계 해설. 기존 ch13_robot_description/ch13_control MuJoCo fixture 및 Gazebo 실패를 분리. 독자 Basic은 START_HERE_13_8_KO.md 우선, 전체 MoveIt 파지 성공을 주장하지 않는다.

### Ch13/13.5 — 인쇄쪽 457–461
범용 Nav2 설명과 실제 reuse gateway TwistStamped·fail-stop·정착 검증 구분. G1/G2 실패 실험은 역사 자료. 독자는 LAB_13_5_REUSE_GUIDE_KO.md 및 START_HERE_13_8_KO.md 우선. R5 및 Basic 범위를 확대하지 않는다.

### Ch13/13.6 — 인쇄쪽 462–467
MoveItPy plan().execute()는 개념 예시. 실제 GetMotionPlan/GetCartesianPath, fraction=1 및 trajectory 검증 사용. collision padding 0 또는 ACM 무조건 해제 금지. M4 20g lift>=9cm, hold>=2sim s, 상대편차<=2cm, 접촉>=90%는 과거 해당 scope만 인정. Basic은 MoveIt 미실행.

### Ch13/13.7 — 인쇄쪽 467–472
배터리 조건 FAILURE는 다음 가지 실행을 유발할 수 있고 자동 취소 보장 없음. 안전 중단 가지·cancel/settle·latch 우선. mock과 실제 정상/저전압/held-cancel 분리. Basic navigate/find/finish만 인정.

### Ch13/support/LAB_13_5_REUSE_GUIDE_KO.md — 인쇄쪽 457–461 (연계)
upstream 94개 고정 해시와 verify-only 사용. 최신 START_HERE 우선, 반복 빌드 불필요. 예전 feature branch/저자 경로는 역사 기록.

### Ch13/support/LAB_13_5_REUSE_R2_GUIDE_KO.md — 인쇄쪽 457–461 (연계)
저자 Windows 절대경로를 현재 Git checkout root로 변경. R2는 지원 자료이며 독립 필수 실제 실행으로 중복 집계하지 않는다.

### Ch13/support/LAB_13_8_SYSTEM_VALIDATION_GUIDE_KO.md — 인쇄쪽 472–475 (연계)
전체 미션·지표는 과거 개발 범위. 독자 Basic은 START_HERE_13_8_KO.md 우선. 10/10은 검사 항목이지 독립 미션 성공 10회가 아니다. 과거 actuator/lease 재생 금지.

PDF 색인 페이지 본문을 대조했다. 원본 PDF 신규 raw SHA 재검증 및 출판사 교정본 실반영은 미확인이다. 지원 문서 3개는 관련 본문과 독자 명령 계약만 대조한다.

## W10 R23 — 출판사 교정 전달 및 배포 판정

- 기존 110행 집중 대조와 본 정오표를 전달 대상으로 사용한다. 실제 반영된 교정 PDF의 동일 페이지 또는 출판사 교정 확인표를 대조하기 전 출판사 반영 완료로 표시하지 않는다.
- 7.7 기본 실습은 R21 실제 계획 전용 3/3, 모터 goal 0 및 별도 그리퍼 기능이다. 실제 자동 파지·운반·배치 성공으로 서술하지 않는다. 원고 237–244쪽의 완료 주장 정정.
- 12.8 신규 CPU 모델 2048 transition의 두 엔진 50Hz 연동은 기능 smoke 범위이며 학습 수렴·보행 성능과 구분한다.
- Ch14 G07 원본은 저자 PC 해시 일치 확인 2/2. 독립 백업, 승인된 영구 독자 취득 URL 및 권리 승인과 구분한다. Ch11/Ch12 재사용·파생 코드, YOLO, COCO, scene/texture 권리 검토 유지.
- [R23 검수 및 배포 사전 감사](docs/reports/book_wsl2_reproducibility/W10_R23_SOURCE_RIGHTS_DEPLOY_PREFLIGHT_RECEIPT.json). 실제 원고 반영·신규 runtime·최종 인수 또는 공개 배포 완료를 의미하지 않는다.

## W10 R26-CODE — 신규 실제 실행 확인 (부분)

- **1.5.2 (21쪽, PDF 47페이지)**: 패키지 생성 명령과 옵션 설명의 `--node_name`을 `--node-name`으로 수정한다. BookQA Ubuntu 24.04.5 / Jazzy ros2pkg 0.32.14에서 원래 옵션은 인식 실패(RC 2), 옵션만 수정한 명령은 패키지 생성(RC 0), colcon 빌드 및 생성 노드 실행(`Hi from my_robot_controller.`) 성공. [코드별 신규 실행 기록](docs/reports/book_wsl2_reproducibility/BOOK_CODE_EXECUTION_MATRIX.json)의 임시 ID `CH01-S05-P0021-C001` 참조. 원고 색인 본문 기준이며 PDF 원본 해시/시각 확인, 기존 54건 DOCX 대조 및 전체 절 신규 인수는 HOLD. 기존 교정 및 이력은 보존한다.


## W10 R26-CODE — 원본 확보 후 신규 실행 중간 교정 (2026-12-12)

원본 PDF/DOCX 해시 일치 및 54개 위치 확인. 전문 후보 추출만 완료, 전수 실행·출판사 반영·A08 미완료. 기존 이력 유지.

- ADD-04 (17쪽): 공식 examples clone에 `--branch jazzy` 지정. Rolling 기본 clone 빌드 실패, Jazzy 의존성 검사 및 22개 패키지 빌드, 새 overlay 발행 3회 확인. 최초 200초 제한 및 공식 publisher 종료 RC254/Traceback 보존. 설치 전체 재검수 아님.
- KEEP 01 (21쪽): `--node-name` 수정 유지. 실제 생성/빌드/실행 성공, 원본 해시 및 페이지 확인 완료.
- ADD-01 (25쪽): 종료 로그 및 shutdown 호출을 `rclpy.ok()`로 보호. 원본 heartbeat 후 중복 종료 RC1, 수정 후 정상 RC0.
- REVISE 02 (58–59쪽): 원본과 이전 콜백 그룹 수정안 모두 단일 취소 시험 성공. 음수 주기 수락 및 종료 실패는 두 형상 모두 재현. 현재 저장소 서버의 입력 검증 및 종료 경로로 교정안 보완; 모든 동시성 조건의 성공 보장 아님.
- ADD-02 (60–61쪽): 서버 부재 대기 제한 및 정상 종료 경로를 검증된 저장소 클라이언트와 일치시킨다. 원본 7.5초 이상 대기 후 중단, 저장소 5.636초 오류 보고 및 RC0; 정상 결과 양쪽 성공.
- 175–176쪽: 독립 IK 원고 예제 48회 반복, 0.960mm 오차. 기본 예제 불필요 수정 금지.
- 16/25/34/42번: Python 주석, 셸 인수, 우측 다리 판정, MuJoCo 외력 API의 오류·교정 방향 부분 확인. 전체 대응 실습 미검수로 HOLD.
- KEEP 22 (251쪽): 실제 grid 재질 누락으로 XML 로드 실패. 저장소 수정 모델 250 step, 0.5s 물리 실행 성공. Viewer는 별도.
- REVISE 32 (327–329쪽): 독립 원고 GaitPlanner의 배열 반환은 자체 소비 코드와 정상 동작. 저장소 dict 반환 및 정규화 위상과 혼용하지 않도록 구분한다. 물리 접촉 미검수.
- ADD-03 (334쪽): `test_trajectory.py`에 `import numpy as np` 추가. 원본 NameError, 수정 50 샘플 PNG 렌더링 성공(Agg, 실제 WSLg 창 미검수).
- 314쪽 rqt_plot 캡처에 `/0/` 포함 관절 토픽 표시 확인. 기존 교정 30번에 화면-본문 일치 검수 추가, 최종 교정 판정 HOLD.

신규 실행 증거: BOOK_CODE_EXECUTION_MATRIX.json. 기존 54건 KEEP 2 / REVISE 2 / WITHDRAW 0 / HOLD 50, ADD 4(범위 한정 포함). 최종 교정 건수 미확정.


## W10 R26-CODE 개정 — 기존 검수 증거 재사용 기반 교정 검토 (2026-12-12)

사용자 승인에 따라 전체 신규 재실행 계획을 철회한다. 569 후보는 누락 방지 체크리스트이며 실행 합격률의 분모가 아니다. 기존 17 신규 실행 단위와 110행 역사 기록을 유지한다. 기존 54 교정 방향 재검토 KEEP 39 / REVISE 15 / WITHDRAW 0, 추가 8(이전 신규 확인 4 + 이번 정적 대조 4), 현재 교정 후보 62. 전체 후보 의미 검토 및 출판사 반영 확인은 미완료. 상세 대체 문안은 저자 전용 DOCX 검토본이며 미출판 원고 전문은 GitHub에 올리지 않는다.

- 8쪽: ROS APT 소스 추가 뒤 `sudo apt update` 선행. 신규 OS 설치 아님.
- 17쪽: Jazzy 브랜치 명시 및 첫 rosdep 초기화/갱신. 이전 빌드 증거와 종료 RED 유지.
- 34쪽: 새 2장 workspace 준비, 패키지 이름을 `--dependencies` 앞에 배치. `my_robot_interfaces`는 해당 인터페이스 작성 이후 추가. 현재 Jazzy ros2pkg parser 직접 확인.
- 58–60쪽: action_msgs 의존성, 검증된 서버의 입력 검증·종료 및 취소 경계. 60–61쪽 클라이언트 대기 제한.
- 163쪽: 패키지 루트 rviz 경로 및 생성 명령을 함께 수정. 193–197쪽: mock/Gazebo 범위 구분; 상대 jump threshold 0.0은 검사 비활성화, 안전값 보장 아님(MoveIt Jazzy CartesianInterpolator 소스 확인).
- 216쪽: 기존 시스템 ROS apt 의존성 사용 및 그림 출력 토픽 일치. 237–244쪽: plan_only와 독립 그리퍼 범위 유지.
- 314쪽: 현재 ROS 토픽과 기존 그림 불일치. 실제 새 캡처 또는 역사적 예시 캡션; 그림 반영 별도 확인.
- 327–329쪽: 독립 예제 정상 동작 보존, 저장소 API와 혼용 금지. 334쪽 NumPy import 누락 기존 증거 사용.
- 379쪽: Ch11 실제 `SLAM_simulation.launch.py`와 odom→base_footprint, 단일 EKF. 383 및 391–393쪽: 검증 가이드의 map_saver_cli 경로·출력 디렉터리·QoS 사용, 자동 탐사 선택 범위.
- 417쪽: goal/locomotion 48차원 의미 구분. 465–472쪽: 실제 13.6/13.7 가이드 경로 및 취소/계획 안전 범위.
- 483–486쪽: CPU lock, 실제 export CLI와 opset13, CPUExecutionProvider. 513–514쪽: 실물/GPU 및 무지연·속도 달성 일반화 정정. G07 재학습 및 공개 URL 삽입 금지.

신규 runtime/CI 0. 기존 FAIL/HOLD/RED/NOT_RUN 및 안전 계약 유지. 62건은 저자 검토 후보이며 전체 최종 교정 확정 아님.

- 후속 W07 증거 재연결 중 407쪽 교정 40번을 추가 보완했다. 48차원뿐 아니라 몸통 접촉/높이/총 기울기 종료와 비발 접촉 감점, 1000-step 시간 절단을 구분한다. 시간 초과가 보행 성공을 의미하지 않는다. **갱신 판정 KEEP 38 / REVISE 16 / WITHDRAW 0 / ADD 8 = 62 후보**. 기존 문안 판정 39/15 기록은 중간 이력으로 보존한다.


## W10 R26 — 추가 필수 교정 및 증거 재사용 (2026-12-12)

- **ADD-09, 9.2.4절 293쪽:** 원고의 `my_bot` 경로 및 `path/to/robot.urdf.xacro` 자리표시자를 실제 Ch09 설치 경로로 대체한다. Ch09 빌드·source 후 `PKG="$(ros2 pkg prefix --share my_quadruped_bot)"`, `xacro "$PKG/urdf/robot.urdf.xacro" > /tmp/ch09_9_2.urdf`, `check_urdf /tmp/ch09_9_2.urdf`, `ros2 launch my_quadruped_bot display.launch.py`. [9.2 가이드](Ch09/docs/LAB_9_2_GUIDE_KO.md). R20 실제 12관절/4 foot TF 및 GUI 창 증거 재사용, 신규 실행 없음.
- **교정 17, 221–225쪽:** 225쪽 `/camera/target_pixel` 출력도 PointStamped의 `header`와 `point` 하위 x/y/z 구조로 정정. 면적 px² 유지. 실제 detector blob `2803763b31d4161728d92069742bae77ced6f77e` 직접 대조.
- 현재 교정 후보 KEEP 37 / REVISE 17 / ADD 9 = 63. 기존 62건 DOCX는 이전 검토본이며 전체 검토 후 일괄 갱신한다. 원고 전체의 합격을 뜻하지 않는다.
- G07 정확한 원본 보존 완료. 별도 장치 복사는 권장 사항이며 R26 교정 및 증거 연결의 차단 조건이 아니다. 기존 사용자 승인 고정 Release 방식 계승; 공개 발행과 실제 URL/hash 확인은 A08 및 배포 승인 후 R28에 수행. 이전 HOLD 역사 보존.

## W10 R26-CLOSE-03 — 추가 증분 교정 (2026-12-12)

기존 69건 후보 원장 및 저자 전용 문서 이력을 유지한다. 다음 4건은 추가 후보 ADD-16~19이며, 통합 73건 DOCX나 전체 의미 검토 완료를 뜻하지 않는다. 원본 552쪽 SHA256 재확인. [증거 영수증](docs/reports/book_wsl2_reproducibility/W10_R26_CLOSE_03_DELTA02_RECEIPT.json).

- **ADD-16 (2.8, 68–70쪽):** Reliable은 무조건 수신·지연·제동을 보장하지 않으며 Best Effort는 항상 더 빠르지 않다. KEEP_ALL은 미들웨어 자원 제한, Transient Local은 보관 및 호환 QoS 전제. 호환성 표는 연결 가능 여부이며 Deadline/Liveliness는 자동 고장 진단·비상정지가 아니다. AUTOMATIC은 개별 메시지 heartbeat 첨부를 의미하지 않는다. 실제 가이드는 reliability 호환성 실습이다. [가이드](Ch02/docs/LAB_2_8_GUIDE_KO.md), 공식 Jazzy 문서 원본 blob `a3bef6c9033667a940406ac90414e3a438a6b206`.
- **ADD-17 (9.5, 302–304쪽):** 현재 simulation.launch.py의 use_sim_time=True 및 Xacro 파싱 경로를 사용하고 기존 launch 명령 유지. TF root는 base_footprint, 고정 child base_link. view_frames 결과 파일명은 실제 출력을 확인. [가이드](Ch09/docs/LAB_9_5_GUIDE_KO.md). 신규 GUI 실행 없음.
- **ADD-18 (10.6, 350–353쪽):** 352쪽 전이 update를 앞 클래스에 적용하려면 생성자에 next_gait_name=None 필요. 최초 경계 AttributeError 및 초과 시간 손실을 추출 코드로 재현했다. 실제 스케줄러와 중립 자세 전이 경로 사용. 서비스 요청과 active 상태 구분; 지지 다각형은 준정적 조건, 전도 방지 보장이 아님. 비트롯 동적 NOT_RUN 보존. [가이드](Ch10/docs/LAB_10_6_GUIDE_KO.md).
- **ADD-19 (13.5, 457–461쪽):** planner/controller 역할 구분. 10cm 장애물 무시가 등반 능력을 보장하지 않음. 원고 스무더는 개념 예시; 스텁 시험에서 입력 소실 2초 후에도 0.2m/s 지속 및 clock 역행 시 비정상 램프 확인. 실제 TwistStamped/0.30초 timeout/FAULT zero/정착 계약을 사용하며 축약 액션을 실제 안전 제어기로 실행하지 않는다. 트롯→크롤 및 도착 오차 일반화 금지. [가이드](Ch13/docs/LAB_13_5_REUSE_GUIDE_KO.md), [Basic](Ch13/docs/START_HERE_13_8_KO.md).

신규 실행은 원고 로컬 fixture 2개에 한정하며 실제 ROS/WSL2/Gazebo/CI 신규 실행 0. 기존 FAIL/HOLD/RED/NOT_RUN, 48/48 범위 연결, G07 정책 및 A08 이전 main/독자 배포 금지를 유지한다. 출판사 반영·통합 교정서·전수 의미 검토는 미완료.


## W10 R26-CLOSE-03 — DELTA03 (2026-12-12)

기존 73건 보존, ADD-20~31 추가로 85건 후보(KEEP 37 / REVISE 17 / ADD 31). 전수 의미 검토 및 통합 출판 교정서는 미완료. [검수 Receipt](docs/reports/book_wsl2_reproducibility/W10_R26_CLOSE_03_DELTA03_RECEIPT.json).

- **ADD-20 (2.1/2.3/2.4/2.5, 35,45–46,50,56쪽):** Guard shutdown after context check; complete subscriber/server teardown; preserve entry points. Three extracted main functions reproduced duplicate shutdown in stubs and completed after guard. [실습 가이드](Ch02/docs/LAB_2_1_GUIDE_KO.md).
- **ADD-21 (2.4, 49–50쪽):** Bound service discovery (five 1-second attempts), response wait (5s configured), future outcome and empty-name checks, finally cleanup using actual turtle_spawn_client. Original absent-service stub reached sixth wait; stop by harness. [실습 가이드](Ch02/docs/LAB_2_4_GUIDE_KO.md).
- **ADD-22 (5.3, 154–155쪽):** Correct source module to simple_joint_controller.py and existing console entry point; keep run command; do not promise safety from trajectory timing/interpolation. [실습 가이드](Ch05/docs/LAB_5_3_GUIDE_KO.md).
- **ADD-23 (8.3, 255–260쪽):** Actual 3DOF environment uses 12-dimensional observation and 0.10s control interval; distinguish independent 9D example; ctrl is not directly Nm; reset on terminated or truncated. [실습 가이드](Ch08/docs/LAB_8_3_GUIDE_KO.md).
- **ADD-24 (11.2, 370–371쪽):** Use my_quadruped_bot SLAM_simulation.launch.py and imu_processing.launch.py alpha:=0.98, rqt_plot; actual sensor-stamp and validity handling; not universal attitude accuracy. [실습 가이드](Ch11/docs/LAB_11_2_GUIDE_KO.md).
- **ADD-25 (12.4, 409–414쪽):** Use actual bounded CPU train/play CLI, ZIP and manifest; distinguish vector backend and callback from transitions; reset on both termination flags and close env. Truncated stub reset count 1 to 2 including initial reset. [실습 가이드](Ch12/docs/LAB_12_4_GUIDE_KO.md).
- **ADD-26 (12.5, 415–420쪽):** Mocap alone does not disable collision; target collision masks, named mocap id, current user_scn/mjv_initGeom path, correct reward/goal transition; preserve correction 41 and existing zero-percent evaluation. [실습 가이드](Ch12/docs/LAB_12_5_GUIDE_KO.md).
- **ADD-27 (12.6, 421–426쪽):** Use versioned ray API including geomid output and obstacle group, symmetric collision detection and explicit episode termination; 0.05m noise before normalization. Original contact stub true/false, corrected true/true; AST counts seven ray args versus eight API parameters. [실습 가이드](Ch12/docs/LAB_12_6_GUIDE_KO.md).
- **ADD-28 (12.7, 429–430쪽):** Observation queue only declared in printed code, current noisy observation returned; use RobustQuadrupedEnv verified queue reset and frame semantics; preserve correction 42 and no physical robustness claim. [실습 가이드](Ch12/docs/LAB_12_7_GUIDE_KO.md).
- **ADD-29 (14.1, 480–481쪽):** Actual CPU benchmark CLI and model/device/measurement scope; reciprocal latency not independent received FPS; no universal performance ratio. [실습 가이드](Ch14/docs/LAB_14_1_GUIDE_KO.md).
- **ADD-30 (14.6, 501–506쪽):** Monotonic timing and separate publication accounting; ROS age distinct; Jetson system pip/jtop not mandatory WSL2. Injected wall reversal yields -100ms; count increments despite zero publications. [실습 가이드](Ch14/docs/LAB_14_6_GUIDE_KO.md).
- **ADD-31 (14.7.1, 507–508쪽):** Use actual SB3 ZIP and manifest export contract, deterministic clipped action, static CPU FP32 ONNX opset13; remove arbitrary state_dict and mandatory FP16; no repeat training/export of accepted bundle; preserve 53/54. [실습 가이드](Ch14/docs/LAB_14_8_GUIDE_KO.md).

신규 국소 Python 스텁 시험 7개, 실제 ROS/WSL2/CI/학습 신규 실행 0. 기존 110행, 48/48 범위 연결 및 FAIL/HOLD/RED/NOT_RUN 이력 유지. [CLOSE-05 잔여 Gate 감사](docs/reports/book_wsl2_reproducibility/W10_R26_CLOSE_05_RESIDUAL_GATE_AUDIT.json). R26 종료 HOLD, A08 미승인, main/독자 배포 변경 없음.


## W10 R26-CLOSE-05 — 필수 실행 차단 오류 집중 정정 (2026-12-12)

- **ADD-32 (6.3, 184–189쪽):** 실제 Ch06 모델의 arm_group은 base_link→link_wrist, 관절 joint1~joint4 및 joint_wrist이다. 186–189쪽 shoulder_link, wrist_3_link, finger_joint1/2를 실제 link1(기존 SRDF 인접 쌍 예시), link_wrist, joint_finger1/2로 수정한다. 기존 SRDF/ACM을 축약 코드로 덮어쓰지 않고 Setup Assistant 생성물은 별도 디렉터리에 보관한다. 실제 기존 6.3 가이드 및 6.6 공식 overlay 준비를 따른다. 신규 GUI/MoveIt 실행 아님.
- **교정 47/48 범위 명확화:** 13.6/13.7의 전체 파지·held-cancel은 역사적 범위 한정 증거와 선택 심화로 명시하고, 13.8 Level2 Basic navigate/find/finish를 필수 실제 실행으로 유지한다. 469쪽 전역 `pip3 install py_trees` 삭제; 기존 ROS apt 또는 고정 BT deb 준비 경로를 사용한다. 현재 BookQA에서 고정 deb 5/5 실제 취득 및 SHA256 확인. 전체 새 Basic 빌드 또는 실행 PASS 아님.
- **13.1:** 기존 Gazebo 파지 FAIL을 실패 분석으로 보존한다. 새 파지 성공을 기본 필수 조건으로 추가하지 않는다.

기존 85건 유지 + ADD-32 = 86건 후보(통합 DOCX 미작성). [Receipt](docs/reports/book_wsl2_reproducibility/W10_R26_CLOSE_05_REQUIRED_READER_BLOCKER_DELTA04_RECEIPT.json). 기존 110행 및 48/48 집중 증거 연결과 모든 FAIL/HOLD/RED/NOT_RUN 보존. A01~A07 전체 합격, R26 종료 및 A08 인수는 선언하지 않는다.
