# 독립 물리 프로파일 ICD — Mock와 분리
[물리 아키텍처](physical_architecture.mmd). 실제 L2 센서 자료 [G04](../evidence/g04_receipt.json), [Ch15 T11](../../Ch15/evidence/g04/receipt.json), [기존 native 기본 주행](../../Ch15/evidence/g04/t10_mission_green_receipt.json). 서로 다른 프로파일/Run ID이며 한 미션으로 합치지 않습니다.

| Profile | 실제 채널 | Type / frame | 확인 경계 |
|---|---|---|---|
| GZ_LIGHT | /camera/image_raw | sensor_msgs/msg/Image, camera_optical | actual RGB-D bridge, BE 관측 |
| GZ_LIGHT | /camera/depth/image_raw | sensor_msgs/msg/Image, camera_optical | actual depth |
| GZ_LIGHT | /camera/camera_info | sensor_msgs/msg/CameraInfo, camera_optical | actual synchronized stamp |
| GZ_LIGHT | /clock | rosgraph_msgs/msg/Clock | actual Gazebo bridge |
| GZ_IMU | /ch16/imu_gz | gz.msgs.IMU | actual transport |
| GZ_IMU | /ch16/imu | sensor_msgs/msg/Imu | actual bridge, frame 영수증 |
| GZ_IMU | /clock | rosgraph_msgs/msg/Clock | actual Gazebo bridge |
| historical native basic | /ch13/reuse/odometry, /ch13/reuse/joint_states, /ch13/reuse/scan | source-specific native types | receipt MCAP counts; no generic alias |
| historical native basic | /tf, /tf_static, /clock | ROS native | receipt presence only |

G04 observer used best effort, volatile depth50 for independent evidence; do not infer offered QoS from requested subscription. G07 actual camera endpoints recorded offered QoS. Historical native receipt lists 15 topics, raw MCAP independent read=false; exact type/frame/QoS of every native endpoint not present in this receipt (UNKNOWN, not fabricated). No native full manipulation or physical F01 claim, no native rerun. Ch14 perception isolated only.

GZ_CUBE historical TF runner publishes map→camera_optical static transform; GZ_LIGHT uses engine pose projection and CameraInfo, does not imply a ROS TF tree with odom/base_link. IMU rig is stationary, not EKF-connected. [TF boundary](TF_TREE_KO.md).

G07 신규 출력 `/camera/debug_overlay` sensor_msgs/msg/Image BE/V/1, 원본 header 유지. `/camera/image_raw`는 읽기 전용이며 실제 bridge offered QoS는 [G07 receipt](../evidence/g07_v2_receipt.json)에서 별도 기록. 상태 없는 실제 GZ_CUBE는 UNKNOWN. [16.5 guide](LAB_16_5_GUIDE_KO.md).

G07 V1 실측 raw bridge offered RELIABLE/VOLATILE, remote depth=0 (UNKNOWN); BE/V/1은 Ch16 image subscription 및 overlay publisher 설정입니다. 실제 offered raw QoS를 BE로 단정하지 않습니다. 호환되는 BE 구독을 사용하며 bridge source는 변경하지 않습니다.

V2 actual: raw bridge R/V, overlay BE/V, remote depth0 UNKNOWN both; source overlay configured depth1. Actual camera 14/14 observed UNKNOWN, header/pixel match. No physical status publisher.
