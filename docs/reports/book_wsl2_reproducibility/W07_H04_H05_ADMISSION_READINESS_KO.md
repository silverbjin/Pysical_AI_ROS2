# W07 H04 증거 적격성·H05 독립 인수 준비 감사 (2026-12-09)

## 1. 설치와 소스 변경 영향
기준 54c7ecf8fcb01aa681e0f1ebabc5dde63a82df5f; 실제 설치 f114714ec66b3bfdb3676512e39b8f849207eba7; H03의 16/16 hash, rosdep, 3 packages, ABI 성공 재사용. 설치 반복 없음. 과거 CI 43151284864의 PIN 29b2b973df42cc9f9b6813a5767ae81781a5f811과 현재 설치 PIN에서 핵심 16파일 blob 일치 직접 확인. Compare 300파일 반환(상한 가능), 관찰된 Ch12 변경은 package.xml 1줄 제거. Ch11 변경 3파일 존재. CI 원본 아카이브 미회수 및 과거 native run exact-source provenance 미확정이므로 147/90/37 결과를 현재 runtime으로 승격하지 않는다.

## 2. 필수 실습별 실행 승인 준비
- 12.1: 30/45 observation, .01s, 12 actions, reset; actual human Viewer and close required. 검토한 기존 테스트 test_env.py (3개 함수); actual NOT_RUN.
- 12.2: 31 observation/.02s/position vs torque; normal CLI and actual Ctrl+C130 required. 검토한 기존 테스트 test_training_env.py (5개 함수); actual NOT_RUN.
- 12.3: 48 obs, reward sum, tilt/contact/truncation; explicit .2m height and default 1000-step evidence still requires JOIN. 검토한 기존 테스트 test_locomotion_env.py (4개 함수); actual NOT_RUN.
- 12.4: Historical 64 goal transitions and 2048 locomotion transitions separately; exact default guide settings differ; original trusted bundle/evaluation/actual replay pending, no new training. 기존 학습 결과 우선; actual NOT_RUN.
- 12.5: 48 observation, sin/cos continuity, evaluated_target vs target and success semantics; explicit heading sign and actual Viewer evidence JOIN. 검토한 기존 테스트 test_goal_env.py (3개 함수); actual NOT_RUN.
- 12.6: 64/80 obs, rays/noise/collision; actual Viewer/required reader evidence pending. 검토한 기존 테스트 test_avoidance_env.py (5개 함수); actual NOT_RUN.
- 12.7: seed, baseline, delay, cleared force; old actual impulse trace retained; no real_ppo_update. 검토한 기존 테스트 test_robust_env.py (4개 함수); actual NOT_RUN.
- 12.8: historical real transport/active401/334 and 12 policy target values; current dry_run/published0, model trust, actual physical/GUI gap, real mapping/pause, recovery pending. 검토한 기존 테스트 test_ros_core.py (4개 함수); actual NOT_RUN.

기존 테스트의 실제 assert를 검토했다. 함수 이름 기준 후보이며 실제 수집·실행 결과가 아니다. 12.3의 .2m/1000-step 기본 계약은 축약 테스트만으로 모두 검증되었다고 주장하지 않는다. 12.5 heading sign 등 추가 요구는 보존. 전수 pytest, PPO 학습/real_ppo_update 불필요. 정확한 최소 실제 실행 범위는 host release 및 안전한 정상 독자 실행 승인 이후에만 확정한다. 신규 원격 실행/업로드 없음. 이번에 새로운 사용자 실행 블록을 배포하지 않는다.

## 3. config / wheel / 모델
4개 Ch12/config blob 실재 확인. 이전 sparse checkout에 config 경로가 없으므로 설치된 경로는 미확인/누락 예정; 전체 guide path PASS 아님. Wheel 전용 패키지 데이터는 H03 editable import와 구분. 기존 goal manifest NumPy 미기록 및 chapter-level NumPy2.5.4. Locomotion manifest와 실제 설치 버전 일치 후보이지만 original ZIP trust/CRC/재생/배포권 검수 미완료. 어떤 모델도 로드하지 않았다.

## 4. ROS2 계약 감사
기존 controller enabled=false dry_run에서 policy 발행 전 return. status의 target 배열은 실제 발행 증거가 아니다; published count 및 실제 topic 관측 필요. sensor .25/skew .1/command .5/inference .02 계약 유지. 역사적 active401/334, target12, Gazebo raw count13/pause false 유지. 현재 실제 명령·보호·종료 복구 미검수.

## 5. Host 직렬 실행 및 Ch10 독립 연계
job_9f2203c1f1c4 시작 시 진행 중, 이후 succeeded rc0 92.55s 확인. Ch10 독립 원장 71517a5c137383bb5785f021fa953615fee73eca G08_REPAIR_DYNAMIC_SCOPED_PASS_FORCE_READY. repair dynamic preview diagonal4, drift .038444m, mission forward .177953m, yaw .454618rad, command expiry true, final STAND, no residual. 후속 job_f790e9a15870 실행 관찰; 해당 job 목적은 별도 원장에서 독립 확인 필요. 동시 W07 실행 금지. Ch10 8개 HOLD 유지. 기존 Ch10 실패와 shutdown RED 보존. 

## 6. H05 독립 준비 판정
H03 설치 R1 8개 범위 한정 PASS 보존. R0 full join, R2/R3 actual/eligible reuse, wheel, trust, actual GUI/teardown/ROS gap 미충족. H05 preliminary HOLD; W07 최종 완료 아님. W08 전이 금지. 110행 기준/판정 그대로, A01~A08, FRESH_OS_NOT_RUN 유지. 신규 CI, 학습, paid, 원격 실행 0. 지원 문제 미해결; 다른 경로 우회 금지. 현재 별도 사용자 개입 요청 없음.
