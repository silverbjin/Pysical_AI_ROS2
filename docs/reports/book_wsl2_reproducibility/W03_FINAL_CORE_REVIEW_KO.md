# W03 native core review

- R01: 3 native packages built, rosdep satisfied, check_urdf and SDF valid. RViz window and TF verified. Gazebo 2-joint command actual +0.50001255/-0.50243136 rad; 83 joint samples. TF 91 distinct stamps, 3 listener logs.
- R01 failure: static broadcaster and simple controller duplicate context shutdown; observer incorrectly added sim-time override to simple controller. Gazebo launch shutdown escalated.
- R02 source pin 6197a979209c564a84dbe885d9b843c8424e5c11: only two shutdown guard fixes; exact guide simple_controller command. 3/3 functional cases passed. Joint2 movement 0.49999798893314207 rad; both controllers active; wave start gate PASS, one ramp and 21 commands. Historical long-wave scope reused. Corrected nodes exit 0.
- R02 overall RC1: both Gazebo launches still required escalation; no residual ROS graph or owned groups. Preserve RED. No timing/physics/safety gate relaxed. Manual review, fresh OS, and unobserved independent per-guide steps not claimed. Proceed W04 independent admission rather than repeat identical teardown.
