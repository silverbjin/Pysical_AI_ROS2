# R28 CLOSE03 — 최종 교육 범위 조정·공개 후보 동결·인수 준비 (2026-12-23 KST)

## 1. 결론 및 저자 결정
**CLOSE03_SCOPED_CANDIDATE_FROZEN / READY_FOR_FINAL_ACCEPTANCE_WITH_DISCLOSED_LIMITATIONS (범위 한정 인수 준비, 공개 배포 미완료).**
직전 [기존 성공 프로파일 검토](R28_CLOSE02_EXISTING_PROFILE_REUSE_20261223_KO.md)에서 저자에게 제안한 Q1을 저자가 선택했다. Ch13·Ch14의 기존 확인 기능 중심 교육 범위 조정과 원고·가이드 정합성 확인, 종료 절차 전환을 승인한 것으로 기록한다. 기존 R27 A08 범위 한정 인수의 기술·권리·기록은 보존한다. 이는 새로운 정확 후보의 공개 게시, G07 Release 생성, 개발 main 병합, Private 전환까지 이미 승인했다는 뜻이 아니다. CLOSE04에서 정확한 후보와 공개 경로의 별도 최종 승인 필요.

## 2. 조정된 교육 범위 및 근거
|절|기본 필수 경로|선택 심화 및 기존 결과|이번 상태|
|---|---|---|---|
|13.5~13.7|기존 구성 요소 해설, 13.7 기존 BT 모의 사례; 실제 13.2~13.4 구성 요소 결과와 연결|이동 접근·실제 파지 계획/실행·안전/취소·통합 BT 기존 검사 범위 유지|GUIDE_SCOPE_AUTHORIZED/STATIC_PASS; 새로운 BT 또는 전체 임무 실행 NOT_RUN|
|13.8|13.2 Gazebo 관절/컨트롤러 및 종료, 13.3 Gazebo 실제 ROS 통신·서비스·액션·취소·Inactive, 13.4 고정 영상 검출. 앞서 실행한 결과 재사용 가능|기존 Level2 Basic 통합 이동·관측·정착·안전 종료: 과거 10/10, 최신 R08 5/10 FAIL 및 정상 안전 종료 증거 미충족. 전체 파지·운반·배치는 별도 선택 심화|기존 실제 기능의 범위 한정 evidence reuse; 새 종단 실행 NOT_RUN; 과거 FAIL 보존|
|14.5|14.4 실제 n 검출 및 별도 replay 단독 노드 파라미터 변경, 승인 registry 모델 교체 terminal·상태 확인|실제 영상 입력에서 교체 후 s generation1 fresh DDS 검출(300ms)은 선택 심화. 과거 CI PASS, R08 0/6, R09 0/12 forward <=300ms, 2026-12-23 G04 DDS post-swap timeout FAIL 유지|새 단독 manual CLI 실제 기능 PASS(scope below); 14.4 기존 n 검출 재사용; 새로운 전체 G04/Gazebo NOT_RUN|

- 13.2 R25 실제 두 엔진 20 joints·4 active controllers, arm_joint_2 Gazebo 0.07682458514603266rad / MuJoCo 0.08487906373772516rad, 해당 실제 결과·정상 종료 근거 기존 원장; R25 exact profile Gazebo 0.07639948240421841rad, 4 active.
- 13.3 R25 exact-profile R02 actual Gazebo retry PASS: 447 command samples, 52 synced samples, cancel/overlap/stale/inactive/mission-failure checks, runtime/engine shutdown PASS; initial DDS timeout FAIL retained.
- 13.4 R26 isolated saved-image actual PASS 5/5, 4 detections (run f93cfc1c-c39d-4a52-83c3-f712c9db74c7; result SHA256 `2cea953c72bd65077e6d2fa641fefb153f85f9f7414b3153a23ffc38ee3eea4d`). 13.4 actual engine geometry and end-to-end perception are separate; not represented as whole success. R28 CLOSE01 audited 123 delta path rows contained no functional edits to integrated_robot* package sources, run_architecture_13_3.py, verify_yolo_13_4.py; verify_all_13_4.py portability changed, not used as new mandatory verifier. R27 accepted bounded prior evidence is reused, not re-run. New 13.8 basic section links to already existing guides/commands, not new runtime path or full-mission assertion.

## 3. Ch14 new manual basic execution
SentinelX job `job_fec994f023af`, WSL2 owner disposable offline cached Docker exact image digest `sha256:8288028a25df2dee0f8a4980231b0b9594bfd1048cdab9fc8ac49298e079e82f`, exact R08 source archive, unchanged CPU lock 45 wheels; exact original n/s registry hashes copied to separate scratch. No sensor publisher; no simulated detection claimed. Image unchanged, source/wheels read-only, isolated ROS_DOMAIN_ID=73.
- pip check PASS; 4 ROS packages built. Actual CLI get/set/get 0.5→0.8→0.5 confirmed; two Set parameter successful.
- actual swap accepted request_id `ca9d469172484999bb46e7df8cba8d36`; actual CH14_SWAP SUCCEEDED matches request ID, s SHA256 `6b213b04c58fc0df0039d59f00b665b727943ebed2a6a393727a2423a95e50e9`, generation 1, swap 752.065292 ms; heartbeat MODEL_SWAPPED(epoch 1) received. CLI default echo truncates JSON; candidate adds --full-length, its availability verified from installed Jazzy help. Full heartbeat body itself not captured in this attempt; exact request/generation/SHA read from launch log.
- Automated shell launched ros2 in background; inherited SIGINT ignore blocked parent launch cleanup on initial shell kill -INT. Scoped recovery: verified detector PID parent/comm within owned disposable container, sent SIGINT to owned detector only; worker_joined=true, pending=0, result_pending=0, worker_alive=false, container RC0 and removed. No global process kill or force kill; manual foreground Ctrl+C in the newly written guide not directly repeated, existing full replay normal shutdown evidence retained. Do not label initial shell cleanup as unqualified normal foreground shutdown PASS.
- Raw evidence SHA256: call.log `616ed092511b1ff6f0f51ac77d0e3468e0992c3cc4f7614117779b0ee4389da9`; run.log `22c5e82dd02b2950a5de706991757e815a261e4115e9bc291bd87a50cc25c359`; launch.log `bfe7f493077ee7f9e46c12c9ea74051a2e979a07fb0ccc0bead6d4d7276aacc7`; heartbeat.log `a3cac0e281e3b17a857b38c8dd07a20ee2f6f8b3316bf7a4a52ecd2bc87f2553`; run.sh `76edb0412f08508fa22d0cfd15dd0151088747764ac3b995fc8522622a7e8425`. Existing G04 total replay remains FAIL; no fresh s detection was attempted in this new basic route.

## 4. Exact candidate / allowlist freeze
- Dev main `34df56bfec11897bdf667d519347f88450c2994b`, reader main `084c967bffa01f4690fc0c78b39ff39f116a0441`, start branch `d858283bf50fe132cf1a36b5eaad66d074d3ec91` verified.
- R08 exact working checkpoint `39c627ae7e49dde3f90d88f14b73e83eaff3f676`, 2105 paths; prior allowlist `BOOK_READER_R28_R08_WORKING_CANDIDATE_MANIFEST.json` canonical rows SHA256 `92980ab8443ca8f3a5d3cdaaf4579f50e56ea5469386cb9a677dd7490ea0d67b` retained path set, mode/type unchanged.
- Editorial base `0e1cacdf361a1b79dc6a0264bb77fa357bec645a`; new immutable local candidate `742c8e870f1179d3d23940d8a24efe6ed557dc2c`; tree `2d265ff2c6eaafb9e8d0a7250b02a2bab79ddfe3`; clean; path set 2105/2105 exact to R08. Full raw git ls-tree -r -z HEAD SHA256 `7917fb1c41e89a2617a5c2dd827f0cab2a05f81d3f6713776f6c8c52ba3946db`.
- R08→final 21 changed Markdown blobs, 0 path added/removed, 0 non-doc changes; this round editorial base→final 19 changed Markdown blobs. Existing source, model, configuration, safe-stop/freshness contracts unchanged; no code optimization, no training, no full book runtime rerun. Existing R08 waveform and previously accepted assets retained.
- Exact local recovery bundle SHA256 `95c556d850610a8d178d991e6a7bb41d955c503a4e9aec1c26d2f5346ca995be`, git bundle verify PASS, original editorial worktree clean, original R08 preserved.
- [Editorial delta from prior checkpoint](R28_CLOSE02_EDITORIAL_GUIDE_DELTA_20261223.patch) exact prior readback; [new scope patch](R28_CLOSE03_SCOPE_FINALIZATION_20261223.patch) SHA256 `6d53b59beaebd55483cbeabc59116fd646b650eb6c5a64b135d583722f2963e5`, 77990 bytes, git apply --check on base PASS. GitHub exact readback confirmed at `5b63794a60636f07c018af0503bb5b48efe95dd3`, blob `381a1e16aea811ddf11edc8219b7029f1c3a8b5b`. Initial transport stdout was truncated and the first stored patch was incomplete; chunks recovered, SHA256 verified against owner original, existing patch overwritten with exact full byte content and readback equality confirmed. Only final blob is authoritative.
- 110/110 authority guides, 7/7 aliases byte equal, 14/14 chapter README path existence. 9/9 newly added relative links (including anchors, aliases counted separately) correct; original 13.8 7/7 Bash fences unchanged; new 14.5 5/5 Bash syntax checks; git diff --check PASS. Not a repeat of entire 1040-link/command semantic audit; prior scope retained.

### R08 manifest blob replacement rows (all 100644 Markdown; exact allowlist remains 2105)
|Path|R08 blob|Final blob|
|---|---|---|
|BOOK_ERRATA_KO.md|b996d9d4e6430f2678da33dc583ac659bf461e3a|22d19c3423f6f6dd02485691c63316b16e34c3ea|
|BOOK_READER_TECHNICAL_NOTES_KO.md|6849197521ab4c61782ec811756ba656c28afbb5|c8b4879aa5bed6e2f4fcfa6b0a02a17addb86237|
|BOOK_READER_VALIDATION_SCOPE_KO.md|724dd6bac8fc4576a065fd5cbf6d56b3688481a1|90d5c4bdd0d8ac7225f3e582befbc05bd63095f9|
|Ch07/docs/LAB_7_7_GUIDE_KO.md|6fa1f501c950d97e20d61aa9e54fe9eaa31653a9|f33b1653ecacd208626bfe11b8ba9913d564f2ed|
|Ch13/README.md|a02191df6f083e7d361934ae58461a22d34af474|187d99596dc0d7820b067aaa0053bd16ddc8352d|
|Ch13/docs/LAB_13_1_GUIDE_KO.md|f4e69cc5a80b5496fa513a487e75f99c35c16d6a|5a916d7d960dda11d8683c2fd5a44aa348e863bd|
|Ch13/docs/LAB_13_5_GUIDE_KO.md|abc02f0d9444f90776e14357299e49338ce3c743|602352fcd0ea1eee9844305e26002abd94feb3f3|
|Ch13/docs/LAB_13_5_REUSE_GUIDE_KO.md|38e9d4e7cb7d22738c563ad34324a709dc9814f3|a00e57250894636e2cc0a6a217381efb3c6bdefc|
|Ch13/docs/LAB_13_6_GUIDE_KO.md|0af460a5be0a3dbe6060cb7cc34959d415dc5702|f6a4cfb161f983a329de7d482b3ed6ff2290d849|
|Ch13/docs/LAB_13_6_REUSE_GUIDE_KO.md|0af460a5be0a3dbe6060cb7cc34959d415dc5702|f6a4cfb161f983a329de7d482b3ed6ff2290d849|
|Ch13/docs/LAB_13_7_BT_GUIDE_KO.md|b972b17e43f1bc20e2fe19f11b23dd48110d0575|3cb7c10e13c931320085f7b2328ddaab6f4c8334|
|Ch13/docs/LAB_13_7_GUIDE_KO.md|b972b17e43f1bc20e2fe19f11b23dd48110d0575|3cb7c10e13c931320085f7b2328ddaab6f4c8334|
|Ch13/docs/LAB_13_8_GUIDE_KO.md|0ac5f4825cd91c3037863d2a624b681aaece6dd1|390756a7a70a5a9f7781951dbb66342f8935cf5e|
|Ch13/docs/LAB_13_8_SYSTEM_VALIDATION_GUIDE_KO.md|08b40befddf660f3e0318be0073552261f6d96a3|2de5b4eaebfcb42e8d3a40ddebbb71201a77e05f|
|Ch13/docs/START_HERE_13_8_KO.md|0ac5f4825cd91c3037863d2a624b681aaece6dd1|390756a7a70a5a9f7781951dbb66342f8935cf5e|
|Ch13/docs/SUPPORT_13_5_REUSE_KO.md|38e9d4e7cb7d22738c563ad34324a709dc9814f3|a00e57250894636e2cc0a6a217381efb3c6bdefc|
|Ch13/docs/SUPPORT_13_8_SYSTEM_VALIDATION_KO.md|08b40befddf660f3e0318be0073552261f6d96a3|2de5b4eaebfcb42e8d3a40ddebbb71201a77e05f|
|Ch14/README.md|cf99f99706b30103c0d1cbcdb7a825be03f6dd1d|059016712a30cdb959087b973beb8d67936de49c|
|Ch14/docs/LAB_14_5_GUIDE_KO.md|a7aaa9b6072255fc6b77e8a1c10f457919988633|4f37ca94c472f0516d165bd1668da0a7ae6ae1ba|
|Ch14/docs/LAB_14_9_GUIDE_KO.md|332ace7dca047e2c0d7500ee16cdc9f73b597a78|9543471ae989f2e6e07531393dc69afac5bc7126|
|README.md|37fff57c840fbc8e6be8b00002eb0ee7cf37abc7|a7733d3edd28b91971b2f9bd2ef5cf511fc126d5|

## 5. 출판사 추가 교정 및 실제 자산
- [추가 교정 지시](R28_CLOSE03_PUBLISHER_SCOPE_DELTA_20261223_KO.md): 기존 교정 295, 297, 301, 302, 303, 325 (6개 문안 최종 대체), CLOSE03-ADD01~04 (4개 신규 위치). 3교 PDF 및 최신 전체 TXT SHA256 재확인; 이전 54/62건 교정 DOCX SHA256 일치, 중복 적용 없음. 실제 출판사 수정 조판 및 발송 NOT_RUN; 이전 저자 결정에 따라 실제 조판 반영은 별도 과제이며 출판 완료로 선언하지 않는다. 변경한 필수 가이드 경로/신규 anchor 정적 확인. 원고 전체 필수 참조 오류 0이라는 신규 전수 판정은 확인 불가.
- G07 원본은 기존 Rights/A08 결정을 유지. 새 Windows read-only actual SHA256: `ch14-g07-evidence.zip`와 `CH14_G07_ORIGINAL_SMOKE_EVIDENCE.zip` 두 파일 모두 2,272,024 bytes, `c8defc1a154c3d0ec92ddd3a7fbd70f8d3b012dc21d375acde9f5c5f9be9641d`. 두 파일이 같은 디렉터리에 있으므로 독립 보관장치 증명으로 확대하지 않는다. 원래 검증 23/23 member hashes+CRC 유지. 공개 후보의 지정 URL: https://github.com/silverbjin/physical_ai_ros2/releases/download/book-ch01-ch14-v1.0.0/ch14-g07-original.zip . 아직 업로드 및 익명 실제 다운로드 NOT_RUN. 권리 재심의/학습/대체 모델 없음.

## 6. CLOSE03 P01~P08 / A01~A08 상태
|Gate|판정|근거/제한|
|---|---|---|
|P01 / A01|SCOPED_PASS_FINAL_TREE_FROZEN|R08 비문서 변경 0, 2105 path exact set, 21 Markdown blob delta, recovery bundle verified|
|P02 / A03|SCOPED_STATIC_PASS_CHANGED_REFERENCES|새 링크 9/9, 기존 경로/별칭 유지, 10개 추가 교정 위치 정리; 전체 원고 전수 신규 매칭 또는 수정 조판 미확인|
|P03 / A02|SCOPED_PASS_GUIDE_INVENTORY_AND_SCOPE|110/110 가이드, 7/7 별칭, 14/14 README, 조정한 교육 범위 사용자 승인|
|P04|SCOPED_PRIOR_LINK_AUDIT_REUSED_DELTA_PASS|기존 1040 링크 감사 및 이번 9개 신설 링크만 확인|
|P05|SCOPED_PRIOR_BUILD_DISCOVERY_REUSED|기존 43 패키지 발견/빌드 근거 및 이번 Ch14 4 packages; 신규 전체 빌드 NOT_RUN|
|P06 / A05|APPROVED_ASSET_IDENTITY_READY_PUBLIC_FETCH_PENDING|G07 owner 2/2 exact rehash, 기존 권리 결정 재사용. Public actual access pending CLOSE05|
|P07 / A04,A06|SCOPED_REQUIRED_EDUCATIONAL_DISPOSITION|Ch13 구성 요소 기존 증거 재사용, Ch14 신규 상태 확인 기능 실제 검수; 이전 통합 FAIL 및 안전 기준 보존, 전체 fresh OS/GUI/실기 NOT_RUN|
|P08 / A07,A08|CANDIDATE_FROZEN_READY_FOR_EXPLICIT_ACCEPTANCE|원고 추가 교정 지시 및 최종 후보 동결. 신규 전체 원고 참조/실제 조판 완료 또는 공개 배포 완료로 선언 금지|

Ch01~Ch12는 R27 범위 한정 인수 및 R28 기존 원장 계승(새 실행 0). Ch07 문서 교정 1개 반영; 기존 계획 3개·그리퍼 기본 및 전체 파지 심화 유지. Ch13/14는 위 범위 결정 적용. 110은 guide inventory count이며 필수 actual PASS 수가 아님. 전체 필수 신규 실행 분모 및 절별 총 PASS 수는 이번 변경 범위에서 재집계하지 않았으며 확인 불가. 이번 신규 실제 실행 경로 1 (Ch14 단독 상태 확인, scoped functional PASS with cleanup caveat), 신규 CI 0, 신규 전체 통합 0, 성능개선 0. 과거 FAIL/HOLD/RED/NOT_RUN은 삭제 또는 재분류하지 않음.

## 7. 정확 후보 공개 시 필요한 최종 의사결정
CLOSE04에서 이 후보 `742c8e870f1179d3d23940d8a24efe6ed557dc2c`의 2105-file allowlist 공개, 기존 검증 원본의 G07 정확 Release asset 및 익명 다운로드 확인을 별도 승인 받는다. CLOSE05에서 승인 범위에 따라 reader main 반영, public SHA/tree/link 확인, tag/release asset exact hash/anonymous access readback을 수행한다. 개발 main 병합과 private 전환은 승인 범위에 명시된 경우만 수행한다. 이번 차수에 개발 main, reader main, Release, repo visibility, 출판사 발송을 변경하지 않았다. 최종 공개 성공 이후에는 추가 반복 검수 없이 종료한다.
