# G01 V1 RED — colcon test package discovery
기능 PIN b7a07935b9a192ffed7622a37567e8fbe1d72f12, 실제 CI [46437510993](https://github.com/silverbjin/Pysical_AI_ROS2/actions/runs/46437510993), job 141914192980, artifact 15388106085 (136 bytes, CI logged ZIP SHA256 307f7abbdc0b5e36d18130702a8a20776422f82327822da91b891972f5f6a659; bytes 미독립 다운로드).
환경: digest-pinned Ch15 ROS Jazzy CPU Docker, separate Ch15 underlay and Ch16 overlay.
- Ch15 dependency build 4/4 (15.8s), Ch16 new package build 1/1 (.86s), both actual ros2 launch --show-args PASS.
- 최초 실패 경계: TEST_DISCOVERY. log: "ignoring unknown package 'ch16_validation' in --packages-select", Summary: 0 packages, 0 tests, 0 errors, 0 failures, 0 skipped. post-test expected 5 receipt assertion rejected false green, exit1.
- 원인: build command includes absolute --base-paths; test command omitted, working directory /tmp/ch16-validation-ws contains build/install but not source directory. No DDS launch, no Action/READY/mission actual result. Do not call robot failure. Container cleanup PASS, artifact contains only empty checksum file.
- 가설/수정: 동일 --base-paths를 test 명령에 지정하고 colcon list 실제 패키지 발견을 먼저 확인. 이 한 경계만 변경. Ch01~15 tree/safety/threshold unchanged. Actual retest pending.

## 추가 독립 검수
Artifact ZIP 136 bytes downloaded; SHA256 exactly matches CI; CRC clean; only SHA256SUMS (0 bytes). V2 actual PASS separately recorded in G01_COLD_START_REPORT_KO.md. Original RED preserved.
