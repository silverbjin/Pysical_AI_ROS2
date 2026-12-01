# Ch16 Acceptance Ledger
기준 adce72ae049598324c49b94bbb8327b1895226c8 · 사용자 최종 승인 완료(2026-12-01); PR #211 병합 승인.
| Gate | 상태 | 증거 |
|---|---|---|
| G00 | L0_PASS_SCOPED_SOURCE_AUDIT | [audit](reports/G00_BASELINE_AUDIT_KO.md), [lock](../dependencies/upstream.lock.json), [CI 46436321390](https://github.com/silverbjin/Pysical_AI_ROS2/actions/runs/46436321390) |
| G01 | L0_L1_PASS_ACTUAL_DDS_SCOPED | [report](reports/G01_COLD_START_REPORT_KO.md), [RED](reports/G01_V1_TEST_DISCOVERY_RED_KO.md), [CI 46438090500](https://github.com/silverbjin/Pysical_AI_ROS2/actions/runs/46438090500) |
| G02 | L0_L1_PASS_ACTUAL_METRICS_SCOPED | [report](reports/G02_METRIC_LOGGER_REPORT_KO.md), [RED](reports/G02_V1_LOGGER_SHUTDOWN_RED_KO.md), [CI 46440592271](https://github.com/silverbjin/Pysical_AI_ROS2/actions/runs/46440592271) |
| G03 | L0_L1_PASS_ACTUAL_KPI_REPLAY_INHERITED_L2_DATA | [report](reports/G03_KPI_ANALYSIS_REPORT_KO.md), [CI 46442521824](https://github.com/silverbjin/Pysical_AI_ROS2/actions/runs/46442521824), [pipeline 46443563319](https://github.com/silverbjin/Pysical_AI_ROS2/actions/runs/46443563319) |
| G04 | L0_L2_PASS_ACTUAL_ISOLATED_SENSORS | [report](reports/G04_PHYSICAL_STRESS_REPORT_KO.md), [CI](https://github.com/silverbjin/Pysical_AI_ROS2/actions/runs/46444770420) |
| G05 | L0_L1_PASS_SCOPED_FAULT_AND_STRESS | [report](reports/G05_FAULT_STRESS_REPORT_KO.md) |
| G06 | L0_L1_PASS_SCOPED_DOCUMENTATION_ICD | [report](reports/G06_DOCUMENTATION_REPORT_KO.md), [receipt](../evidence/g06_receipt.json), [CI](https://github.com/silverbjin/Pysical_AI_ROS2/actions/runs/46451268037) |
| G07 | L0_L1_L2_PASS_SCOPED_PASSIVE_OVERLAY | [report](reports/G07_VISUALIZATION_REPORT_KO.md), [receipt](../evidence/g07_v2_receipt.json), [CI](https://github.com/silverbjin/Pysical_AI_ROS2/actions/runs/46532719036) |
| G08 | L0_PASS_SCOPED_PORTFOLIO_EVIDENCE | [report](reports/G08_PORTFOLIO_REPORT_KO.md), [receipt](../evidence/g08_receipt.json) |
| G09 | L0_L1_L2_L3_PASS / OWNER_MVP_SCOPED_PASS / PUBLICATION_HOLD | [report](reports/G09_RELEASE_QA_KO.md), [V4 receipt](../evidence/g09_v4_receipt.json), [Owner guide](OWNER_ACCEPTANCE_GUIDE_KO.md), [최종 인수](reports/G09_FINAL_OWNER_CLOSEOUT_KO.md) |

Ch14 OWNER_L3_SCOPED_PASS 4/4 및 Ch15 OWNER_MVP_SCOPED_PASS 9/9: 역사적 INHERITED_PASS 범위로만 유지. 새 Ch16 PASS 아님. GUI/native positive NOT_RUN, physical full/F01 BLOCKED, rights/publication HOLD. O01~O07 7/7 PASS. 기술 인수 완료; PUBLICATION_HOLD. WSLg Overlay 사용자 확인 완료, PlotJuggler GUI 제외. 기존 Ch14/15의 역사적 GUI/native 미검수 상태는 그대로 유지.
