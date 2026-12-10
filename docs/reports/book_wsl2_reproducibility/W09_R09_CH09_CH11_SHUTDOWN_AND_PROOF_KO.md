# W09 R09 실제 기립·정지·종료 회귀 및 원고 검수

- R08 parent: f04411f1964cb8c25e3220f1617b7c67f5af7e13
- 기존 실제 PIN: 280f456112674f3dedb5b331a3ccd5aa31d7486e
- 수정 및 실제 재검수 PIN: 5e4898b69149f10dba26b9ce5a50bf72286418c6
- 권위 실행 결과: W09_R09_CH09_CH11_SHUTDOWN_AND_PROOF_RECEIPT.json (5 jobs, original terminal output retained)

## 실제 개발 결과
Ch09 R01 CRLF transport RC2, product NOT_RUN. R02 12 joints, 4751 feedback, three body pose samples, max absolute pitch .00816rad. stand RC0; Gazebo Ruby -15 strict RED, residual zero. Host rehash 13/13. No new contact or user visual proof.

Ch11 stationary original 60 samples / 2.006s / max speed .000143301m/s, angular 0, XY drift .07847mm. Product sim_odometry RC1 during shutdown message conversion, Gazebo -15. Existing map result not repeated. New cooperative signal handling limited to sim_odometry main; no observation change. Actual fresh isolated rosdep/build and live DDS SIGINT/SIGTERM 3+3 pass, 25 received each, RC0 and no raw publisher residual. Actual integrated fixed rerun 59 samples / 1.972s / max speed .000141666m/s, angular 0, XY drift .07736mm, sim_odometry clean, no Python traceback, no owned or graph residual. Gazebo -15 and RViz GLSL diagnostic preserved. Host rehash 11/11 before and after, 3/3 DDS. All actual integration strict terminal failures retained. Motion-to-stop and next-lab recovery not proved. No waiver, no new threshold.

## Other required work
Ch12 W07 owner ABI and two-engine results and deterministic DDS fixture CI rejoined, no new actual BookQA ABI due prior safety block, no equivalent retry. RL launch uses Ch11 model and bridge, not sim_odometry. Ch13 historical 13.2 two engines (20 joints/4 active controllers), 13.3 actual legacy reports, 13.4 22/22 checks across historical final summary; 5 geometry rows 30 unique samples each; no new Basic rerun, no current 13.2–13.4 native promotion. D07/D09 still HOLD.

Targeted manuscript rows 42/110 (+4): Ch11.2 timestamps/QoS, Ch11.3 diagnostic-only warning not automatic emergency stop (E1), Ch11.4 30Hz EKF and actual topics, Ch11.6 timestamp gates and profiles. 68 remaining, raw PDF inaccessible. Existing Ch10 accepted scope retained; independent original Ch10/14 and offhost archives HOLD. 

## Next
W09_R09_CH11_POST_LAB_RECOVERY_CH12_AUTHORIZED_ABI_AND_REMAINING_REQUIRED_GAPS. R09 jobs terminal; other host job job_cc9f654ca5de observed running, not attributed or interrupted. No paid resources, no new CI, no main/reader merge or A08. W10 gates unchanged; not final acceptance candidate.
