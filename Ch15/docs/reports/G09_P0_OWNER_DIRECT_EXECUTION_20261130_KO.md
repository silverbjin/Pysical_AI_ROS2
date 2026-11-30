# G09 P0 — Owner 직접 실행 실증 및 권한 경계 감사 (2026-11-30 KST)

## 1. 목적과 재개점
인계 PIN 20d546d13cc31e7baef697f626d58b431a4f159a, PR210 clock HEAD 동일, PR208 mission HEAD 72db9392fa8e8c9fa3eb8e4033453bedeb299430, main 1931cac92585fc155357880b584c72c76d67257c, PR209 remote HEAD 131ccd9a570ac59c8a023047421ab45c3e2d0268. 모든 PR draft/open. Remote QA MVP freeze 유지. 실제 사용자 PC가 공식 실험 환경. 사용자 반복 실행 요청 금지. 본 회차는 실제 읽기 전용 원격 실행 및 기존 증거/소스 감사이며 CI fixture를 실제 검수로 대체하지 않는다.

## 2. 가설과 실제 시험
가설: 원격 연결 실패가 아니라 agent policy와 Windows 실행 토큰의 독립적인 권한 제한이 핵심 blocker. 14:38~14:41 KST 실제 SentinelX list_hosts/capabilities(full)/help(access/security)/exec/read/edit/list/notifications 확인.

| 시험 | 실제 결과 |
|---|---|
| Host online, v0.23.60 | operational=true, 1 host |
| Policy | allowlist 22, script_run disabled, services/playbooks empty, timeout max 600s; workspace/uploads rw, read cap 65536 |
| Windows whoami / groups | rc0, Medium integrity SID S-1-16-8192, Administrators SID S-1-5-32-544 deny-only; elevated admin 아님 |
| w32tm /query /status 및 /verbose | rc0 둘 다 성공. 기존 prefix 규칙으로 verbose 허용되는 새 사실 확인 |
| w32tm /query /configuration | rc1, OS access denied 0x80070005 (agent policy와 독립) |
| w32tm /stripchart /computer:time.windows.com /samples:5 /dataonly | command_not_allowed (실행 안 됨) |
| config.yaml read | path_not_allowed; 공식 help도 operator/dashboard edit 필요 명시 |
| wsl --list --verbose | rc0, 대상 및 기타 두 distro 모두 Stopped 당시 상태 |
| Ubuntu-24.04 /usr/bin/id | rc0, 6.78s, uid1000; 대상 distro 시작됨(시계 warm 상태에 영향 가능) |
| Ubuntu-24.04 -u root --exec /usr/bin/id | command_not_allowed; 실제 root 직접 실행 미실증 |
| timedatectl status | rc0, NTP active / synchronized yes; 상대 시계 안정성 PASS 아님 |
| docker ps -q | rc0, 결과 없음; 해당 Docker 조회 기준 실행 컨테이너 미관측, 전체 Windows 업무 census는 아님 |
| workspace sentinel_edit/read | 단일 새 텍스트 receipt 작성 및 동일 내용 회수 rc0, 39 bytes, CRLF; 증거 파일 유지 |
| background exec (고정 id) | job 제출→notifications_check succeeded exit0 0.5s→notifications_get 호출 성공; 장기 실행 증명은 아님 |

현재 Windows status: LI0, stratum5, source time.windows.com,0x9, last good 14:16:59 KST, poll1024s; verbose phase offset 0.1015520s, root dispersion7.9109720s, last sync error2, last good age1285.8538716s. Korean console encoding 손실로 ASCII/수치 중심 판독. 외부 UTC 두 참조 미측정. phase offset과 외부 UTC median은 동일 지표 아님. Resync/clock write/service mutation/agent setting change/other distro shutdown 없음.

## 3. 권한 최소 차이와 공식 변경 경로
실제 agent help access: config.yaml은 workspace/uploads 밖, op:edit 및 read 불가. Operator가 기존 파일 백업 후 기존 allowed_commands 항목에 필요한 항목만 추가, 지원되는 dashboard Edit config(가능한 경우) 또는 로컬 operator terminal, 공식 reload. help는 op:restart service=sentinelx 또는 서비스 설치형에서 elevated Restart-Service SentinelX를 안내. 실제 설치형 확인 필요: 과거 설치 스크립트는 SentinelX ScheduledTask Limited/Interactive를 검증한다. 서비스 설치 여부를 추정해 재시작하지 않는다. 설정 형식은 실제 파일 확인 후 기존 형식 유지(과거 installer는 JSON 파싱; 현재 bytes 미조회). 설정을 새로 덮어쓰지 말 것.

읽기 전용 진단/장기 smoke에 필요한 최소 후보(기존 prefix allowlist 유지; interpreter나 w32tm 전체를 허용하지 않음):
- w32tm /query /peers
- w32tm /stripchart /computer:time.windows.com /samples:5 /dataonly
- w32tm /stripchart /computer:time.cloudflare.com /samples:5 /dataonly
- wsl.exe -d Ubuntu-24.04 -u root --exec /usr/bin/id
- wsl.exe -d Ubuntu-24.04 --exec /usr/bin/sleep 65
이 목록은 P0 부분 개통 후보이며 현재 미적용. sleep background timeout120 및 완료 receipt, 허용 밖 harmless 명령 차단 재실증 필요. 원복은 백업 config 정확히 복사 후 동일 공식 reload와 capability 재확인. 기존 workspace 경로 유지.

| 필요 작업 | 실행 주체 / 제한 | 복원 및 증거 | 상태 |
|---|---|---|---|
| 외부 NTP 두 참조 | 현재 Windows 일반 계정, 위 stripchart 고정 | 읽기 전용, output/exit | policy BLOCKED |
| Windows 상세 config 및 P2 단일 adaptive observation | 승인된 관리자 실행 주체, 기존 PIN f2aae0eeb4e81cbaa6d9e9c4aef19258c46c100e / SHA 9b03a09dafb8873b1d2ab8802037120de330625d7a2ed3e768c42fec2172f82f, 기존 backup/restore 계약 | 기존 원설정 및 independent restore 검사; 제한 workspace receipt | OS BLOCKED; fixed privileged entrypoint 미실증 |
| WSL root read-only 및 P3 single variable | 대상 distro만; 기존 PIN 0816a5d116063fd0816c3de50d3a00a4fe0043cb, SHA 6f4eb849209178be00ace6e0958a80b8d5fae6ebd08d35bd56c186bfdeb89cda | 기존 transaction/verifier, hard HOLD 및 원상복원 계약 유지 | root read policy BLOCKED, production HOLD |
| 실제 F06/F01 | 기존 승인된 normal-user 고정 실행기, 환경 gate 이후 | UUID/STOP/cleanup/원본 archive | 환경 gate HOLD |
| 증거/종료 | 기존 workspace rw, background notifications | 원본 private 전송, byte-level 해시 별도 | text/short job PASS, long/binary independent NOT_RUN |

기존 installed runner e9ca48d2a83aabe2bdd185f90f565aeeba4fc3f4의 install_ch15_remote_qa.ps1 실제 소스 확인: Ch15RemoteQA ScheduledTask는 Limited/Interactive, 보호된 ProgramData root, 고정 inventory/preflight/readiness이며 no service/time mutation. 이 기존 task를 높은 권한으로 바꾸거나 범용 명령/스크립트 실행 허용으로 우회하지 않는다. 기존 production dispatch 미배포. 현재 지원 기능에서 고정 관리자 실행 주체/장기 실험 dispatch가 검증되지 않았으므로, 위 read-only 목록만으로 모든 P0 권한이 확보된다고 안내하지 않는다. 한 번의 설정으로 완전 개통 가능한지 아직 확정 불가. 추가 범용 broker/agent 자체 privilege 확대 금지. 사용자에게 반복 설정/실행을 요청하는 대신 안전한 고정 관리자 경로 확인 후 필요한 설정을 통합해야 함.

## 4. P1 병행: 기존 증거 회수 및 소스 대조
- Owner workspace에서 이전 Windows ZIP 88510B 및 long steady ZIP 4081160B의 존재 확인. 각 sha256 sidecar 실제 읽기 결과 각각 7700eec1fce9c1deb0a8ea25f740c3468cc68d86252d0edf64ed98eddf4f1f3e, 008fd25f8cbd9db72d8840bf50020cf53d9f8bf642b1d9cc0a2d0c48e3ee39e2, 인계문서와 일치. ZIP bytes 재확보/독립 SHA 계산은 아님.
- 기존 F06 raw archive SHA 15ffb8e7363d66b3a9bae7f06eb50934cd8054f71ab01b3d59f8da95af95ee78 / 37 members. 현재 허용 workspace의 관련 디렉터리와 uploads 최상위에서 원본 미발견. 이전 R07 receipt 실제 fetch, 이전 원본 검수 4 외부/163 내부 재사용; 이번 원본 MCAP 재디코딩 없음. 공개 repo raw 업로드 금지.
- 실제 F06 source PIN 0b044f528ffd99b23d563f32eddf27833dea7566에서 fault_F06.yaml은 profile mock, pick_aborted, retry_budget3. 따라서 실제 Owner 실행이지만 실제 물리 full mission 성공과는 구분.
- sensor_watchdog.py L13~21: STEADY_TIME 50ms timer, arrival time.monotonic, ROS-clock stamp age, invalid scan / arrival gap >1s / invalid stamp / age 밖 0~300ms 중 하나면 latch.
- command_arbiter.py L15,23,29~42: watchdog heartbeat의 monotonic receipt, STEADY_TIME timer, readiness/command arrival, ROS command age. Safety latch를 무시하지 않는다.
- mission_executor.py L65~68,102~105,206~214: STEADY_TIME timer, monotonic readiness/safety age <=0.3s, safety not latched, owner check; 실패 시 readiness_or_safety_lost.
- recovery_executor.py L85~98: terminal6+resolved에 대해 budget.resolve(safe,all_terminal). RETRY 뒤 안전 gate 불충족이면 중단 가능한 구조.
- mission.launch.py L9~13은 mock 노드 시작. F06 실제 실행의 정확한 clock 설정은 원본 런치/로그/MCAP과 대조 필요. 별도 table_navigation.launch.py의 Nav2 use_sim_time true를 F06 mock에 기계적으로 대입하지 않는다.
- 기존 receipt: PICK terminal6 1, RETRY 1, watchdog latch→arbiter 526599ns, fault receipt NOT_RUN, F06 ABORTED/owner FAIL, 7 child exit0. 시간 step과 latch의 인과/최초 watchdog 조건은 원본 부족으로 미확정. F06 실패가 retry budget 구현 결함이라는 증거 없음. 이번 소스 감사에 따라 안전 임계값 변경 없음. 원본 확보 시 각 clock domain 별 arrival gap/ROS age/scan validity/readiness heartbeat를 최초 latch 직전 bracket에서 비교.

## 5. 판정과 다음 재개 지점
P0 actual remote read/write/short background PASS, P0 full REMOTE_EXECUTION_POLICY_BLOCKED. P1 receipt/source audit partial, raw NOT_RECOVERED. Host clock current sync error2, external UTC NOT_MEASURED; Guest timedatectl synchronized yes는 QG08 PASS 아님. QG07 BLOCKED / QG08 NOT_RUN (기존 장기 diagnostic FAIL) / QG10 HOLD / F06 FAIL / F01 NOT_RUN / OWNER_HANDOFF_NOT_READY / main HOLD. 다음: 고정 최소 권한 경로 확보와 long harmless smoke, F06 private 원본 회수 및 최초 latch 조건 분석, 이후 P2/P3 기존 승인과 hard gates 아래에서 단일 변수 실행. 무의미한 resync, 기존 scoped PASS 반복, Remote QA 추가 개발 금지. 이번 커밋은 문서만 변경; 실제 코드/CI 변경이나 새로운 실행 검수 PASS 없음. 원본 개인 계정, 호스트 식별자, IP, 경로 및 민감한 raw 출력은 공개 보고서에서 생략.
