# G01 V1 — 신규 Cold Start/launch_testing 구현 후보
상태: V1_TEST_DISCOVERY_RED / V2_RETEST_PENDING. 기존 Ch15 변경 없음. G00 L0 PASS를 계승한다.
- C16-1 wrapper는 Ch15 mission.launch.py를 auto_start=false/evidence_dir 전달로 include. C16-2 launch_testing의 ReadyToTest는 테스트 실행 준비이며 실제 READY 아님.
- 새 isolated DDS 도메인 110~114, 3 independent normal, 1 READY negative, 1 actual cancel (existing nav_fixture_hold_s=2.0 only in cancel). no reset, no direct goal, no new control publisher.
- 실제 DDS typed MissionEvent/MissionStatus 및 server GoalStatusArray, producer JSONL exact payload 대조; 기존 analyze_mission 재사용, normal terminal4, cancel exact terminal5+ack, post-END zero >=6 over >=0.3s, graph 10 samples before/after, child exit0.
- ament_python pytest wrapper explicitly invokes launch_test CLI and colcon test; 5 tests required. actual installation --show-args verification. 
- bounded owned launch process, graph and independent validator, summary/hash only; raw files stay in isolated CI environment. Standard runner JSON/MCAP extensions in G02/G05. Current candidate not proven.
- CPU digest pinned from Ch15 G03/G08, no GPU/hardware/host changes. If actual default launch exposes startup safety latch, preserve RED; do not relax original gate. 

V1 original RED: [report](G01_V1_TEST_DISCOVERY_RED_KO.md). Build 5/5 and installed launch args 2/2 green, actual test discovery 0/5. V2 fixes only source base-path discovery; actual DDS not yet proven.
