# G01 — 신규 Cold Start/launch_testing 검수
상태: L0_L1_PASS_ACTUAL_DDS_SCOPED. 기존 Ch15 변경 없음. G00 L0 PASS를 계승한다.
- C16-1 wrapper는 Ch15 mission.launch.py를 auto_start=false/evidence_dir 전달로 include. C16-2 launch_testing의 ReadyToTest는 테스트 실행 준비이며 실제 READY 아님.
- 새 isolated DDS 도메인 110~114, 3 independent normal, 1 READY negative, 1 actual cancel (existing nav_fixture_hold_s=2.0 only in cancel). no reset, no direct goal, no new control publisher.
- 실제 DDS typed MissionEvent/MissionStatus 및 server GoalStatusArray, producer JSONL exact payload 대조; 기존 analyze_mission 재사용, normal terminal4, cancel exact terminal5+ack, post-END zero >=6 over >=0.3s, graph 10 samples before/after, child exit0.
- ament_python pytest wrapper explicitly invokes launch_test CLI and colcon test; 5 tests required. actual installation --show-args verification. 
- bounded owned launch process, graph and independent validator, summary/hash only; raw files stay in isolated CI environment. Standard runner JSON/MCAP extensions in G02/G05. V2 scoped actual candidate proven.
- CPU digest pinned from Ch15 G03/G08, no GPU/hardware/host changes. If actual default launch exposes startup safety latch, preserve RED; do not relax original gate. 

V1 original RED: [report](G01_V1_TEST_DISCOVERY_RED_KO.md). Build 5/5 and installed launch args 2/2 green, actual test discovery 0/5. V2 fixes only source base-path discovery; actual DDS proven by V2 below.

## V2 실제 인수
- 기능 PIN 5e147d39630f893f7decebdcf71a1a3a6adc4c18, CI 46438090500, job 141916370822, Book CI 46438108115 PASS. Registered colcon 5 tests / 0 errors / 0 failures / 0 skips, 45.51s. Normal 3/3 COMPLETED, blocked 1/1 BOOT_FAILED start0 goal0, cancel 1/1 ABORTED terminal5+ack. Exact goal UUID 12 normal + 1 cancel; DDS event counts 23/23/23/0/12, normal duration 3.375512761 / 3.561996127 / 3.667992195 s; post-END zero samples 7/7/8/8 (cancel). Child exits 22/22, force0, timeout0, interrupt0; graph before/after 10 empty samples per run; container audit success.
- Artifact 15388251875 downloaded independently; 15035 bytes, SHA256 dd84dfd43638141f19567a0c37796a024e18153e4dd1b2fa469f9f2564cb48bb, CRC clean, 35/35 internal file hashes matched. Sanitized summaries only; raw typed event comparison performed in CI, raw bytes not exported. No physical or Owner acceptance.
- V1 artifact independently verified as empty manifest, no actual DDS evidence. Next G02 only new instrumentation; no need to repeat accepted prior Owner tests. Runner skeleton interrupt/atomic receipt hardening remains G05 before stress acceptance, not covered by these five G01 scenarios.
