# R28-R05 — Ch13 원본 입력 시간축 인과 종결 및 필수 독자 경로 Delta 검수

## 목표 및 권위 기준

《ROS 2로 구현하는 피지컬 AI》 Ch01~Ch14 일반 독자가 개발 저장소 접근 없이 독자용 main 및 승인 공개 자산으로 필수 실습을 수행할 수 있도록 한다. R28-R04에서 해결하지 못한 실제 필수 실행만 종결한다. 검수 인프라 확장 및 전체 재실행은 금지한다.

- 개발 저장소: silverbjin/Pysical_AI_ROS2
- 독자용 저장소: silverbjin/physical_ai_ros2
- 브랜치: feat/book-ch01-ch14-wsl2-reproducibility
- 이 지시문 게시 직전 최신 권위 HEAD: 682ec47e279ca9e3fcd707acca865587bd791f90
- R04 Receipt 게시 commit: dd513d7038cd92bad390cf880e57ded5f0384d64
- 실제 재개 시 브랜치 HEAD를 읽고 위 원장·이 지시문 게시 commit을 포함하는지 확인한다. 지시문 자체의 게시 commit은 내용에 자기 참조하지 않는다.
- 기존 A08: 03e0aa8884cb6b9e0f0b58780895891c27f5b28b (범위 한정 기술 인수 유지; 공개 승인 아님)
- R03 후보: 999641f3c3cd68812f925df4ff71269762b34788
- R04 중간 후보: b16f3d32c9ec7364a79906f62989d2a1894d7c37
- R04B 최신 **작업** 후보: 84d4bb65be800f3df31205914d0c9a9630211ad8
- Tree: 665231c5924bdef342b08e86ac0ed402ad5954de
- 2,101 files; canonical rows SHA256: d45b6011eea984bc5bd1ba577eb10e8618c0d4f370ba17d82d38be0f25e2d5a0
- local: /home/bookqa/bookqa-r28-7e94s1d6/r04b-repo
- verified bundle: /home/bookqa/bookqa-r28-7e94s1d6/R28_R04B_final_working.bundle; SHA256 d5382da92449b6a60212ff834c783ad68bfb1a1f04857cd3591b647a9199655b
- 재개 지점: R28_R05_CH13_NATIVE_INPUT_CAUSAL_CLOSURE_AND_REQUIRED_READER_DELTA_RUNTIME_THEN_ALLOWLIST

docs/reports/book_wsl2_reproducibility/의 BOOK_WSL2_STAGE_STATE.json, W10_A08_SCOPED_OWNER_ACCEPTANCE_RECEIPT.json, R28_R03_CONTINUATION_RECEIPT.json, R28_R04_CONTINUATION_RECEIPT.json, BOOK_READER_R28_R04B_WORKING_CANDIDATE_MANIFEST.json, R28_R04B_READER_GUIDE_DELTA.patch를 읽는다. 모든 이전 후보 보존. patch SHA256 064ea6d94f24d0c5ecb67b23a5374cc95b3ef2ed2ddb34c2d735deb1e7f7a648, R03에 git apply --check PASS, GitHub exact readback PASS. 후보 자체는 독자 main에 게시하지 않았다.

## R05-01 — 실제 Ch13 입력 보호 실패 인과 종결 (최우선)

기존 W08 성공 c2162feb-034a-4ada-95b2-1ac2d1b4c0a4 10/10 체크, 59.836sim/163.836wall초를 유지한다. 실행 소스 a66d40afb200acd47544880bd48c7f4781949b27, 기존 staged manifest f2ec7e91ec1af3f79e4556410b5dca64f33aeaa176231c8b5e8901b55e2b80fd, 386 source/94 official asset exact, 기존 9 package build/install audit 및 적격 venv를 재사용한다. runtime source와 R04B의 차이는 문서뿐이며 새 source 변경이 없다.

다음 세 실제 R04 결과를 모두 보존한다.
1. job_65540f122f70 RC1, startup-only 잘못된 fixture/launch profile: pick_scene=false, gateway fault 없음, 0.498sim초 startup deadline. 정확한 Basic profile과 동등하지 않다.
2. job_d71f6d0d031c RC0, 정확한 Basic launch profile의 startup-only (no BT/bag/motion). Gateway ready, pending0, platform DISARMED/stationary ready, clock2.062s, clean11/11, residual0/lock free. 전체 Basic PASS 아님.
3. job_5a9504ae9cdd RC1, 정확한 Basic runner + BT + bag + opt-in startup trace, /home/jinho/book-r28-r03-reader-delta-a66d40a/r04-exact-basic-traced.C7CegQ. Gateway FUTURE_SOURCE는 재현 안 됐고 새 NAV_INPUT_TIMEOUT. BT navigate 요청1, terminal FAILURE, displacement 0.229859m, goal terminal5/cancel ACK/pending0, bag closed. Engine ERROR(종료 중 KeyboardInterrupt), clean10/11, platform 마지막 ARMED, nav generated zero, residual0/lock free. 3/10 체크만 참; 안전 정착 성공 아님. evidence basename case 및 별도 wrapper UUID는 구분한다.

원래 R03 job_f5592707850e, case bbef178c-3431-4bf2-baf8-6eae4fc41e95: FUTURE_SOURCE:joints, no BT goal, DISARMED, launch11/11/잔류0. MCAP 191 clock/192 joints, recorder-relative future>25ms=0, 첫 clock 이전 joints2. sim-time bag 기록 순서로 Gateway native DDS 순서를 단정 금지. 최초 offending packet 없음. >100ms direct / 50ms catchup / 300ms lifetime 분기 중 어느 것인지 확인 불가. 원래 실패와 신규 실패를 합치지 않는다.

신규 trace first fault: monotonic decision 2259.993294344, last scan native receipt 2259.686674348, age306.619996ms > unchanged300ms. source stamp3.502s, clock3.508s, sim age6ms. clock236.359ms, nav68.558ms, smooth75.724ms, tf100.739ms, frames ready. 원본 source freshness 계약에 따른 보호 발동 직접 조건 확인. 다음 scan 이전 state_publish 150.385ms, 다음 scan 작업56.343ms. W08 tail state_publish median/max9.661/29.324ms, scan1.971/4.839ms; R04 traced tail30.032/155.95ms, scan6.892/56.343ms. 호스트 스케줄링·source 계산·DDS 송수신·trace 자체의 영향은 분리되지 않았다. 원인 확인 없이 임계치나 Gait clock, QoS, 정책 및 물리 계약을 바꾸지 않는다.

작업:
- 동일 source/fixture/boot별 read-only 로그를 비교하고, engine scan 생성/완료, DDS native receipt, 처리 시각과 실제 Guard freshness_details를 분리한다. W08 success와 R03 및 R04 원시 증거의 정확한 해시/파일은 Receipt를 따름. trace bounded ring의 discard 수 및 first fault 보존을 고려한다.
- 기존 코드의 진단 경로를 우선 활용한다. 필요한 경우 입력 stamp/receipt를 바꾸지 않는 최소 진단만 추가한다. 엔진 source 시간과 native receipt monotonic 및 wall callback 처리 시간을 혼동하지 않는다. 실행 호스트에 다른 소유 작업이 있다면 관측만 하고 무단 종료하지 않는다. trace가 성능에 미치는 영향도 기록한다.
- 실제 원인이 source publication 병목인지 DDS/스케줄링인지 확인될 때만 기존 기능을 활용해 최소 수정. 안전 threshold 25/50/100/300ms와 원본 수명 및 source GID 계약 그대로. 새 WBC, 정책 학습, Full Mission 금지. 강제 arm/fault 무시/가짜 새 timestamp 금지.
- 확인된 수정 경로 단위검증 및 영향 패키지만 rebuild; 필요한 경우 exact Basic 1회 actual. 안전한 시작, 이동·관측, BT terminal, goal 취소/완료, 실제 정착, engine/owned children 종료, 잔류0 및 lock free를 독립 확인. 실패이면 결과 보존하고 원인분석 없이 반복 금지. 충분한 원인 증거 없으면 HOLD로 정직하게 유지.

## R05-02 — Ch14 필수 가이드 Delta 실제 검수와 독립 실행 닫기

R04B는 R03 대비 Ch14 LAB 14.1~14.6 가이드와 READER_ASSET_ACQUISITION_KO.md 총7개 문서만 변경했다. Bash 21 블록 RC0, 상대 링크31개 오류0, placeholder 제거, 고정 cache 통일($HOME/ch14-assets/cache), manifest/receipt 실제 SHA 대조, 고정 fixture 및 scene, G04 registry model ID와 shutdown 경로 연결. 8개 승인 자산/NOTICE/LICENSE_POLICY 및 source/binary 변경0. 기존 전체 CPU 45 wheel, RL 14 wheel, G00 ABI, YOLO CPU100x2, 미학습 ONNX 100, G07 payload11, 실제 Shadow336/195/command0/RC0 재사용. 전체 pip check RC1 및 상속 PyNaCl cffi warning 보존.

- 실제 변경된 필수 실행 명령 경로의 의미·변수·실행 전제 검토와 필요한 Delta 실행만 진행. 이미 검수한 CPU/PT/ONNX 동일 artifact는 재사용하고 중복 fetch/export/전체 벤치마크를 피한다. OpenVINO exact 두 wheel의 lock 및 실제 CPU 추론/고정 fixture 비교, 14.4~14.6 required DDS/Gazebo/registry/benchmark 진입점의 실제 적격성과 실행 증거를 검토한다. 이전 G03 phase all 일부 FAIL, T04 의미 FAIL 등은 보존한다.
- 14.3~14.6 변경 명령은 아직 신규 종단 검수하지 않았으므로 PASS로 확대 금지. 실제 필요한 경로의 신규 미검수만 대상으로 한다.
- Docker G06 historical 9e1e867bd8ecd23a935af0fd291e0f7829a58119 대비 8개 Docker/CI blob 동일 확인. 이는 전체 COPY dependency closure가 아님. verify_ch14.sh는 해당 historical G06 ref 404, G09 82/82 및4/4 기존 범위의 별도 proof. 새 독자 main HEAD 기반 wrapper의 실제 변경 경로를 audit하고 필요 범위만 실제 Docker 검수. GHCR digest sha256:8288028a25df2dee0f8a4980231b0b9594bfd1048cdab9fc8ac49298e079e82f, 과거 익명 manifest200; 현재 package settings 미확인. 접근과 package visibility 별도. G07 exact ZIP 및 11 payload 유지; tag book-ch01-ch14-v1.0.0 아직 게시 금지.

## R05-03 — 최종 필수 Allowlist 및 배포 적격성

기존 125 문서(15 README/110 가이드), 351 literal target, 1040 links/7 aliases, 43 packages, 1,522 static source checks 0 errors을 재사용한다. 7 변경 문서의 실제 의미 및 동적 호출 closure를 완료한다. 남은 필수 명령·외부 취득·dynamic paths만 검수; Ch13 13.1 선택 PPO 및 13.8 역사 지원 replay placeholder는 기본 실습과 구분한다. 일반 독자 기본 경로에 개발 저장소/private asset 의존이 없는지 확인한다. 2,101 working membership은 동결했으나 최종 공개 Allowlist 미확정이다. 기존 main의 R01 대비 27,454 extra paths 및 26,599 historical evidence paths 감사 재사용; 공개 history 무단 rewrite 금지. 권리 승인 8개 및 파일별 external terms 유지. NOTICE BSD/AGPL/Apache 조건 보존, 외부 모델/scene/fixture 재배포 금지.

P01 작업 후보 exact PASS, P02/P03/P05 semantic/dynamic open, P04 scoped static, P06 scoped local asset/lock PASS public Release pending, P07 HOLD original FUTURE_SOURCE root unknown/new NAV_INPUT_TIMEOUT FAIL, P08 HOLD final allowlist/GHCR settings open, P09/10 NOT_RUN. 각 gate 독립 판정. 모든 필수 gate 충족할 때만 최종 후보 Git commit/tree/file manifest SHA 및 R28-07 별도 공개 승인 요청. 그렇지 않으면 실제 blocker와 다음 재개 지점을 명시하고 Receipt를 남긴다.

## 금지 및 인계

기존 A08 반복, FAIL/HOLD/RED/NOT_RUN 삭제·소급 PASS, 무근거 재실행·임계치 완화, 신규 모델 학습·유료 자원·환경 삭제·무단 재시작 금지. 별도 명시 공개 승인 이전 양쪽 main 변경, G07 Release 발행, Private 전환 금지. 일반적인 사용자 개입을 반복 요청하지 않는다. 실제 종료 증거를 원장에 게시하고 GitHub Readback. 다음 회차 프롬프트에 최신 authority HEAD, 후보 commit/tree/manifest, 실제 증거·잔여 Gate·정확한 재개 지점 및 실행 우선순위를 기록한다.
