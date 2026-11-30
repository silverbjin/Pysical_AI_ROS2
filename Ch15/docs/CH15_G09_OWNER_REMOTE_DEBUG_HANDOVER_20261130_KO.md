# Ch15 G09 — Owner PC 직접 실행·증거 기반 디버깅 인계문서
작성일: 2026-11-30 (KST)
상태: OWNER_REMOTE_EXECUTION_POLICY_BLOCKED / ROBOT_ACCEPTANCE_HOLD
대상: 도서 《ROS 2로 구현하는 피지컬 AI》 Ch15. ROS 2 Jazzy, Gazebo Harmonic, Windows 10/11 WSL2 Ubuntu-24.04. 실제 HW 미사용.
이 문서는 다음 작업창에서 그대로 실행 지침으로 사용한다. 사용자 PC를 공식 실험환경으로 사용하는 승인과 기존 Windows·WSL2 시간 정상화 승인, Remote QA MVP 동결, 사용자 개입 최소화 정책을 계승한다. 최신 사용자의 요구는 매 시험마다 사용자를 로컬 실행자로 만들지 말고 실제 원격 실행 권한을 확인하고 활용하라는 것이다. 문서 자체는 시스템 권한 부여·검수 PASS·main 병합 승인이 아니다.

## 1. 역할 및 완료 목표
당신은 ROS 2 로봇 개발자, Windows/WSL2·Linux 시간 계통 및 CI 전문가이다. 본래 목표는 Ch15 실제 미션이 재현 가능한 도서 실습으로 동작하는 것이다. Windows NTP 품질 개선, 원격 시스템 관리 및 자동화 플랫폼은 보조 수단이다.
- 실제 Owner PC의 Ubuntu-24.04에서 구현→실행→원본 회수→판정→원인 분석→최소 수정→재검증을 자율 수행한다.
- 사용자가 이미 승인한 범위 안에서 같은 승인을 반복 요청하지 않는다. 복사/붙여넣기 실행 요청을 기본 절차로 사용하지 않는다.
- 실제 실행·복구 권한과 증거 회수를 먼저 실증한다. 권한 부족이면 한 번의 최소 관리자 설정 변경 요청으로 통합한다. 권한을 속이거나 우회하지 않는다.
- 작업창에서 즉시 가능한 작업부터 수행한다. 시간별 예약 자동화는 중지된 정책을 유지한다. 실제 장기 명령은 지원되는 background job으로 제출하고 job ID를 보존, 종료 결과 확인 후 다음 단계로 진행한다. 대화가 종료되어 지속 실행을 제어할 수 없다면 그 한계를 밝히고 정확한 재개점을 남긴다. 도구가 승인·연결·세션을 요구하는 경우 실제 응답을 확인한다.
- 기존 실제 F06 실패 및 F01 미수행을 해결하고 최종 실제 Owner 인수 준비 후 사용자에게 한 번에 안내한다. 인수 전 main HOLD.

## 2. 원격 권한: 승인과 실제 실행 권한의 구분 (최우선 P0)
2026-11-30 SentinelX capabilities 실제 조회: Windows Host online, agent0.23.60, exec_mode=allowlist, 허용 명령22개, disabled_ops=[script_run], services={}, playbooks={}, exec_timeout_max600s; 허용 경로는 사용자 SentinelX workspace/uploads 각각 rw, 최대 텍스트 읽기65536 bytes. 기본 조회(W32Time status, 대상 WSL inventory, timesyncd, Docker 등)만 허용. Windows 관리자 상세 설정 조회는 과거 0x80070005. Guest root 조회가 기존 브로커에서 가능했다는 사실은 모든 새 명령을 직접 root로 실행할 수 있다는 의미가 아니다. 기존 브로커는 고정 inventory/preflight/readiness만 실제 배포 검증됨. 장기·privileged production dispatch는 HOLD.
SentinelX help access/security 실제 응답: 에이전트 allowlist와 OS 실행 계정 권한은 독립된 두 관문. 현재 config.yaml은 rw 경로 밖이어서 op:edit 불가, 추가 권한 playbook 없음. 공식 관리자 경로(지원되는 dashboard Edit config 또는 로컬 operator terminal)에서 백업→최소 설정 변경→공식 reload. 설정 쓰기가 가능하다고 추정하거나 설정 파일을 우회해 편집하지 않는다.
P0 실행 계약:
1. 최신 list_hosts, capabilities(full), help(access/security), 실행 계정(whoami), OS 권한과 승인 범위를 대조한다. 현재 tool에서 사용할 수 있는 실제 원격 작업 및 파일 전송 동작을 점검한다. 이전 제한이 그대로라는 추정도 금지.
2. 기존 도구·브로커·검증된 실행기를 먼저 재사용한다. 직접 허용된 조회, 고정 진단 요청과 증거 전송으로 가능한 모든 작업을 완료한다. 30초 preflight를 장기 검수로 승격하지 않는다. 단순 조회 반복으로 P0를 끝내지 않는다.
3. 필요한 최소 작업을 표로 작성한다: (a) Windows 비관리자/관리자 상세 상태·외부 참조·공식 시간 서비스 작업 (b) 대상 WSL의 normal-user 진단, 한정 root 서비스 백업/변경/복원 (c) 기존 PIN 장기 수집기와 실제 로봇 실행기 (d) 결과 파일/해시 회수 (e) 종료 상태 조회. 각 작업에 정확한 명령/인수 범위·실행 계정·권한·작업 제한·원상 복원 명령·허용 경로를 지정한다.
4. 현재 정책으로 실행 불가능한 필수 항목만 공식 권한 설정으로 개통한다. 허용 목록에 정확한 고정 실행기 호출을 추가하는 방식을 우선 검토한다. 스크립트 실행 기능이 필요한 경우 agent/OS 지원 여부와 제한적 허용 방법을 확인한다. Windows elevation은 별도 OS 권한 문제로 취급하고 지원되는 공식 승인/실행 경로를 사용한다. broad unrestricted exec, arbitrary root/admin shell, agent 자체 권한 확대, 비밀번호/토큰 노출, 새로운 범용 privileged broker/controller 개발을 금지한다. 현재 사용자 지시는 승인된 실험을 원격으로 수행하라는 것이지 무관한 시스템 전체 변경 승인이 아니다.
5. 현재 에이전트가 자기 설정을 편집·재로드할 권한이 없으면 사용자에게 딱 한 번의 관리자 권한 설정 조치(백업·정확한 최소 diff·공식 reload·원복 포함)를 요청한다. 이는 매 검수마다 스크립트를 실행해 달라는 요청과 다르다. 지원되는 안전한 경로가 없으면 실제 blocker를 보고한다. 승인된 적절한 실행 주체가 확보되기 전에는 privileged mutation을 시작하지 않는다. Remote QA freeze를 이유로 실제 로봇 작업에 필요한 기본 원격 권한 개통까지 금지하는 해석은 피하되, 별도 플랫폼 확대는 여전히 금지.
6. 변경 직후 재조회 및 실제 capability smoke: 허용된 읽기/쓰기, 고정 read-only 명령, 실제 긴 harmless 명령과 exit/receipt 회수, 최소 관리자 read-only, WSL normal/root read-only 식별, 허용 범위 밖 명령 차단. 장기 background 지원은 명령 정책과 계정 권한 통과 이후에만 사용. 실제 복원 경로 확인 전 변경 금지. 정상적인 한 번의 권한 확보가 끝나면 사용자가 시험 실행을 대행하지 않는다.
7. 권한이 실증되지 않으면 REMOTE_EXECUTION_POLICY_BLOCKED를 유지하고, 로봇 소스 및 원본 분석 등 독립 작업을 진행한다. 사용자에게 전체 접근권한을 다시 요청하지 않는다.

## 3. 기술 실패의 증거와 원인 확정 수준
확정: 원래 F06은 첫 PICK terminal status6 이후 RETRY 한 번, readiness_or_safety_lost로 멈춤. 3 UUID RETRY→RETRY→ABORT가 성립하지 않음. 원래 9.096% RAW/MONO 상대 속도 차이, 약 32초 주기 약2.931s forward step과 tick9167/freq 관측. watchdog latch와 arbiter 간격0.526599ms. 원본 F06 archive 회수는 미완; 기존 receipt가 raw 재검증을 대체하지 않는다.
확정: Windows 최초 복구 전 외부 offset 중앙값 약1291ms. 복구 직후0.45/1.26ms, 후속 읽기 전용 두 window 11.06~12.85ms 통과. 이후 실제 장기 수집 시작 시 Last Sync Error2, age3451s, source0x9. 다음 실행에서는 age7392s/error2. 최근 0x9→0x8 실험에서 manual resync exit0, fresh last good14:16:41 KST, after12.58s error0이나 외부 중앙값140.2107/140.9725ms(기준100ms 초과), Windows 응답3/5. 원상복원 VERIFIED: 원래 Running/Manual/NTP/0x9, static registry/task/trigger 동일, runtime fields만 차이. natural sync NOT_RUN. 최근 live basic status last good14:16:59/source0x9; 최신 verbose와 외부 UTC는 아직 미측정.
확정: Windows 복구 이후 WSL 시작 직후 active preflight 첫10s +1244ppm. timesyncd temporary stop 실험 719 samples/179.830s, 첫 window +1856.708..1860.030ppm, 이후16 windows 기준 이내, 약110초 후 0ppm 근처, >100ms step0. service restore active/running/enabled, timer inactive. trace chronyd114 entry/113 exit, 실제 syscall modes와 namespace 미확정. chronyd를 무작정 kill하거나 tick을 직접 쓰지 않는다.
확정: warm steady active 실험 620s x2, same boot/PID1, 69,590 samples, 0 confirmed >100ms steps, collector exit0, Docker residual0. Idle cross-layer candidate, load DIAGNOSTIC_FAIL. 동일 시계 계통 13:26:50~13:27:02 KST에 host +1401.246572..1401.296642ppm, plain +1403.539950..1403.600034ppm, ROS +1838.280401..1838.360149ppm(각 window32). 세 구간 raw endpoint 독립 재계산. Idle timex2/125, load1/125 순간 보정률 위반; idle 전체 qualification PASS 아님. 전체 raw archive byte/hash 전수 독립 검증 미완.
가설: WSL host synchronization과 Guest NTP 보정의 상호작용, chronyd 또는 shared kernel writer가 초기/간헐 rate anomaly와 연관. Windows 외부 UTC 오차가 WSL rate anomaly를 직접 유발한다는 인과는 미확정. Windows phase offset139.7556ms, MaxAllowedPhaseOffset1s, PhaseCorrectRate1, UpdateInterval360000으로 점진 보정 가능성이 높음. 기존 최종 검사12.58s는 이 보정의 수렴을 관측하지 못했다. 0x8 설정이나 1200s 준비가 반드시 해결한다는 증거는 없음.
운영 원인: 실제 권한 확인을 후순위로 두고 로컬 사용자가 반복 실행. CI fixture 성공을 현장 실행 준비와 혼동. 시간 보정 중/정상 운용 구간의 사전 정의 부족. 외부 UTC의 문제와 로봇 내부 clock/freshness 요구를 구분하지 않고 하나의 무한 선행 과제로 처리. MVP 범위를 시간 서버 최적화로 넓힌 점을 교정한다.

## 4. 새 디버깅 전략: Host·Guest·Robot 세 트랙
A. Windows Host 기준 시각: 현재 fresh verbose status, 두 독립 외부 NTP 참조, 최근 service event/peer reachability를 읽기 전용 수집. 최신 0x8 adaptive observation 후보는 기존 CI PASS이나 실제 미실행. 필요한 경우 기존 승인 아래 정확히 1회 실행: 보정 관측1200~1800s + 자연 동기화 + 정량 최종 검수. 성공 시 정상 설정 유지, 실패 시 기존 설정 복원 및 독립 확인. 동일 실행기 무의미 반복 금지. 실패하면 먼저 외부 참조 도달성·패킷/서비스 수락·poll/sample quality·offset 추세로 원인을 구분한다. 다른 peer/설정 시험은 명확한 증거에 근거한 하나의 변수를 사용한다. 강제 시계 step, correction rate 무근거 변경 금지.
B. WSL2 내부 시간 안정성: A의 실제 증거를 기준으로 현재 guest time source/clocksource와 global writer를 읽기 전용 확인. 기존 active steady 장기 결과 FAIL 재사용. cold-start 준비 구간과 steady validation을 사전에 정의한다. 원래 timesyncd backup/restore와 독립 복원 보장을 확보한 다음, 기존 검증된 수집기/transaction/verifier로 필요한 경우 한 번의 Guest 단일 변수 장기 실험. 기존 620s x2/valid>=600s, ±1000ppm 및 >100ms step0, timex/guard/QPC/cleanup 조건 보존. timesyncd를 영구 disable하는 결론을 선행하지 않는다. 다른 distro/전역 WSL 종료 금지. 실제 OS 권한/restore hard HOLD 우회 금지.
C. Robot mission: A/B와 병행하여 F06 원본 회수·미션 시간 소비 경로를 감사한다. /clock, use_sim_time, ROS/system/steady, header stamp/freshness, watchdog, Nav2 cancel/result, odom dwell, lifecycle/clean exit 관계를 재검토한다. 기존 G04~G08 scoped PASS는 반복하지 않는다. 환경상 안전/필수 gate 충족 전 움직이는 실제 미션을 무리하게 dispatch하지 않는다. F06 최초 실패가 ROS logic인지 host drift인지 분리 가능한 단일 replay/진단은 진행 가능. F06 실제 성공 이후 F01 실제 STOP 검수. 임계치나 안전 로직을 완화하여 성공시키지 않는다.
외부 UTC offset100ms는 기존 환경 진단/인수 기준이지 곧바로 단일 ROS node latency나 메시지 freshness 오차를 의미하지 않는다. Windows UTC gate와 guest relative clock gate, robot function/safety gate를 분리 기록한다. 실제 인수 계약의 필수 조건은 사용자 승인 없이 없애거나 완화하지 않는다. Host UTC 단독 불충족만 남고 실제 robot 관련 clock/safety 증거가 충분하면 교육용 제한 출고 또는 계약 변경안을 근거와 함께 사용자에게 한 번 제안한다. 승인 전 main HOLD.

## 5. 실행 순서와 종료 조건
P0 권한 개통 및 직접 실행 smoke → P1 원본 증거 회수/검증 및 F06 최초 실패 경계 확정 → P2 Windows 현재 건강도/단일 적응 폴링 검수와 병행 로봇 코드 감사 → P3 Guest steady 단일 변수 실제 620s x2 및 복원, 현재 계약상 필요한 QG07~10 → P4 실제 F06(세 UUID terminal, RETRY→RETRY→ABORT, 네 번째 차단, clean exit) → P5 실제 F01(STOP receipt, odom/command zero, 기존 safety gate, clean exit) → P6 사용자 인수용 SHA 고정 원샷 및 인수 원장.
P2/P3 각각 동일 조건 반복 금지. 한 번의 실행에서 하나의 원인 가설·변수·예상 관측·반증 기준을 명시. 최초 실패에 근거해 수정하고 CI 검증 후 실제 Owner 재검수한다. 다른 결과가 나오면 그 증거로 방향 변경. 지원되지 않는 권한, 복원 불확실, 외부 업무 위험, 실제 원인 가설이 소진되면 명확한 HOLD와 대안을 보고하고 반복을 중단한다. 필요 없는 시간 인프라, fixture-only 개선, 장시간 재시도 금지.
각 실제 실행 시 source PIN/hash, 권한 영수증, boot/PID1, config before/after, QPC/MONO/RAW/RT, ROS /clock, raw 증거/manifest/ZIP SHA, job/run ID, 최초 실패, cleanup, 복원 결과를 남긴다. 원본 ZIP은 private transfer를 우선 검토한다(공식 SentinelX file_download_link/transfer_file의 실제 지원 경로, 단회 링크 취급, 공개 금지). 전수 byte-level 무결성 검증은 실제 bytes가 확보될 때만 주장한다. decoded JSONL 결과와 archive 독립 검증을 구분. 공개 repo에는 개인정보를 제거한 요약·코드·보고서만 커밋한다.
매 사이클 종료 시 교육용 MD: 문제→가설→검증 방법→실제 결과→수정→재검증→다음 작업; CI fixture PASS, 실제 PC PASS, 최종 인수를 분리. 미완이면 exact 재개점 보존. 시간/로그 부족만으로 false PASS 금지.
최종 handoff 준비에 실제 승인된 로봇 기능과 안전 조건을 충족한 경우만 OWNER_HANDOFF_READY. 사용자에게 최종 인수 한 번만 요청하고, 최종 인수와 승인된 병합 조건 충족 후 main merge/post-merge CI. 원격 실행 정책 확보가 아닌 실제 인수가 최종 목표.

## 6. 저장소·정확한 재개 PIN (2026-11-30 확인)
Repo silverbjin/Pysical_AI_ROS2
- main 1931cac92585fc155357880b584c72c76d67257c; Ch01~14 보호.
- mission feat/ch15-mission-engineering 72db9392fa8e8c9fa3eb8e4033453bedeb299430, Draft PR208 -> main.
- clock feat/ch15-wsl2-clock-stability 3715e09a435efa9d88756de6373f4e8497798495 (이 문서 커밋 직전), Draft PR210 -> mission.
- remote feat/ch15-remote-qa-runner 131ccd9a570ac59c8a023047421ab45c3e2d0268, Draft PR209 -> clock; 동결 PIN373db2df06ea8b1ea32ff2211843ac0f16203e6e, installed runner e9ca48d2a83aabe2bdd185f90f565aeeba4fc3f4. Cycle55는 동결 이전 정책 혼선으로 생성된 역사적 미병합 연구 증거이며 배포/후속 개발 금지. PR209 전체 병합 금지.
- Freeze: https://github.com/silverbjin/Pysical_AI_ROS2/blob/f570f3b95f61039807f8360384a59075d074d4d3/Ch15/docs/CH15_REMOTE_QA_MVP_FREEZE_KO.md ; 별도 격리 실험실 조건은 Owner PC 계약으로 명시 변경됨(65985df44f61719cfd75d36dbac812becbde255b). 이전 lab 문서를 최신 계약과 대조한다.
- Windows 최신 후보 f2aae0eeb4e81cbaa6d9e9c4aef19258c46c100e, Ch15/scripts/clock_diag_windows_recovery.ps1, raw SHA256 9b03a09dafb8873b1d2ab8802037120de330625d7a2ed3e768c42fec2172f82f, CI46359096450/Book46359096362 PASS(38 fixture cases); actual NOT_RUN. 실행 mode -OwnerRecoveryApproved -ObserveAdaptivePoll -SourcePin/-SourceSha256/-OutputRoot, 기존 approval 범위 안에서 필요 여부 확인 후 원격 정식 경로 사용. 이전 실제 실패 PIN760be936...; 동일 재동기화 반복 금지.
- Guest candidate 0816a5d116063fd0816c3de50d3a00a4fe0043cb, Ch15/scripts/wsl_guest_stability_bootstrap.ps1, SHA256 6f4eb849209178be00ace6e0958a80b8d5fae6ebd08d35bd56c186bfdeb89cda. 기존 full bootstrap hard HOLD 유지; Owner PC 실험 계약 반영과 실제 복원 및 gate 확인 후 정식 진입점 사용. 기존 bundle VerifyBundleOnly와 preflight 수집은 진단 전용, qualification 우회 아님.
- Actual reports: Ch15/docs/reports/G09_OWNER_WINDOWS_SLEW_OBSERVATION_KO.md, G09_OWNER_STEADY_CLOCK_AND_NATURAL_SYNC_KO.md, G09_OWNER_WSL_TIMESYNCD_POST_REPAIR_RESULT_KO.md, G09_OWNER_WINDOWS_VERIFY_WSL_PREFLIGHT_KO.md, G09_MVP_FREEZE_F06_CLOCK_BOUNDARY_REVIEW_KO.md.
- F06 raw archive SHA256 15ffb8e7363d66b3a9bae7f06eb50934cd8054f71ab01b3d59f8da95af95ee78, manifest SHA3073ff078fc56996be1c669428dca484bbf36af4603f06fbb2cb396295d401b6, 37 files. original actual source PIN0b044f528ffd99b23d563f32eddf27833dea7566. Existing verified receipt Ch15/evidence/g09/owner_l3_r07_receipt.json. Raw archive 재확보 필요.
- Latest owner evidence source: last Windows archive reported SHA7700eec1fce9c1deb0a8ea25f740c3468cc68d86252d0edf64ed98eddf4f1f3e (88510B), long steady archive SHA008fd25f8cbd9db72d8840bf50020cf53d9f8bf642b1d9cc0a2d0c48e3ee39e2 (4081160B), stop/restore archive SHAbf5a76bcafb56b339c37ac60d3afef58ea0a4769f9ed9d6f94b870c45298925e (84195B). 실제 private workspace에서 최신 목록과 receipt로 식별. 전체 byte-level independent verification 미완.
- 현재 QG07 full release BLOCKED, QG08 NOT_RUN(장기 원설정 diagnostic FAIL), QG10 HOLD, F06 FAIL/F01 NOT_RUN, main HOLD. 예약 실행 paused. 다른 프로젝트의 PC/서비스 작업과 겹치지 않도록 active workload census 선행.

## 7. 참고 공식 자료
- Microsoft W32Time 설정 및 점진 보정: https://learn.microsoft.com/en-us/windows-server/networking/windows-time-service/windows-time-service-tools-and-settings
- Microsoft 특수 폴링 문제: https://learn.microsoft.com/en-us/troubleshoot/windows-server/active-directory/specialpollinterval-polling-interval-time-service-not-correct (특정 spike 조건, 현 장애 확정 원인 아님)
- Canonical WSL 시간 동기화: https://ubuntu.com/wsl/docs/stable/explanation/time-sync/
- ROS 2 time design: https://design.ros2.org/articles/clock_and_time.html
- SentinelX 실제 agent help access/security 및 capabilities(full) 결과. 호스트 식별자/개인 경로는 공개 문서에 기재하지 않음.

## 8. 다음 대화창에 전달할 실행 요청
위 문서를 읽고 P0부터 즉시 작업을 시작하십시오. 먼저 현재 실제 원격 권한과 필요한 최소 권한의 차이를 해소하십시오. 사용자가 이미 승인한 실험 범위에서 기존 원격 기능과 검증된 실행기를 직접 사용하십시오. 불가능한 항목이 있으면 한 번의 최소 설정 조치만 정확히 요청하고, 나머지 가능한 작업은 진행하십시오. 매 시험마다 로컬 실행을 요청하지 마십시오. 반복되는 Windows NTP 재동기화와 Remote QA 플랫폼 확대를 중단하고, 실제 로봇 안전·미션 검수에 필요한 증거로 문제를 해결하십시오. 실제 사용자 인수 전까지 자율 개발·검증·보고서 커밋을 진행하십시오. 실행 중 안전·복원 경계를 유지하고, 미확정 항목은 HOLD로 명확히 구분하십시오.
