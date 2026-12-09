# W07 12.8 R01 — 실제 종료 FAIL 및 CI 우선 수정

{
  "date_kst": "2026-12-09",
  "source_pin": "f114714ec66b3bfdb3676512e39b8f849207eba7",
  "parent": "65a27d9a0c09a634219e4f746890e7575038ccfa",
  "raw_directory": "w07-reader-ros.hEpd4rC3",
  "exit_code": 1,
  "raw_verified": 28,
  "manifest_sha256": "60607bbfe3d0cb32113e638eccb6063cbde0c8b895ad71aa1aadadda13b56f57",
  "monitor": {
    "rc": 0,
    "dry_samples": 251,
    "graph_after_bytes": 0,
    "launch_clean": true,
    "full_json_read": "TRUNCATED_BY_READ_CAP; file digest verified, exact entire record recompute pending"
  },
  "mujoco": {
    "function": "PASS",
    "active_samples": 400,
    "sim_hz": 50,
    "wall_hz": 49.99600971847399,
    "command_expiry": "PASS",
    "pause_resume": true,
    "inference_max_s": 0.0013168810000934172,
    "overruns_last": 0,
    "height_min": 0.37852952516614835,
    "shutdown": "FAIL",
    "launch_exit": 0,
    "child_exit": 1,
    "graph_after_bytes": 0,
    "forced_by_outer_checker": false,
    "launch_escalated_sigterm": true,
    "exception": "rclpy.executors.ExternalShutdownException",
    "result_sha256": "9d55ff180b0dc912cc77b625d603792833b0332b10d3a33d4b6537ce9e14608d",
    "launch_sha256": "73684a462bf5c82c8fde93c05a3ebf22d4b9727a98fb9b5739fb2456af1627c0"
  },
  "gazebo": "NOT_RUN",
  "root_cause": "Unhandled ExternalShutdownException confirmed; exact initial SIGINT delivery failure not uniquely proven",
  "candidate": "Catch expected shutdown exception in both nodes, use normal owned-group SIGINT, cleanup after failed Gazebo stop, clear stale output, preserve RED and fail criteria",
  "ci": {
    "workflow": ".github/workflows/ch12-w07-ros-shutdown.yml",
    "status": "PENDING_PUSH_AND_TERMINAL_JOIN",
    "fixture": "locally generated zero-action PPO initialized model, no learning, no owner checkpoint",
    "scope": "actual ROS/MuJoCo/Gazebo headless with CI fixture; not owner replay or WSL2 GUI",
    "release": "HOLD_UNTIL_CI_TERMINAL_SUCCESS_AND_EVIDENCE_REVIEW"
  },
  "remote_dispatch": "HOLD",
  "new_user_request": false,
  "criteria_unchanged": true
}

기존 Ch11 종료 예외 처리 재사용. 제품 제어/학습 계약 변경 없음. SIGINT 전달 경로 개선은 후보이며 실제 CI 결과 JOIN 전 사용자 명령 배포 금지. 기존 110행 및 모든 FAIL/HOLD/RED/NOT_RUN 유지. 사용자 원본 모델은 CI에 전송하지 않음.
