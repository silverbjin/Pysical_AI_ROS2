# TF 좌표계 검수
- Mock source [MockServers](../../Ch15/ros2_ws/src/ch15_adapters/ch15_adapters/mock_servers.py) publishes one static transform map → base_link (identity). G06 captures actual /tf_static without mission start.
- GZ_CUBE [runner](../../Ch15/scripts/run_cube_lab.sh) static map → camera_optical (translation 0.6,0,0.5, quaternion from fixed runner); existing T11 actual evidence. G04 GZ_LIGHT uses native poses and projection instead.
- Native basic historical [receipt](../../Ch15/evidence/g04/t10_mission_green_receipt.json) has /tf and /tf_static but no full tree in sanitized receipt. Do not draw assumed map→odom→base_link or camera_link→end_effector relationship.
- In a dedicated running profile inspect with `ros2 run tf2_tools view_frames` (requires tf2_tools package) or `ros2 topic echo /tf_static --once --qos-durability transient_local`. These are observer commands, not physical acceptance. G09 GUI check remains NOT_RUN.
