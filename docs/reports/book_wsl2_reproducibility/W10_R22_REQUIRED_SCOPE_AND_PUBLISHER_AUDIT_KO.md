# W10 R22 — 필수 범위 감사 1차 / 출판사 교정 전달용 목록

기준 HEAD: 05e85da6c44b0a667065fc144c43735812b78356. 2026-12-11 KST. R21 성공 증거의 재사용과 과거 실패 이력의 분리를 목적으로 한 문서 감사이며 최종 인수 아님.

## G07 보존과 권리
- Run 45763347165 / artifact 15090667475: API expired=false, 2,272,024 bytes, digest sha256:c8defc1a154c3d0ec92ddd3a7fbd70f8d3b012dc21d375acde9f5c5f9be9641d, 만료 2026-12-26 14:44:14 KST. R21 실제 원본 CRC 및 23/23 hash, 기존 11 payload 재사용. 신규 다운로드/해시 검증은 이번 회차 수행하지 않음.
- Owner PC 온라인. Downloads의 읽기 전용 목록 조회는 path_not_allowed (file_ops.paths 미설정, hreq_702e457cc7bb47fe). 기존 fetch_blocked 보존. 허용 경로 확대, 보안 우회, 외부 클라우드 신규 이전은 하지 않음. 저자 전용 원본 보존 및 일반 독자 지속 취득은 미확인. 공개 업로드 금지.
- 취득/권리 기준: Ch14/models/reader_asset_routes.json, Ch14/docs/G09_ASSET_RELEASE_REGISTER_KO.md. 직접 취득(고정 upstream), 자체 생성(Ch12 smoke, ONNX), 승인 배포(G07 및 vendor) 분리. AGPL/COCO 이미지별 attribution/scene texture/vendor 및 G07 배포권 승인 미확보. 권리 자동 승격 없음.

## 출판사 교정 전달 범위
기존 3교 파일명 ROS 2로 구현하는 지능형 로봇 시스템_1203_L.pdf만 검색됨. 수정 교정본을 확인하지 못함. 110개 집중 대조 결과를 아래 전달용 인덱스로 정리한다. 출판사 송부/반영/재교 검증을 했다고 주장하지 않는다. 새로운 원문 추출이나 PDF 재해시 없음.
- 237–244쪽 §7.7: 본문 인식 기반 조작 아키텍처/상태 머신/MoveIt 계획. 기본 실제 계획 전용 3/3(모터 goal 0) 및 별도 그리퍼. 심화 자동 집기·운반·배치 구현 과제. 기구학/충돌 실패는 문제 해결 사례. 자동 집기 성공 표현 정정.
- §12.8: 독자 생성 2048 transition CPU smoke, MuJoCo/Gazebo 실제 50Hz 연동 및 정지; 수렴·보행 성공·기존 G07 대체로 표현 금지.
- §14: 원본 직접 취득/로컬 변환/승인 배포 분리, G07 exact asset 취득 및 배포권 HOLD. 기간제 Actions 링크를 영구 독자 경로로 표현하지 않음.

## 110행 1차 원장 대조 (과거 값 보존)
| ID | 기존 scope | 기존 R2 / R3 | 기존 검수 상태 | 최신 행별 증거 연결 키 | 원고 대조 참조 |
|---|---|---|---|---|---|
| Ch01/1.1 | REQUIRED_SHARED | PASS_SCOPED / PASS_SCOPED_ACTUAL_WSL2 | SCOPED_PASS_CORE_AUTOMATED_WSL2 | actual_evidence | w09_r05_semantic_review |
| Ch01/1.2 | REQUIRED_SHARED | PASS_SCOPED / PASS_SCOPED_ACTUAL_WSL2 | SCOPED_PASS_CORE_AUTOMATED_WSL2 | actual_evidence | proof_semantic_review |
| Ch01/1.3 | REQUIRED_GUI | PASS_SCOPED / PASS_SCOPED_ACTUAL_WSL2 | SCOPED_PASS_CORE_AUTOMATED_WSL2 | actual_evidence | w09_r05_semantic_review |
| Ch01/1.4 | REQUIRED_SHARED | PASS_SCOPED / PASS_SCOPED_ACTUAL_WSL2 | SCOPED_PASS_CORE_AUTOMATED_WSL2 | actual_evidence | proof_semantic_review |
| Ch01/1.5 | REQUIRED_SHARED | PASS_SCOPED / PASS_SCOPED_ACTUAL_WSL2 | SCOPED_PASS_CORE_AUTOMATED_WSL2 | actual_evidence | r11_recovered_prior_semantic_review |
| Ch01/1.6 | REQUIRED_SHARED | PASS_SCOPED / PASS_SCOPED_ACTUAL_WSL2 | SCOPED_PASS_CORE_AUTOMATED_WSL2 | actual_evidence | w09_r05_semantic_review |
| Ch01/1.7 | REQUIRED_SHARED | PASS_SCOPED / PASS_SCOPED_ACTUAL_WSL2 | SCOPED_PASS_CORE_AUTOMATED_WSL2 | actual_evidence | w09_r05_semantic_review |
| Ch02/2.1 | REQUIRED_SHARED | PASS_SCOPED / PASS_SCOPED_ACTUAL_WSL2 | SCOPED_PASS_CORE_AUTOMATED_WSL2 | actual_evidence | r14_targeted_semantic_review |
| Ch02/2.2 | REQUIRED_GUI | PASS_SCOPED / PASS_SCOPED_ACTUAL_WSL2 | SCOPED_PASS_CORE_AUTOMATED_WSL2 | actual_evidence | r14_targeted_semantic_review |
| Ch02/2.3 | REQUIRED_GUI | PASS_SCOPED / PASS_SCOPED_ACTUAL_WSL2 | SCOPED_PASS_CORE_AUTOMATED_WSL2 | actual_evidence | r14_targeted_semantic_review |
| Ch02/2.4 | REQUIRED_GUI | PASS_SCOPED / PASS_SCOPED_ACTUAL_WSL2 | SCOPED_PASS_CORE_AUTOMATED_WSL2 | actual_evidence | w09_r05_semantic_review |
| Ch02/2.5 | REQUIRED_SHARED | PASS_SCOPED / PASS_SCOPED_ACTUAL_WSL2 | SCOPED_PASS_CORE_AUTOMATED_WSL2 | actual_evidence | r11_recovered_prior_semantic_review |
| Ch02/2.6 | REQUIRED_SHARED | PASS_SCOPED / PASS_SCOPED_ACTUAL_WSL2 | SCOPED_PASS_CORE_AUTOMATED_WSL2 | actual_evidence | r11_recovered_prior_semantic_review |
| Ch02/2.7 | REQUIRED_GUI | PASS_SCOPED / PASS_SCOPED_ACTUAL_WSL2 | SCOPED_PASS_CORE_AUTOMATED_WSL2 | actual_evidence | r14_targeted_semantic_review |
| Ch02/2.8 | REQUIRED_SHARED | PASS_SCOPED / PASS_SCOPED_ACTUAL_WSL2 | SCOPED_PASS_CORE_AUTOMATED_WSL2 | actual_evidence | r14_targeted_semantic_review |
| Ch03/3.1 | REQUIRED_SHARED | PASS_SCOPED / LOCAL_SCOPED | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | w09_bookqa_sim_actual | r15_targeted_semantic_review |
| Ch03/3.2 | REQUIRED_GUI | PASS_SCOPED / LOCAL_SCOPED | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | 별도 상위 receipt 확인 필요 | r15_targeted_semantic_review |
| Ch03/3.3 | REQUIRED_SHARED | PARTIAL_LOCAL_SCOPE / LOCAL_SCOPED | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | w09_bookqa_sim_actual | w09_f04_targeted_semantic_review |
| Ch03/3.4 | REQUIRED_GUI | PASS_SCOPED / ACTUAL_WSLG_WORLD_CLOCK_NORMAL_EXIT_SCOPED_PASS_HISTORY_RED | SCOPED_EVIDENCE_JOINED_GUI_RECOVERY_PASS_LIMITATIONS_PRESERVED | w09_r04_gui_terminal, w09_bookqa_sim_actual | w09_f04_targeted_semantic_review |
| Ch03/3.5 | REQUIRED_SHARED | HISTORICAL_SCOPE_REUSED / ACTUAL_WSLG_NEXT_RVIZ_JOINT_TF_RECOVERY_SCOPED_PASS_GUI_SIGINT_RED | SCOPED_EVIDENCE_JOINED_GUI_RECOVERY_PASS_LIMITATIONS_PRESERVED | w09_r04_gui_terminal | r15_targeted_semantic_review |
| Ch03/3.6 | REQUIRED_SHARED | PASS_SCOPED / LOCAL_FUNCTION_EVIDENCE_GAZEBO_TERMINATION_RED | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | w09_bookqa_sim_actual | w09_f04_targeted_semantic_review |
| Ch03/3.7 | REQUIRED_SHARED | PASS_SCOPED / LOCAL_FUNCTION_EVIDENCE_GAZEBO_TERMINATION_RED | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | w09_bookqa_sim_actual | r15_targeted_semantic_review |
| Ch03/3.8 | REQUIRED_SHARED | PASS_SCOPED / LOCAL_FUNCTION_EVIDENCE_GAZEBO_TERMINATION_RED | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | w09_bookqa_sim_actual | r15_targeted_semantic_review |
| Ch03/3.9 | REQUIRED_GUI_GAP_ONLY | HISTORICAL_SCOPE_REUSED / LOCAL_FUNCTION_EVIDENCE_GAZEBO_TERMINATION_RED | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | 별도 상위 receipt 확인 필요 | r15_targeted_semantic_review |
| Ch04/4.1 | REQUIRED_SHARED | PASS_SCOPED / LOCAL_SCOPED | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | 별도 상위 receipt 확인 필요 | r16_targeted_semantic_review |
| Ch04/4.2 | REQUIRED_SHARED | PASS_SCOPED / LOCAL_SCOPED | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | 별도 상위 receipt 확인 필요 | w09_f04_targeted_semantic_review |
| Ch04/4.3 | REUSE_SCOPED_PLUS_GUI | PASS_SCOPED / LOCAL_SCOPED | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | 별도 상위 receipt 확인 필요 | w09_r05_semantic_review |
| Ch04/4.4 | REUSE_SCOPED_PLUS_GUI | PASS_SCOPED / LOCAL_SCOPED | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | 별도 상위 receipt 확인 필요 | w09_r05_semantic_review |
| Ch04/4.5 | REQUIRED_SHARED | PARTIAL_LOCAL_SCOPE / LOCAL_SCOPED | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | 별도 상위 receipt 확인 필요 | r16_targeted_semantic_review |
| Ch04/4.6 | REQUIRED_SHARED | PARTIAL_LOCAL_SCOPE / LOCAL_FUNCTION_EVIDENCE_GAZEBO_TERMINATION_RED | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | 별도 상위 receipt 확인 필요 | r16_targeted_semantic_review |
| Ch04/4.7 | REUSE_SCOPED_PLUS_GUI | HISTORICAL_SCOPE_REUSED / LOCAL_FUNCTION_EVIDENCE_GAZEBO_TERMINATION_RED | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | 별도 상위 receipt 확인 필요 | w09_f04_targeted_semantic_review |
| Ch05/5.1 | REQUIRED_SHARED | PASS_SCOPED / LOCAL_SCOPED | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | w09_bookqa_sim_actual | r16_targeted_semantic_review |
| Ch05/5.2 | REQUIRED_SHARED | PASS_SCOPED / LOCAL_FUNCTION_EVIDENCE_GAZEBO_TERMINATION_RED | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | w09_bookqa_sim_actual | w09_f04_targeted_semantic_review |
| Ch05/5.3 | REUSE_SCOPED_PLUS_GUI | PASS_SCOPED / LOCAL_FUNCTION_EVIDENCE_GAZEBO_TERMINATION_RED | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | w09_bookqa_sim_actual | w09_r05_semantic_review |
| Ch05/5.4 | REQUIRED_SHARED | PASS_SCOPED / LOCAL_FUNCTION_EVIDENCE_GAZEBO_TERMINATION_RED | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | w09_bookqa_sim_actual | r16_targeted_semantic_review |
| Ch05/5.5 | REQUIRED_GUI | PARTIAL_LOCAL_SCOPE / LOCAL_FUNCTION_EVIDENCE_GAZEBO_TERMINATION_RED | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | w09_bookqa_sim_actual | r16_targeted_semantic_review |
| Ch05/5.6 | REUSE_SCOPED_PLUS_GUI | PASS_SCOPED / LOCAL_FUNCTION_EVIDENCE_GAZEBO_TERMINATION_RED | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | 별도 상위 receipt 확인 필요 | r16_targeted_semantic_review |
| Ch06/6.1 | REQUIRED_SHARED | SCOPED_ACTUAL_PASS / ACTUAL_WSL2_SCOPED_PASS | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | 별도 상위 receipt 확인 필요 | r13_targeted_semantic_review |
| Ch06/6.2 | REQUIRED_SHARED | HISTORICAL_SCOPE_OR_INSTALLED_MODEL_ONLY / NO_NEW_FULL_RUNTIME | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | 별도 상위 receipt 확인 필요 | r11_targeted_semantic_review |
| Ch06/6.3 | REQUIRED_GUI | HISTORICAL_SCOPE_OR_INSTALLED_MODEL_ONLY / NO_NEW_FULL_RUNTIME | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | 별도 상위 receipt 확인 필요 | r11_targeted_semantic_review |
| Ch06/6.4 | REUSE_SCOPED_PLUS_INSTALL | HISTORICAL_SCOPE_OR_INSTALLED_MODEL_ONLY / NO_NEW_FULL_RUNTIME | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | 별도 상위 receipt 확인 필요 | w09_r05_semantic_review |
| Ch06/6.5 | REUSE_SCOPED_PLUS_INSTALL | HISTORICAL_SCOPE_OR_INSTALLED_MODEL_ONLY / NO_NEW_FULL_RUNTIME | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | 별도 상위 receipt 확인 필요 | r10_targeted_semantic_review |
| Ch06/6.6 | REQUIRED_GUI_GAP_ONLY | SCOPED_ACTUAL_PASS / ACTUAL_WSL2_SCOPED_PASS__GAZEBO_TERMINATION_RED | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | r19_actual_moveitpy_terminal, r20_scoped_evidence_join | r11_targeted_semantic_review |
| Ch06/6.7 | REUSE_SCOPED | HISTORICAL_SCOPE_OR_INSTALLED_MODEL_ONLY / NO_NEW_FULL_RUNTIME | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | 별도 상위 receipt 확인 필요 | r13_targeted_semantic_review |
| Ch07/7.1 | REQUIRED_SHARED | HISTORICAL_SCOPE_OR_INSTALLED_MODEL_ONLY / NO_NEW_FULL_RUNTIME | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | 별도 상위 receipt 확인 필요 | r13_targeted_semantic_review |
| Ch07/7.2 | REQUIRED_GUI_GAP_ONLY | SCOPED_ACTUAL_PASS / ACTUAL_WSL2_SCOPED_PASS__GAZEBO_TERMINATION_RED | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | 별도 상위 receipt 확인 필요 | r11_targeted_semantic_review |
| Ch07/7.3 | REQUIRED_SHARED | SCOPED_ACTUAL_PASS / ACTUAL_WSL2_SCOPED_PASS | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | 별도 상위 receipt 확인 필요 | w09_r05_semantic_review |
| Ch07/7.4 | REQUIRED_SHARED | SCOPED_ACTUAL_PASS / ACTUAL_WSL2_SCOPED_PASS | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | 별도 상위 receipt 확인 필요 | r12_targeted_semantic_review |
| Ch07/7.5 | REQUIRED_SHARED | SCOPED_ACTUAL_PASS / ACTUAL_WSL2_SCOPED_PASS | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | 별도 상위 receipt 확인 필요 | r12_targeted_semantic_review |
| Ch07/7.6 | REQUIRED_SHARED | HISTORICAL_SCOPE_OR_INSTALLED_MODEL_ONLY / ACTUAL_WSL2_SCOPED_PASS | SCOPED_ACTUAL_BOOKQA_GRIPPER_FUNCTION_AND_CLEAN_SHUTDOWN_PASS | r12_actual | r11_targeted_semantic_review |
| Ch07/7.7 | HOLD_FULL_PHYSICAL_COMPONENT_ONLY | G01_ACTUAL_PASS_FULL_PICK_BLOCKED / G01_ONLY_FULL_PICK_BLOCKED | FULL_PICK_BLOCKED_G01_LOCAL_PASS | r12_historical_component_join, r21_scoped_evidence_join | r11_recovered_prior_semantic_review |
| Ch08/8.1 | REQUIRED_SHARED | SCOPED_ACTUAL_PASS / ACTUAL_WSL2_SCOPED_PASS | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | w09_bookqa_sim_actual | r19_targeted_semantic_review |
| Ch08/8.2 | REQUIRED_GUI | SCOPED_ACTUAL_PASS / ACTUAL_WSL2_SCOPED_PASS | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | w09_bookqa_sim_actual | r11_followup_targeted_semantic_review |
| Ch08/8.3 | REQUIRED_SHARED | SCOPED_ACTUAL_PASS / ACTUAL_WSL2_SCOPED_PASS | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | w09_bookqa_sim_actual | r11_followup_targeted_semantic_review |
| Ch08/8.4 | REQUIRED_SHARED | SCOPED_ACTUAL_PASS / ACTUAL_WSL2_SCOPED_PASS | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | 별도 상위 receipt 확인 필요 | r11_recovered_prior_semantic_review |
| Ch08/8.5 | REQUIRED_SHARED | SCOPED_ACTUAL_PASS / ACTUAL_WSL2_SCOPED_PASS | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | 별도 상위 receipt 확인 필요 | r11_followup_targeted_semantic_review |
| Ch08/8.6 | REUSE_SCOPED_NO_TRAIN | HISTORICAL_SCOPE_REUSED_OR_MODEL_BUILD_ONLY / NO_NEW_FULL_RUNTIME | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | 별도 상위 receipt 확인 필요 | r19_targeted_semantic_review |
| Ch08/8.7 | FAIL_PERFORMANCE_RETAIN_EVALUATION_ONLY | FAIL_0_OF_10_HISTORICAL_NOT_REPEATED / NO_NEW_PPO_EVAL | HISTORICAL_FROZEN_PPO_PERFORMANCE_FAIL | 별도 상위 receipt 확인 필요 | r19_targeted_semantic_review |
| Ch08/8.8 | REUSE_SCOPED | SCOPED_ACTUAL_PASS / ACTUAL_WSL2_SCOPED_PASS | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | 별도 상위 receipt 확인 필요 | r19_targeted_semantic_review |
| Ch09/9.1 | REQUIRED_SHARED | HISTORICAL_SCOPE_REUSED_OR_MODEL_BUILD_ONLY / NO_NEW_FULL_RUNTIME | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | r20_scoped_evidence_join | r20_targeted_semantic_review |
| Ch09/9.2 | REQUIRED_SHARED | HISTORICAL_SCOPE_REUSED_OR_MODEL_BUILD_ONLY / NO_NEW_FULL_RUNTIME | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | r20_scoped_evidence_join | r20_targeted_semantic_review |
| Ch09/9.3 | REQUIRED_SHARED | HISTORICAL_SCOPE_REUSED_OR_MODEL_BUILD_ONLY / NO_NEW_FULL_RUNTIME | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | 별도 상위 receipt 확인 필요 | r21_targeted_semantic_review |
| Ch09/9.4 | REQUIRED_SHARED | SCOPED_ACTUAL_PASS / ACTUAL_WSL2_SCOPED_PASS__GAZEBO_TERMINATION_RED | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | 별도 상위 receipt 확인 필요 | r06_targeted_semantic_review |
| Ch09/9.5 | REQUIRED_GUI | SCOPED_ACTUAL_PASS / ACTUAL_WSL2_SCOPED_PASS__GAZEBO_TERMINATION_RED | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | r20_scoped_evidence_join | r20_targeted_semantic_review |
| Ch09/9.6 | REQUIRED_SHARED | SCOPED_ACTUAL_PASS / ACTUAL_WSL2_SCOPED_PASS__GAZEBO_TERMINATION_RED | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | 별도 상위 receipt 확인 필요 | r21_targeted_semantic_review |
| Ch09/9.7 | REUSE_SCOPED | HISTORICAL_SCOPE_REUSED_OR_MODEL_BUILD_ONLY / NO_NEW_FULL_RUNTIME | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | 별도 상위 receipt 확인 필요 | r21_targeted_semantic_review |
| Ch09/9.8 | REUSE_SCOPED_PLUS_GUI | HISTORICAL_SCOPE_REUSED_OR_MODEL_BUILD_ONLY / NO_NEW_FULL_RUNTIME | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | 별도 상위 receipt 확인 필요 | r21_targeted_semantic_review |
| Ch10/10.1 | REQUIRED_RECOVERED_SCOPED_PENDING_READER_JOIN | NOT_RUN / NOT_RUN | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | ch10_l4_join, w09_r01_command_join, r10_evidence_reuse | r13_followup_targeted_semantic_review |
| Ch10/10.2 | REQUIRED_RECOVERED_SCOPED_PENDING_READER_JOIN | NOT_RUN / NOT_RUN | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | ch10_l4_join, w09_r01_command_join, r10_evidence_reuse | r13_followup_targeted_semantic_review |
| Ch10/10.3 | REQUIRED_RECOVERED_SCOPED_PENDING_READER_JOIN | NOT_RUN / NOT_RUN | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | ch10_l4_join, w09_r01_command_join, r10_evidence_reuse | r13_followup_targeted_semantic_review |
| Ch10/10.4 | REQUIRED_RECOVERED_SCOPED_PENDING_READER_JOIN | NOT_RUN / NOT_RUN | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | ch10_l4_join, w09_r01_command_join, r10_evidence_reuse | proof_semantic_review |
| Ch10/10.5 | REQUIRED_RECOVERED_SCOPED_PENDING_READER_JOIN | NOT_RUN / NOT_RUN | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | ch10_l4_join, w09_r01_command_join, r10_evidence_reuse | r21_targeted_semantic_review |
| Ch10/10.6 | REQUIRED_RECOVERED_SCOPED_PENDING_READER_JOIN | NOT_RUN / NOT_RUN | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | ch10_l4_join, w09_r01_command_join, r10_evidence_reuse | r21_targeted_semantic_review |
| Ch10/10.7 | REQUIRED_RECOVERED_SCOPED_PENDING_READER_JOIN | NOT_RUN / NOT_RUN | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | ch10_l4_join, w09_r01_command_join, r10_evidence_reuse | r21_targeted_semantic_review |
| Ch10/10.8 | REQUIRED_RECOVERED_SCOPED_PENDING_READER_JOIN | NOT_RUN / NOT_RUN | SCOPED_EVIDENCE_JOINED_NOT_FULL_ACCEPTANCE | ch10_l4_join, w09_r01_command_join, r10_evidence_reuse | r21_targeted_semantic_review |
| Ch11/11.1 | REQUIRED_SHARED | SCOPED_ACTUAL_PASS / ACTUAL_WSL2_SCOPED_PASS | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | r10_actual_scope, r11_integrated_actual_join, r12_safety_reuse | r12_targeted_semantic_review |
| Ch11/11.2 | REQUIRED_GUI | SCOPED_ACTUAL_PASS / ACTUAL_WSL2_SCOPED_PASS__GAZEBO_TERMINATION_RED | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | r11_integrated_actual_join, r11_gui_safety_join | r09_targeted_semantic_review |
| Ch11/11.3 | REQUIRED_SHARED | SCOPED_ACTUAL_PASS / ACTUAL_WSL2_SCOPED_PASS__GAZEBO_TERMINATION_RED | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | 별도 상위 receipt 확인 필요 | r09_targeted_semantic_review |
| Ch11/11.4 | REQUIRED_SHARED | SCOPED_ACTUAL_PASS / ACTUAL_WSL2_SCOPED_PASS__GAZEBO_TERMINATION_RED | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | 별도 상위 receipt 확인 필요 | r09_targeted_semantic_review |
| Ch11/11.5 | REQUIRED_GUI | SCOPED_ACTUAL_PASS / ACTUAL_WSL2_SCOPED_PASS__GAZEBO_TERMINATION_RED | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | r10_actual_scope, r11_integrated_actual_join, r11_gui_safety_join, r20_scoped_evidence_join | r06_targeted_semantic_review |
| Ch11/11.6 | REQUIRED_SHARED | SCOPED_ACTUAL_PASS / ACTUAL_WSL2_SCOPED_PASS__GAZEBO_TERMINATION_RED | SCOPED_LOCAL_AND_HISTORICAL_JOIN_REVIEWED | r11_integrated_actual_join, r11_gui_safety_join | r09_targeted_semantic_review |
| Ch11/11.7 | REQUIRED_OFFICIAL_CLI_ONLY | SCOPED_ACTUAL_PASS / ACTUAL_WSL2_SCOPED_PASS__GAZEBO_TERMINATION_RED | OFFICIAL_CLI_PASS_ORIGINAL_SERVICE_FAIL | r10_actual_scope, r11_integrated_actual_join, r11_gui_safety_join | r07_targeted_semantic_review |
| Ch12/12.1 | REQUIRED_GUI | SCOPED_PASS_ACTUAL_SELECTED_FUNCTIONS / SCOPED_PASS_ACTUAL_USER_OBSERVED_GUI_NORMAL_EXIT | SCOPED_ACTUAL_FUNCTION_AND_GUI_PASS_REMAINING_CRITERIA_REVIEW | w07_h04_gui_actual, w07_h04_function_actual, w07_h04_wheel_replay_actual, r10_actual_scope | r06_targeted_semantic_review |
| Ch12/12.2 | REQUIRED_SHARED | SCOPED_PASS_ACTUAL_SELECTED_FUNCTIONS / SCOPED_PASS_ACTUAL_USER_OBSERVED_GUI_NORMAL_EXIT__CTRL_C_130 | SCOPED_ACTUAL_FUNCTION_AND_GUI_PASS_REMAINING_CRITERIA_REVIEW | w07_h04_gui_actual, w07_h04_function_actual, w07_h04_wheel_replay_actual | r08_targeted_semantic_review |
| Ch12/12.3 | REQUIRED_SHARED | SCOPED_PASS_ACTUAL_SELECTED_FUNCTIONS / SCOPED_PASS_ACTUAL_USER_OBSERVED_GUI_NORMAL_EXIT | SCOPED_ACTUAL_FUNCTION_AND_GUI_PASS_REMAINING_CRITERIA_REVIEW | w07_h04_gui_actual, w07_h04_function_actual, w07_h04_wheel_replay_actual | r08_targeted_semantic_review |
| Ch12/12.4 | REUSE_SCOPED_NO_TRAIN | SCOPED_PASS_ACTUAL_LOCOMOTION_REPLAY_ONLY / NOT_RUN | SCOPED_ACTUAL_LOCOMOTION_REPLAY_PASS_GOAL_TRAINING_PROVENANCE_HOLD | w07_h04_wheel_replay_actual | r10_targeted_semantic_review |
| Ch12/12.5 | REQUIRED_SHARED | SCOPED_PASS_ACTUAL_SELECTED_FUNCTIONS / SCOPED_PASS_ACTUAL_USER_OBSERVED_GUI_NORMAL_EXIT | SCOPED_ACTUAL_FUNCTION_AND_GUI_PASS_REMAINING_CRITERIA_REVIEW | w07_h04_gui_actual, w07_h04_function_actual, w07_h04_wheel_replay_actual | r08_targeted_semantic_review |
| Ch12/12.6 | REQUIRED_SHARED | SCOPED_PASS_ACTUAL_SELECTED_FUNCTIONS / SCOPED_PASS_ACTUAL_USER_OBSERVED_GUI_NORMAL_EXIT | SCOPED_ACTUAL_FUNCTION_AND_GUI_PASS_REMAINING_CRITERIA_REVIEW | w07_h04_gui_actual, w07_h04_function_actual, w07_h04_wheel_replay_actual | r08_targeted_semantic_review |
| Ch12/12.7 | REUSE_OR_MINIMAL_UNIT | SCOPED_PASS_ACTUAL_SELECTED_FUNCTIONS / NOT_RUN | SCOPED_ACTUAL_ROBUST_FUNCTION_PASS_REMAINING_CRITERIA_REVIEW | w07_h04_function_actual, w07_h04_wheel_replay_actual | r07_targeted_semantic_review |
| Ch12/12.8 | REQUIRED_GUI_GAP_ONLY | SCOPED_PASS_ACTUAL_CORE_DRY_RUN_AND_BOTH_BACKEND_FUNCTION / SCOPED_ACTUAL_MUJOCO_CLEAN_GAZEBO_HEADLESS_SHUTDOWN_RED | SCOPED_ACTUAL_ROS_FUNCTION_AND_DDS_FIXTURE_PASS_GAZEBO_VENDOR_DIAGNOSTIC_RED_OTHER_GATE_HOLD | w07_h04_function_actual, w07_h04_wheel_replay_actual, w07_h04_ros_actual, r09_reuse_review, r20_scoped_evidence_join, r21_scoped_evidence_join | r07_targeted_semantic_review |
| Ch13/13.1 | REUSE_SCOPED | NOT_RUN / NOT_RUN | NOT_RUN | r02_preliminary_evidence | r21_targeted_semantic_review |
| Ch13/13.2 | REQUIRED_SHARED | NOT_RUN / NOT_RUN | NOT_RUN | r02_preliminary_evidence | r10_targeted_semantic_review |
| Ch13/13.3 | REQUIRED_SHARED | NOT_RUN / NOT_RUN | NOT_RUN | r02_preliminary_evidence | r10_targeted_semantic_review |
| Ch13/13.4 | REQUIRED_SHARED | NOT_RUN / NOT_RUN | NOT_RUN | r02_preliminary_evidence | r10_targeted_semantic_review |
| Ch13/13.5 | REUSE_SCOPED | NOT_RUN / NOT_RUN | NOT_RUN | r02_preliminary_evidence | r21_targeted_semantic_review |
| Ch13/13.6 | REUSE_SCOPED_NO_PICK | NOT_RUN / NOT_RUN | NOT_RUN | r02_preliminary_evidence | r21_targeted_semantic_review |
| Ch13/13.7 | REUSE_SCOPED_NO_FULL_BT | NOT_RUN / NOT_RUN | NOT_RUN | r02_preliminary_evidence | r21_targeted_semantic_review |
| Ch13/13.8 | REQUIRED_BASIC_ONLY | CURRENT_BASIC_LINUX_CI_SCOPED_PASS_10_OF_10 / ACTUAL_WSL2_BASIC_SOFTWARE_PROFILE_SCOPED_PASS_10_OF_10 | SCOPED_NATIVE_BASIC_PASS_SOFTWARE_PROFILE_D09_PENDING | r02_preliminary_evidence, w08_basic_current_evidence, w08_d02_trace_terminal, w08_d04_terminal_geometry, w08_native_carrot_terminal, w08_basic_terminal_repair, r10_evidence_reuse | proof_semantic_review |
| Ch14/14.1 | REUSE_CI_SCOPED | NOT_RUN / NOT_RUN | NOT_RUN | r02_preliminary_evidence, w09_ch14_source_join | r18_targeted_semantic_review |
| Ch14/14.2 | REUSE_CI_SCOPED | NOT_RUN / NOT_RUN | NOT_RUN | r02_preliminary_evidence, w09_ch14_source_join | r18_targeted_semantic_review |
| Ch14/14.3 | REUSE_CI_SCOPED | NOT_RUN / NOT_RUN | NOT_RUN | r02_preliminary_evidence, w09_ch14_source_join | r18_targeted_semantic_review |
| Ch14/14.4 | REUSE_OWNER_AFFECTED_ONLY | NOT_RUN / NOT_RUN | NOT_RUN | r02_preliminary_evidence, w09_ch14_source_join | r18_targeted_semantic_review |
| Ch14/14.5 | REUSE_CI_SCOPED | NOT_RUN / NOT_RUN | NOT_RUN | r02_preliminary_evidence, w09_ch14_source_join | r18_targeted_semantic_review |
| Ch14/14.6 | REUSE_CI_SCOPED | NOT_RUN / NOT_RUN | NOT_RUN | r02_preliminary_evidence, w09_ch14_source_join | r18_targeted_semantic_review |
| Ch14/14.7 | REUSE_OWNER_AFFECTED_ONLY | NOT_RUN / NOT_RUN | NOT_RUN | r02_preliminary_evidence, w09_ch14_source_join | proof_semantic_review |
| Ch14/14.8 | REUSE_OWNER_AFFECTED_ONLY | NOT_RUN / NOT_RUN | NOT_RUN | r02_preliminary_evidence, w09_ch14_source_join, g07_original_reuse_rejoin | proof_semantic_review |
| Ch14/14.9 | REUSE_OWNER_AFFECTED_ONLY | NOT_RUN / NOT_RUN | NOT_RUN | r02_preliminary_evidence, w09_ch14_source_join, g07_original_reuse_rejoin | proof_semantic_review |
| Ch13/support/LAB_13_5_REUSE_GUIDE_KO.md | SUPPORTING_NOT_SEPARATE_RUNTIME | UNSET / UNSET | NOT_RUN | r02_preliminary_evidence | r21_targeted_semantic_review |
| Ch13/support/LAB_13_5_REUSE_R2_GUIDE_KO.md | SUPPORTING_NOT_SEPARATE_RUNTIME | UNSET / UNSET | NOT_RUN | r02_preliminary_evidence | r21_targeted_semantic_review |
| Ch13/support/LAB_13_8_SYSTEM_VALIDATION_GUIDE_KO.md | SUPPORTING_NOT_SEPARATE_RUNTIME | UNSET / UNSET | NOT_RUN | r02_preliminary_evidence | r21_targeted_semantic_review |

## 원고 대조 결과 전달용 인덱스
기존 원장에 저장된 검토 결과를 재정리. 동일 행 복수 검토는 보존. 최신 교정본 확인 전 정오표 적용 완료로 판정하지 않는다.
| ID | 인쇄쪽 | 기존 검토 결과 | receipt |
|---|---|---|---|
| Ch01/1.1 | 3–6 | talker/listener 및 /chatter QoS/discovery 실습 의미 일치. ROS1 master discovery와 데이터 직접 전송 구분, zero-copy 조건 및 무조건 CPU-free 표현의 정정 권고. 실제 zero-copy/실시간 검수 아님. | W09_R05_CONTINUATION_BOOKQA_CH05_CH06_CH07_CH08_PROOF_RECEIPT.json |
| Ch01/1.2 |  |  | W09_PROOF_ADMISSION_AND_OWNER_ACCESS_SETUP_RECEIPT.json |
| Ch01/1.3 | 10–15 | Topic/Service/Action 개념 및 turtlesim 예시 연결. 원고 SensorData/AddTwoInts/MoveRobot은 설명용 스키마; Ch01 생성 타입과 동일하다고 주장하지 않음. Spawn 실제 응답 공백 및 동기/비동기 설명 보완. | W09_R05_CONTINUATION_BOOKQA_CH05_CH06_CH07_CH08_PROOF_RECEIPT.json |
| Ch01/1.4 |  |  | W09_PROOF_ADMISSION_AND_OWNER_ACCESS_SETUP_RECEIPT.json |
| Ch01/1.5 |  | Printed --node_name -> Jazzy --node-name; actual BookQA generation confirmed five expected files and simple_controller entry point; current completed package test_node is separate. | W09_BOOKQA_FRESH_CORE_GUI_AND_PROOF_JOIN_RECEIPT.json |
| Ch01/1.6 | 24–28 | test_node, /my_robot_node, 1초 timer 일치. 코드 Count와 실제 Heartbeat/출력 예시를 일치시키고 rclpy.ok 종료 guard 반영 권고. 0.5초/2Hz 확장은 별도 범위. | W09_R05_CONTINUATION_BOOKQA_CH05_CH06_CH07_CH08_PROOF_RECEIPT.json |
| Ch01/1.7 | 28–31 | my_ai_robot_pkg/OpenCV/NumPy/launch/config는 설명용 예시, 실제 my_robot_controller 구조와 구분. rosdep -r은 전 항목 성공 보장 아님; jazzy 명시 및 라이선스 TODO 범위 구분. 제품 결함 확인되지 않음. | W09_R05_CONTINUATION_BOOKQA_CH05_CH06_CH07_CH08_PROOF_RECEIPT.json |
| Ch02/2.1 | 32–37 | Node logical entity, single executor scope, timer/log and battery clamp, actual existing package and shutdown | W10_R14_CH02_PROOF_CH07_SCOPE_CH14_G07_ASSET_RECEIPT.json |
| Ch02/2.2 | 37–43 | CLI YAML, discovery/QoS/command authority and diagnosis limitations; no simultaneous teleop/pub | W10_R14_CH02_PROOF_CH07_SCOPE_CH14_G07_ASSET_RECEIPT.json |
| Ch02/2.3 | 43–47 | Twist x2/wz1 and 2Hz, history depth not latency or safety guarantee; no loss-free/always nonblocking or control algorithm claim | W10_R14_CH02_PROOF_CH07_SCOPE_CH14_G07_ASSET_RECEIPT.json |
| Ch02/2.4 | 48–51 | 실제 Spawn client는 discovery/response 각각 5초 제한, 중복 빈 응답 및 서버 부재 오류 로그와 RC0 구분. 원고 무제한 대기 수정 권고. add service 양수/음수 검수 기존 실제 증거 재사용. | W09_BOOKQA_CH06_CH07_ACTUAL_CH09_CH12_GAP_PROOF_RECEIPT.json |
| Ch02/2.5 |  | Actual three-field HardwareStatus, generated area service and CountUntil action in repository. Area service type exists, not an implemented area server; actual publisher received 3 samples. | W09_BOOKQA_FRESH_CORE_GUI_AND_PROOF_JOIN_RECEIPT.json |
| Ch02/2.6 |  | Printed server relies on MultiThreadedExecutor without explicit callback group; actual uses ReentrantCallbackGroup and 2 threads; client uses wait_for_server timeout 5 s, unlike printed indefinite wait. Goal range and cancellation terminal result distinguished; actual valid/invalid/cancel scope verified. | W09_BOOKQA_FRESH_CORE_GUI_AND_PROOF_JOIN_RECEIPT.json |
| Ch02/2.7 | 62–67 | Launch frontend, intentional failure/remap recovery, event vs readiness, actual spawn wait bounded | W10_R14_CH02_PROOF_CH07_SCOPE_CH14_G07_ASSET_RECEIPT.json |
| Ch02/2.8 | 67–70 | Actual QoS String BE1 volatile, reliable compatibility, limited history/resources, transient local, deadline/liveliness not safety proof | W10_R14_CH02_PROOF_CH07_SCOPE_CH14_G07_ASSET_RECEIPT.json |
| Ch03/3.1 | 72–76 | 원고 2축 표기와 실제 1축/2링크, inertial origin 및 대각 값 차이. 물리 정확도/MuJoCo 직접 호환 보장 아님. | W10_R15_CH03_PROOF_READER_ERRATA_RECEIPT.json |
| Ch03/3.2 | 76–79 | 4링크/3조인트, 2 가동, Z/Y축, 0.5m 링크. 고정 기준 프레임과 물리 고정 구분. 1m 전방향 작업 반경 단정 금지. | W10_R15_CH03_PROOF_READER_ERRATA_RECEIPT.json |
| Ch03/3.3 |  |  | W09_BOOKQA_STATIC_TF_DEPENDENCY_AND_PROOF_JOIN_RECEIPT.json |
| Ch03/3.4 |  |  | W09_BOOKQA_STATIC_TF_DEPENDENCY_AND_PROOF_JOIN_RECEIPT.json |
| Ch03/3.5 | 87–89 | 정적 URDF link1 box/cylinder와 Gazebo Xacro box 구분, 중심/축 일치, 관성 독립 성분, 렌더링/충돌 비용 구분. | W10_R15_CH03_PROOF_READER_ERRATA_RECEIPT.json |
| Ch03/3.6 |  |  | W09_BOOKQA_STATIC_TF_DEPENDENCY_AND_PROOF_JOIN_RECEIPT.json |
| Ch03/3.7 | 95–98 | E1: 원고 축약 launch bridge 노드 누락 및 문자열 타입 처리 차이; 현재 launch 사용. world/entity 정합, create 실제 결과 및 sim time 범위. | W10_R15_CH03_PROOF_READER_ERRATA_RECEIPT.json |
| Ch03/3.8 | 98–102 | E1: 원고 명령 토픽 불일치; 현재 ROS /joint1/cmd_pos,/joint2/cmd_pos, Gazebo /model/my_robot/joint1/cmd_pos 등, ros/gz YAML 이름 구분. 50Hz 설정과 1ms step, joint2 gains. | W10_R15_CH03_PROOF_READER_ERRATA_RECEIPT.json |
| Ch03/3.9 | 102–106 | E1: teleop publisher 원고 경로 불일치. 기존 등록, 시작 0 발행, 유효 키만 갱신, TTY 복구; Q/Ctrl+C는 목표 취소/물리정지 아님. | W10_R15_CH03_PROOF_READER_ERRATA_RECEIPT.json |
| Ch04/4.1 | 108–111 | Static CLI fixture vs REP-105 map/odom continuity, camera axis rotation, TF single-parent and bounded interpolation | W10_R16_CH06_SOURCE_CH04_CH05_PROOF_CH14_COMMAND_RECEIPT.json |
| Ch04/4.2 |  |  | W09_BOOKQA_STATIC_TF_DEPENDENCY_AND_PROOF_JOIN_RECEIPT.json |
| Ch04/4.3 | 116–120 | 2m, .033s, .05rad 증분 및 접선 방향 일치. 실제 node 이름 dynamic_tf_broadcaster_node. 고정 증분과 timestamp 기반 이동 구분. 기존 63개 실제 TF 증거, RViz 수동 관측 미실행. | W09_BOOKQA_CH06_CH07_ACTUAL_CH09_CH12_GAP_PROOF_RECEIPT.json |
| Ch04/4.4 | 120–124 중심 | 기본 world/turtle_frame, police_bot은 기본 프레임 아님. Time() 최신 공통 시각과 Time.from_msg(stamp) 구분, extrapolation 예외 가능. 독립 listener BookQA 실제 증거 미확보. | W09_BOOKQA_CH06_CH07_ACTUAL_CH09_CH12_GAP_PROOF_RECEIPT.json |
| Ch04/4.5 | 125–129 | Ch03 display launch model arg, typed XML, optional JointState arrays, mock and dynamic/fixed TF boundary | W10_R16_CH06_SOURCE_CH04_CH05_PROOF_CH14_COMMAND_RECEIPT.json |
| Ch04/4.6 | 130–135 | E1 actual empty world /world/empty/model/my_robot/joint_state remap and joint2 command; correct filenames; base pose/force torque claim not implemented | W10_R16_CH06_SOURCE_CH04_CH05_PROOF_CH14_COMMAND_RECEIPT.json |
| Ch04/4.7 |  |  | W09_BOOKQA_STATIC_TF_DEPENDENCY_AND_PROOF_JOIN_RECEIPT.json |
| Ch05/5.1 | 143–148 | Existing 4-axis package and entrypoints, interface contract, open_loop_control true, gripper config only | W10_R16_CH06_SOURCE_CH04_CH05_PROOF_CH14_COMMAND_RECEIPT.json |
| Ch05/5.2 |  |  | W09_BOOKQA_STATIC_TF_DEPENDENCY_AND_PROOF_JOIN_RECEIPT.json |
| Ch05/5.3 | 153–157 | 모듈 simple_joint_controller, entrypoint simple_controller; 2초 발행과 1초 trajectory 구분. readiness 필요, 로그만으로 동작 성공 아님. 내부 feedback과 publisher open loop 구분. 모든 범위 초과 자동 거절 및 항상 cubic/quintic 단정 금지. | W09_BOOKQA_CH06_CH07_ACTUAL_CH09_CH12_GAP_PROOF_RECEIPT.json |
| Ch05/5.4 | 157–162 | Name-based joint2, missing velocity fallback not measurement, effort undeclared, 2s toggle 1s trajectory and rad units | W10_R16_CH06_SOURCE_CH04_CH05_PROOF_CH14_COMMAND_RECEIPT.json |
| Ch05/5.5 | 162–167 | E1 RViz file package-root path not inner module; actual volatile description QoS troubleshooting, fixed frame and joint-only mirror | W10_R16_CH06_SOURCE_CH04_CH05_PROOF_CH14_COMMAND_RECEIPT.json |
| Ch05/5.6 | 167–171 | E1 use sim time and current 3s measured ramp / DDS readiness / 0.15rad gate; 50Hz not 100Hz, no phase -0.5 or continuous safety certification | W10_R16_CH06_SOURCE_CH04_CH05_PROOF_CH14_COMMAND_RECEIPT.json |
| Ch06/6.1 | 173–176 | 원고 simple_ik_concept.py의 배열 기본인자·in-place update와 실제 1_simple_ik_concept.py의 독립 scalar seed 인자가 다르다. 실제 출력은 degree, FK는 radian. 1번 L1=L2=.5m, 4번 L1=L2=1m. pinv는 특이점에서 수렴/속도 제한을 보장하지 않는다. 해 없음 시 자동으로 가장 가까운 지점까지 이동한다는 보장은 없고 이 예제는 None을 반환한다. | W10_R13_CH06_UPSTREAM_CANDIDATE_AND_PROOF_RECEIPT.json |
| Ch06/6.2 | 177–183; targeted excerpts 179, 182–183 | Current KDL timeout 0.005, no position_only_ik key; proof 0.05 and position_only_ik true differ; audit_solver_config.py returned 404 at pin. Existing guide/config read and no generalized success-rate claims. | W10_R11_HISTORICAL_CI_PROOF_AND_HOST_ADMISSION_RECEIPT.json |
| Ch06/6.3 | 184–189; targeted excerpts 184–186 | Use Ch06 model/SRDF, actual five arm joints, two gripper joints, fixed virtual joint; prior guide prevents overwriting accepted package and duplicate fixed world attachment. Later page reread tool error; not full review or actual GUI verification. | W10_R11_HISTORICAL_CI_PROOF_AND_HOST_ADMISSION_RECEIPT.json |
| Ch06/6.4 | 190–194 | hello_moveit.py CLI 대신 hello_node, headless launch와 FakeSystem; named ready, link_wrist. arbitrary Cartesian 예시 검증 아님. 별도 FK-derived pose 경로, 현재 named 실제 PASS, 정상 destructor 및 Gazebo NOT_RUN. | W09_BOOKQA_CH06_CH07_ACTUAL_CH09_CH12_GAP_PROOF_RECEIPT.json |
| Ch06/6.5 | 195–196 | Printed 0.2m Y-Z Cartesian square vs actual PTP and four 0.04m X-Z LIN legs; use current guide and actual tolerances. |  |
| Ch06/6.6 | 198–201; targeted excerpts 200–201 | Actual Gazebo_moveit launch and dedicated CI probe, not manuscript demo_gazebo/hello_moveit or mock hello_node; older guide controller-only NOT_RUN boundary supplemented with historical integrated CI. | W10_R11_HISTORICAL_CI_PROOF_AND_HOST_ADMISSION_RECEIPT.json |
| Ch06/6.7 | 201–205 | 특이점은 Jacobian rank 저하이고 det=0은 정방 행렬에 한함. DLS 비교는 테스트 전용; TRAC-IK를 DLS와 동일시하거나 일반 MoveIt 설정만으로 특이점 보호를 보장하지 않는다. ACM은 충돌 허용 행렬이지 padding이 아니며 5cm 전방위 안전 여유 보장 아님. 5ms timeout은 예시, visual servoing은 유일한 해법 아님. 기존 수치 CI와 실제 로봇 안전을 구분. | W10_R13_CH06_UPSTREAM_CANDIDATE_AND_PROOF_RECEIPT.json |
| Ch07/7.1 | 207–210 | 원고의 개념 흐름은 depth/K 필요와 일치하나 7.1.4는 광선만 TF 변환하는 식으로 읽힐 수 있다. 실제 detector /camera/target_pixel PointStamped.z는 면적 px², target_valid Bool, transformer 실제 depth+K+TF 결과 /camera/target_3d_base. 현재 mission_controller는 target-ready/pregrasp 후보 발행, 통합 pick BLOCKED. 일회 계획 실행과 연속 visual servoing은 다르며 OpenCV/AI 성능·강건성 일반화 금지. | W10_R13_CH06_UPSTREAM_CANDIDATE_AND_PROOF_RECEIPT.json |
| Ch07/7.2 | 211–214 | Current original RGB-D with one world Sensors, image remap, optical TF; avoid reintroducing model Sensors; 30Hz configured not measured guarantee; later geometry CI distinct from GUI. | W10_R11_HISTORICAL_CI_PROOF_AND_HOST_ADMISSION_RECEIPT.json |
| Ch07/7.3 | 215–218 | 실제 /camera/processed_image 및 vision_basics; 원고 /camera/edge 및 my_robot_vision 수정 권고. Python // 주석 오류. ROS apt 기반 OpenCV/NumPy/cv_bridge ABI, BGR8→mono8 header 유지. synthetic ROS 실제 검수이며 카메라 GUI 아님. | W09_BOOKQA_CH06_CH07_ACTUAL_CH09_CH12_GAP_PROOF_RECEIPT.json |
| Ch07/7.4 | 218–225 | Actual vision_basics; PointStamped.header and pixel validity; false on no contour after decode, not guaranteed on decode failure; HSV not lighting invariant, largest contour not nearest, BEST_EFFORT not guaranteed delivery. | W10_R12_CH06_SHUTDOWN_CH07_GRIPPER_PROOF_RECEIPT.json |
| Ch07/7.5 | 226–232 | PointStamped, /camera/target_3d_base, no 0.5m depth fallback; original stamp TF, age .8s, sync .08s, depth .15–6m, optical frame; surface target is not object origin; Bool validity not stamped; no safety certification. | W10_R12_CH06_SHUTDOWN_CH07_GRIPPER_PROOF_RECEIPT.json |
| Ch07/7.6 | 232–236 | Current two prismatic joints .005/.020m, .025m limit, gripper_group_controller/FJT, result feedback wait; not single .08m, force control or arbitrary friction/interpenetration. Historical failure and termination-only result separately preserved. | W10_R11_HISTORICAL_CI_PROOF_AND_HOST_ADMISSION_RECEIPT.json |
| Ch07/7.7 |  |  | W09_OWNER_SETUP_RECHECK_AND_PROOF_TOC_JOIN_RECEIPT.json |
| Ch08/8.1 | 246–249 | E1: manuscript agent.learn(state,action,reward,next_state) is pseudocode, not SB3 API; reset on terminated OR truncated. Reader 3DOF obs12/action3, 6DOF obs18/action6; ROS not required; global RNG in 3DOF not fully seed-deterministic. | W10_R19_GATE_SCOPE_CH08_PROOF_AND_CH06_BUILD_ADMISSION_RECEIPT.json |
| Ch08/8.2 | 249–253 | Grid material omitted in manuscript snippet, actual full XML and run path; model/data distinction; previous drop and viewer evidence scoped. | W10_R11_GUI_SAFETY_PROOF_AND_CH06_REUSE_RECEIPT.json |
| Ch08/8.3 | 254–259 | 12 obs not 9; 3 actions, 0.01s*10=0.10s nominal, action*50 ctrl vs gear/actuator force; RNG and visual target limits retained. | W10_R11_GUI_SAFETY_PROOF_AND_CH06_REUSE_RECEIPT.json |
| Ch08/8.4 |  |  | W09_OWNER_SETUP_RECHECK_AND_PROOF_TOC_JOIN_RECEIPT.json |
| Ch08/8.5 | 268–272 | Actual calculate_reward weighted terms and real distance; old missing distance statement corrected, previous evaluation failure preserved. | W10_R11_GUI_SAFETY_PROOF_AND_CH06_REUSE_RECEIPT.json |
| Ch08/8.6 | 273–277 | E1: manuscript 1M steps differs from current full 2M; default 256-step smoke, 6DOF/18 obs, bounded 300-step TimeLimit, isolated output, real gradient/save/reload. Do not run unquoted pip version comparison or overwrite existing model. Clipped surrogate not a hard bound on all policy updates; smoke no convergence. | W10_R19_GATE_SCOPE_CH08_PROOF_AND_CH06_BUILD_ADMISSION_RECEIPT.json |
| Ch08/8.7 | 278–280 | E1: actual smoke_runs/*/tb not manuscript logs; finite real distance and explicit termination; frozen PPO 0/10 performance FAIL retained, evaluation scoped PASS only. RGB renderer returns no rgb_array so RecordVideo cannot be claimed; optional recording extension excluded from core gate. TensorBoard events vs actual browser separate. | W10_R19_GATE_SCOPE_CH08_PROOF_AND_CH06_BUILD_ADMISSION_RECEIPT.json |
| Ch08/8.8 | 280–283 | E1: manuscript copies already-randomized mass/friction/damping inside each reset, cumulative drift; current guide stores original once, randomization/noise/delay not implemented. Actual offline clip/EMA alpha .2, age and latch; no ROS actuator or hardware E-stop claim. | W10_R19_GATE_SCOPE_CH08_PROOF_AND_CH06_BUILD_ADMISSION_RECEIPT.json |
| Ch09/9.1 | 287–290 | Manuscript example hip/thigh mass differs from actual Xacro .20/.70 kg; actual total 12kg, 12 revolute/5 fixed/18 links. Hip axis +X, thigh/calf +Y; nonzero pitch origin. Cross-chapter RViz share lookup fixed, actual run separate. | W10_R20_READER_OVERLAY_GUI_PPO_PROOF_AND_RIGHTS_RECEIPT.json |
| Ch09/9.2 | 291–293 | Actual property hip_min/hip_max and leg macro, installed share paths differ from illustrative manuscript; local RViz config and explicit dependencies corrected. No new physical geometry. | W10_R20_READER_OVERLAY_GUI_PPO_PROOF_AND_RIGHTS_RECEIPT.json |
| Ch09/9.3 | 294–296 | 실제 thigh/calf 길이 .25m, 질량 .70/.50kg, 관성 원점 z=-.05m와 충돌 중심 z=-.125m를 구분한다. 균일 밀도 및 물리적 완벽성은 보장하지 않는다. | W10_R21_PROOF_15_TARGETED_REVIEW.json |
| Ch09/9.4 | 296–300 | 원고의 단일 topic_name 예제는 현행 YAML의 ros_topic_name/gz_topic_name 분리와 다름. ROS cmd_pos에는 /0/ 없음; Gz에는 /0/ 있음. /clock·joint_states GZ_TO_ROS, 12 command ROS_TO_GZ. RSP use_sim_time=True 현행 런치 명시. 기존 가이드의 false 가능 설명 정적 수정; 6 fenced blocks 불변. 기립·접촉·실제 파라미터 미실측. | W09_R06_CH11_DEMO_CH12_ENV_CAUSAL_AND_PROOF_RECEIPT.json |
| Ch09/9.5 | 301–304 targeted | Current canonical simulation launch explicitly sets use_sim_time=True; guide falsely describes missing parameter. Corrected canonical guidance; alternate launch is optional, no duplicate simulation. Corrected display cross-package lookup and manifest. | W10_R20_READER_OVERLAY_GUI_PPO_PROOF_AND_RIGHTS_RECEIPT.json |
| Ch09/9.6 | 305–310 | 실제 hip=0, thigh=-.6, calf=+1.2rad, 10Hz. 최초 12관절 실측 후 6초 smoothstep. hip P/D/I=20/1/.1, thigh·calf=70/2/.1. 본문 PD/부호/100Hz 설명 정정. | W10_R21_PROOF_15_TARGETED_REVIEW.json |
| Ch09/9.7 | 310–314 | ROS cmd_pos에는 /0/이 없고 Gazebo 쪽에만 있다. sine 중심 -.6, 진폭 .3rad, 요청 100Hz. JointState 이름으로 대응, stand_up 동시 실행 금지. | W10_R21_PROOF_15_TARGETED_REVIEW.json |
| Ch09/9.8 | 315–318 | 현재 9.5 기본 launch use_sim_time=True. base_footprint 및 실제 관절 이름·축을 확인한다. R20 12관절/4 foot TF 증거만 인정, 외란·동적 미끄럼 미검수. | W10_R21_PROOF_15_TARGETED_REVIEW.json |
| Ch10/10.1 | 319–324 | 100/50Hz 진입점, 12개 Float64 위치 목표/측정 JointState 구분, 실제 URDF/IK 치수와 영점, ZMP 및 타이머 한계. | W10_R13_CH10_PROOF_AND_APPROVED_SCOPE_REUSE_RECEIPT.json |
| Ch10/10.2 | 324–329 | dict (phase,is_swing), 구간 위상, False stance, 실제 walk offsets, modulo 갱신, 명령 접촉과 실측 구분. | W10_R13_CH10_PROOF_AND_APPROVED_SCOPE_REUSE_RECEIPT.json |
| Ch10/10.3 | 329–335 | body→hip 좌표 변환, 실제 stance API 및 두 구간 cycloid, 예제 높이, 상대 속도/실제 접지 구분. | W10_R13_CH10_PROOF_AND_APPROVED_SCOPE_REUSE_RECEIPT.json |
| Ch10/10.4 |  |  | W09_PROOF_ADMISSION_AND_OWNER_ACCESS_SETUP_RECEIPT.json |
| Ch10/10.5 | 342–346 (집중) | 본문 미정의 변수와 문자열 R 판정(RL 포함), IK 실패 임의 자세 적용은 개념 예시. 실제 trot_controllerFSM, G08 프로파일 gait_period .8, step_height .07, crouch .06, x_bias .15 및 저속 .05m/s부터 확인. | W10_R21_PROOF_15_TARGETED_REVIEW.json |
| Ch10/10.6 | 346–353 | 위상표와 실제 중립 자세 전환을 구분. /set_gait my_robot_interfaces/srv/SetGait 요청 및 실제 적용 상태 확인. pace/bound/crawl 독립 동적 성능 미검수. | W10_R21_PROOF_15_TARGETED_REVIEW.json |
| Ch10/10.7 | 353–359 | 본문 문자열 인덱싱 및 /joint_commands JointState 예시는 실제 계약 아님. quadruped_controller_ros2 50Hz, 12 Float64 cmd_pos, .5초 명령 만료 및 파라미터 검증. 명령 적분 odom은 실측 이동과 다르다. | W10_R21_PROOF_15_TARGETED_REVIEW.json |
| Ch10/10.8 | 359–361 | bridge 12 Float64 계약과 G08 프로파일 사용. 무명령 STAND와 제자리 보행 구분. .5m/s 고속·10/50N 외란 성공 보장하지 않으며 기존 FAIL/HOLD/NOT_RUN 유지. | W10_R21_PROOF_15_TARGETED_REVIEW.json |
| Ch11/11.1 | 364–368 | Command integration teaching demo separated from simulation observations. Fixed slip .9, timer .033s, timeout >.2s, no TF from demo. Not measured physical slip or actual physical stop. R06 119 odom scoped proof reused; original PDF bytes not rehashed. | W10_R12_CH07_HISTORICAL_COMPONENT_CH11_SAFETY_PROOF_RECEIPT.json |
| Ch11/11.2 | 369–371 | Actual package my_quadruped_bot, /imu/data_raw BEST_EFFORT, Float32MultiArray /imu/rpy_filtered; header.stamp dt, .2s reset and covariance checks. Alpha .98 not universally optimal; debug RPY not EKF input. |  |
| Ch11/11.3 | 372–375 | Actual lidar_safety publishes status JSON /lidar_safety/status, not /cmd_vel. Do not describe automatic emergency braking. Angle metadata, lidar_link, validity and freshness checks are diagnostic only. |  |
| Ch11/11.4 | 376–379 | Actual EKF 30Hz /simulation/odom→/odom/raw and /imu/data_raw, output /odom base_footprint; educational /ekf_lab/raw/filtered has publish_tf false. No calibrated encoder/slip compensation. New sim_odometry change affects lifecycle only. |  |
| Ch11/11.5 | 380–383 | 원고 quadruped_system/별도 localization launch, base_link, /scan, 직접 async node는 현행 my_quadruped_bot/SLAM_simulation의 단일 EKF, base_footprint, /scan/slam, upstream lifecycle launch와 다름. YAML solver/loop 설정도 다름. 원고 CLI 저장 방향은 일치하지만 현재 11.5 래퍼 10초 timeout 및 저장 경로 확인 필요; 11.7의 검증된 15초 CLI와 구분. map quality/loop closure는 미검수. | W09_R06_CH11_DEMO_CH12_ENV_CAUSAL_AND_PROOF_RECEIPT.json |
| Ch11/11.6 | 384–386 | Actual scan timestamp matching max_imu_delta .03s, max tilt 5deg, min interval .15s, covariance/frame/TF checks; /scan_stabilized. balanced/wide_search are profiles, not proven performance optimum. |  |
| Ch11/11.7 |  | p387–392 sample package/launch and reactive explorer differ; actual readiness gating and bounded duration, 15 s official CLI not 10 s internal auto save, full map completeness unproven |  |
| Ch12/12.1 | 395–397 | 원고 MDP·30 관측·12 정규화 토크 행동은 textbook 기본과 일치. 원고 단일 mj_step/done/False 예시는 실제 기본 5 substep, 100 Hz, 낙상 latch, 별도 truncated, reset 의무와 다름. 45 full 및 31 quaternion의 선택 모드와 기본 구분, 관측≠완전 Markov, stand≠학습 정책. 원고 예제 보완 권고. BookQA 새 실제 MuJoCo runtime 아직 미실행. | W09_R06_CH11_DEMO_CH12_ENV_CAUSAL_AND_PROOF_RECEIPT.json |
| Ch12/12.2 | 397–400 (targeted excerpts) | 31-dimensional quaternion observation and 10×.002=0.02 s agree. Printed robot.xml example not shipped as such: use packaged MJCF via compatibility import and guide; position vs torque and angular velocity qvel[3:6] actual, not linear qvel[:3]. No raw PDF byte rehash. | W09_R08_GUIDE_AND_PROOF_PARTIAL_RECEIPT.json |
| Ch12/12.3 | 403–407 | p403–404 example includes 3 user commands; p407 summary says 45 and omits commands. Correct 48; named joint indices, residual angles, action history and body-frame velocities. No new motion proof. | W09_R08_GUIDE_AND_PROOF_PARTIAL_RECEIPT.json |
| Ch12/12.4 | 412–413; TOC 408–413 | Use manifest and bundle environment; evaluation frequency in transitions/n_envs; final evaluation and separate deterministic test; no guaranteed stable walking. |  |
| Ch12/12.5 | 416–417 | Printed 2 goal features yield 47 and different layout; actual 48 with distance/sin/cos replacing [9:12] command; default progress scale 50, arrival radius .3, bonus10. Distance reduction is not automatically discounted policy-invariant PBRS. Goal performance not established. | W09_R08_GUIDE_AND_PROOF_PARTIAL_RECEIPT.json |
| Ch12/12.6 | 420–425 | p421 text 5m vs code 3m/all geoms. Actual 5m, 16/32 rays (64/80 obs), body origin +.12m, obstacle-only mask, seeded mocap layout; symmetric contact matching and clean-distance safety with dt, collision -100; inverse is linear proximity not reciprocal. No learned avoidance success. | W09_R08_GUIDE_AND_PROOF_PARTIAL_RECEIPT.json |
| Ch12/12.7 |  | p430 qfrc_applied[1,:2] incorrectly assumes body Cartesian array; use xfrc_applied[base_id,:3], clear in finally; qfrc_applied shape nv |  |
| Ch12/12.8 |  | p431–436 actual /imu/data_raw and /simulation/odom, named FR FL RR RL, action scale 0.35, actual applied action history, backend-specific position command and 50 Hz sim time; dry run default and freshness/expiry; not hardware proof |  |
| Ch13/13.1 | 439–442 | 통합 구조는 설계 해설. 기존 ch13_robot_description/ch13_control MuJoCo fixture 및 Gazebo 실패를 분리. 독자 Basic은 START_HERE_13_8_KO.md 우선, 전체 MoveIt 파지 성공을 주장하지 않는다. | W10_R21_PROOF_15_TARGETED_REVIEW.json |
| Ch13/13.2 | 445–447; TOC 443–447 | Actual 20 joints (12+6+2) all position controlled, not 18 or effort leg control. |  |
| Ch13/13.3 | 447–451 | 50Hz stand position control, WALK rejected, lifecycle arm-safe and rollback; no RT deadline guarantee or actual pick claim. |  |
| Ch13/13.4 | 453–456 | Actual odom transform, capture freshness; fixture geometry vs YOLO semantics; standing two-joint tracking is not mobile pick. |  |
| Ch13/13.5 | 457–461 | 범용 Nav2 설명과 실제 reuse gateway TwistStamped·fail-stop·정착 검증 구분. G1/G2 실패 실험은 역사 자료. 독자는 LAB_13_5_REUSE_GUIDE_KO.md 및 START_HERE_13_8_KO.md 우선. R5 및 Basic 범위를 확대하지 않는다. | W10_R21_PROOF_15_TARGETED_REVIEW.json |
| Ch13/13.6 | 462–467 | MoveItPy plan().execute()는 개념 예시. 실제 GetMotionPlan/GetCartesianPath, fraction=1 및 trajectory 검증 사용. collision padding 0 또는 ACM 무조건 해제 금지. M4 20g lift>=9cm, hold>=2sim s, 상대편차<=2cm, 접촉>=90%는 과거 해당 scope만 인정. Basic은 MoveIt 미실행. | W10_R21_PROOF_15_TARGETED_REVIEW.json |
| Ch13/13.7 | 467–472 | 배터리 조건 FAILURE는 다음 가지 실행을 유발할 수 있고 자동 취소 보장 없음. 안전 중단 가지·cancel/settle·latch 우선. mock과 실제 정상/저전압/held-cancel 분리. Basic navigate/find/finish만 인정. | W10_R21_PROOF_15_TARGETED_REVIEW.json |
| Ch13/13.8 |  |  | W09_PROOF_ADMISSION_AND_OWNER_ACCESS_SETUP_RECEIPT.json |
| Ch14/14.1 | 477–482 | E1: explicit model device, seeded NCHW forward-only, warmup, monotonic clock, transfer exclusion; expected performance not actual. | W10_R18_CLOCK_QOS_CAUSAL_CI_AND_CH14_PROOF_RECEIPT.json |
| Ch14/14.2 | 482–486 | E1: CPU ORT lock, opset13, static FP32 shapes and pinned publisher, seeded MLP not trained, parity not semantic accuracy. | W10_R18_CLOCK_QOS_CAUSAL_CI_AND_CH14_PROOF_RECEIPT.json |
| Ch14/14.3 | 486–492 | E1: TensorRT not implemented, optional GPU; actual ORT/OpenVINO CPU explicit FP32 and parity. | W10_R18_CLOCK_QOS_CAUSAL_CI_AND_CH14_PROOF_RECEIPT.json |
| Ch14/14.4 | 492–496 | E1: actual detector not dummy; pending latest/inflight, triple ATS, 50ms/300ms bounds, capture stamp and worker join. | W10_R18_CLOCK_QOS_CAUSAL_CI_AND_CH14_PROOF_RECEIPT.json |
| Ch14/14.5 | 496–500 | E1: conf_thresh not current param, startup-only model path, atomic validation without side effects, registry service terminal. | W10_R18_CLOCK_QOS_CAUSAL_CI_AND_CH14_PROOF_RECEIPT.json |
| Ch14/14.6 | 500–506 | E1: actual CPU ABC, monotonic/ROS age and count separation; Jetson GPU/FP16 and sudo pip not required. | W10_R18_CLOCK_QOS_CAUSAL_CI_AND_CH14_PROOF_RECEIPT.json |
| Ch14/14.7 |  |  | W09_PROOF_ADMISSION_AND_OWNER_ACCESS_SETUP_RECEIPT.json |
| Ch14/14.8 |  |  | W09_PROOF_ADMISSION_AND_OWNER_ACCESS_SETUP_RECEIPT.json |
| Ch14/14.9 |  |  | W09_PROOF_ADMISSION_AND_OWNER_ACCESS_SETUP_RECEIPT.json |
| Ch13/support/LAB_13_5_REUSE_GUIDE_KO.md | 457–461 (연계) | upstream 94개 고정 해시와 verify-only 사용. 최신 START_HERE 우선, 반복 빌드 불필요. 예전 feature branch/저자 경로는 역사 기록. | W10_R21_PROOF_15_TARGETED_REVIEW.json |
| Ch13/support/LAB_13_5_REUSE_R2_GUIDE_KO.md | 457–461 (연계) | 저자 Windows 절대경로를 현재 Git checkout root로 변경. R2는 지원 자료이며 독립 필수 실제 실행으로 중복 집계하지 않는다. | W10_R21_PROOF_15_TARGETED_REVIEW.json |
| Ch13/support/LAB_13_8_SYSTEM_VALIDATION_GUIDE_KO.md | 472–475 (연계) | 전체 미션·지표는 과거 개발 범위. 독자 Basic은 START_HERE_13_8_KO.md 우선. 10/10은 검사 항목이지 독립 미션 성공 10회가 아니다. 과거 actuator/lease 재생 금지. | W10_R21_PROOF_15_TARGETED_REVIEW.json |

## 최종 감사 미결 (A01–A08)
- A01: Ch07 Basic R21 실제 PASS, 기존 Full Mission BLOCKED 보존. Ch10 8개 L4 인정 scope 재사용 가능(별도 원본/reader gate 미승격). Ch13 13.2–13.4 등 행별 필수 기능/기존 증거를 원본 실행 범위와 연결해야 함. Ch14는 CI/Owner scope별 source/guide delta를 확인하여 G07 취득 장애와 분리.
- A02: 110/110 집중 대조는 완료; 출판사 수정 PDF 확인 HOLD.
- A03: 기존 R21 G07 검증 인정. 전체 110행의 원본 및 필수 기능 증거 참조를 독립 검토하는 단계가 남음. R2/R3 NOT_RUN은 역사적 snapshot이며 재실행 지시로 해석하지 않는다.
- A04: 대표 GUI 콘텐츠/안전·정지·다음 실습 복구 증거만 확인. 기존 Ch11 RViz 실화면 확인과 Gazebo 수동 화면 NOT_RUN 분리. 사용자 조작 미실행 보존.
- A05: 과거 FAIL/HOLD/RED/NOT_RUN 보존. 새 문서에 원장 기존 값을 그대로 인덱싱. 최종 독립 감사 아직 HOLD.
- A06: G07 원본 장기 보존 및 권리/지속 독자 취득 HOLD.
- A07: BookQA 실제 scoped PASS 활용, cold acquisition 및 reader 전체 범위 HOLD.
- A08: 최종 사용자 승인 NOT_RUN. main/reader 변경 금지.

다음: W10_R22_REQUIRED_SCOPE_EVIDENCE_JOIN_AND_EXTERNAL_CONFIRMATION. 기존 결과를 우선 연결하고 필수 독자 차단 공백만 신규 검수. 신규 실행/CI/유료 리소스/공개 배포 없음.
