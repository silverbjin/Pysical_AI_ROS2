# W07 H04 — 실제 사용자 GUI 검수 R01/R02 독립 JOIN (2026-12-09)

PIN f114714ec66b3bfdb3676512e39b8f849207eba7; admission dcccfd1f8d1592e481bbb15c4ffd8d0130aedc87. SentinelX read-only, two folders recovered; 30/30 independent SHA256 match. R01 w07-reader-gui.66oB7JvW, session rc1, expected Ctrl+C130 but 1000 steps completed rc0; attestation not reached. R02 w07-reader-gui.hrDllsAX, session rc0, Ctrl+C130, log Simulation closed, user yes; no traceback. R01 manifest 63c045449f47b9b60949e157dd4b35cd18c92b81e53761d0b077d919e188aab6; R02 manifest 19e5d4ab4fe2f920c67a2b5f4f1e4f4624f43aca636b97d143cb9fc182bd03a4. Original raw on owner PC. R01 interrupt evidence missing, not simulator crash; exact user action not independently known. 1000-step sixth demo allowed about 22s; improve future instructions, do not repeat successful runs.

## Measured baseline
- 12.1: 1000 steps, obs30, falls0, timeouts1, reward1998.5286176172215, dt 0.01s, sim 10s, wall 12.589007s, reward sum abs error 6.821210263296962e-13
- 12.2: 1000 steps, obs31, falls0, timeouts1, reward1997.8761518270026, dt 0.02s, sim 20s, wall 22.488422s, reward sum abs error 4.547473508864641e-13
- 12.3: 1000 steps, obs48, falls0, timeouts1, reward39.507306809819916, dt 0.02s, sim 20s, wall 22.334860s, reward sum abs error 4.973799150320701e-14
- 12.5: 1000 steps, obs48, falls0, timeouts1, reward8.440720389941223
- 12.6: 1000 steps, obs80, falls0, timeouts1, reward9.93458078415523
All five GUI observations via user yes and normal reader CLI output, display :0/wayland-0. Not independent screenshot/window enumeration. Stand baseline, not learned locomotion/goal/avoidance. 12.5/12.6 arrivals0 not navigation defect. Other sections Ctrl+C not run. No independent residual process/graph capture; notification running0 alone cannot prove residual absence. Owner checked HEAD but no dirty-state or owner script hash captured. R2/R3 scope only 5 rows; R0/R1/R4 and criteria preserved. 12.4,12.7,12.8 actual R2/R3 not run. Existing 15 runtime-run count unchanged (separate manual sessions 2 and 10 normal demo completions plus interruption attempts).

## Concurrent Ch10 integration
First commit attempt returned GitHub API error. On ref recheck HEAD 1e9936d75f6b753cc299dcd256d3e7d625b5bff9, PR212 and eight Ch10 scoped evidence rows already joined by independent work. Rebasing logically by reading latest authoritative files, not overwriting or force pushing. Preserve every non-Ch12 row and ch10_l4_integration unchanged; latest independent L4 accepted scoped with diagnostic RED.

## Remaining
No rerun five GUI demos or 12.2 Ctrl+C. R2 remaining edge cases, wheel-only data and config checkout paths, trusted model provenance/replay, ROS actual dry_run/active/hold/expiry and protection, full reader recovery/residual and manuscript JOIN. S04 remote upload block unresolved, no retry/bypass. W07 H05 HOLD; W08 not entered. No new remote exec/upload, CI, training or paid resources. No main/reader changes.
