# G09 P0 — 고정 실행 권한 설정 후보 및 writer 원본 재검토
2026-11-30 KST. PR210 clock branch, Remote QA MVP 동결 유지.

## 목적
사용자가 반복 스크립트를 실행하는 방식 대신, 공식 PC의 기존 Limited SentinelX 에이전트를 유지하고 P0 읽기 진단 및 기존 P2 고정 실행에 필요한 최소한의 권한만 한 번 설정한다. 소프트웨어를 elevated 범용 원격 셸로 만들지 않는다. 새 예약 작업은 on-demand only이며 자동 주기/트리거 없음.

## P0 설정 후보
- Ch15/scripts/setup_ch15_owner_p0.ps1. 기본 Plan은 변경 없음; Apply는 동일 로그인 사용자 elevated PowerShell 필요. 기존 config.yaml JSON, allowlist 22개 및 workspace/uploads rw 정확 일치, script_run disabled, SentinelX Limited/Interactive task의 identity/action/running 상태 확인. 다른 설치형이면 무변경 HOLD.
- 5개 진단 명령(두 NTP probe, peers, 고정 root id, 65s sleep), 2개 고정 task의 run/query 총 9개 추가. 기존 agent privilege와 script_run 금지 유지. 새 증거 폴더 read-only. 전체 interpreter/WSL shell/w32tm/schtasks 허용 없음.
- 기존 P2 고정 source f2aae0eeb4e81cbaa6d9e9c4aef19258c46c100e, SHA256 9b03a09dafb8873b1d2ab8802037120de330625d7a2ed3e768c42fec2172f82f. 사용자 입력을 받지 않는 고정 admin read-only task 및 single-attempt P2 task. ProgramData 보호 ACL, admin/system full, 일반 사용자 read/execute. Task principal 동일 사용자 Interactive/Highest, task DACL owner Administrators, user read/execute only; 설치 시 ACL 및 action 재검증. P2 실행 전 read-only admin 결과 및 소스 해시 확인, WSL 실행 배포판/대표 native 로봇·Docker 프로세스가 관측되면 HOLD(타 작업 중단 없음). 실제 P2 시도 후 marker로 반복 실행 차단. P2 성공/실패 여부는 status.json 및 기존 검수기 원본으로 판정, task 종료 코드만으로 PASS 아님.
- 설정 설치 시 read-only admin smoke만 실제로 실행, P2 시간 변경은 자동 시작하지 않음. 기존 config bytes 백업/해시 확인, 원자 교체, agent task reload. 설치 실패 복구 시 기존 config 및 본 설치 task만 복원/삭제 시도, 증거 보존. Rollback은 권한 설정 원복이며, 이미 P2에서 유지한 시간 설정의 원복 명령은 아님. 기존 P2 자체 restore 계약 유지.
- Guest P3 hard release HOLD, F06/F01 미실행. 본 설정은 P3/임의 future code의 관리자 실행 권한을 허용하지 않음. 장기 실행 실제 증명, SentinelX prefix enforcement, task run/query under actual limited token, negative tests, evidence read boundary는 사용자 설치 후 실제 검수해야 함. 전체 원격 실행 권한 PASS 또는 Owner 인수 PASS를 주장하지 않음.

## 이번 실제 읽기 전용 재조회
- 모든 WSL 배포판 Stopped. Windows sync error2 지속, last good 14:16:59 KST, age3568.4189852s, phase offset 52.1704ms. 외부 UTC 참조 미측정. 현재 Windows/WSL 서비스와 시계 설정 변경 없음.
- 이전 temporary timesyncd-stop writer trace에서 ftrace clock=mono, trace 1666/1666 entries, 1678 text lines including headers. 기존 공개 요약의 114 entry/113 exit를 실제 전체 trace 재판독으로 교정: chronyd comm/pid의 clock_adjtime 114 entry/114 exit, Python read-only sample collector 719 entry/719 exit. 이 합계가 1666과 일치. sample collector source modes=0 확인.
- 719개 원본 JSONL에서 인접 tick 값 변경 또는 |freq 차이|>50ppm인 23쌍 선택. 동일 MONOTONIC bracket [이전 sample.m0, 다음 sample.m1] 내 chronyd entry가 23/23에서 관측됨(개별 call은 1~5회). 예: sample phase +3.757s tick10000->9770, freq0->+9.597260ppm, bracket 내 entry5; +51.836s tick9997->10034, bracket 내 entry4. 처음 trace 시각과 sample 원점은 다른 표기이나 동일 MONOTONIC domain에서 비교.
- chronyd 이름/trace PID는 해당 distro의 before/after ps에서 확인되지 않음. sys_enter_clock_adjtime trace format은 clockid 및 timex 포인터만 기록, modes/값을 직접 읽지 않음. 따라서 chronyd의 모든 호출이 쓰기 또는 특정 namespace 소유라는 결론 불가. 23/23은 시간적 동시성으로, writer 후보를 좁히는 증거. 향후 기존 승인된 읽기 계측의 해상도를 높여 실제 writer modes/namespace를 확인. 서비스 임의 stop/kill, tick 쓰기 금지. 원본 archive bytes 독립 검증 및 F06 raw 미회수 상태 유지.

## CI 사이클
- 최초 native P0 QA 46365872207 / job141671326044 RED: 전체 저장소 checkout 중 Ch13 long path; P0 스크립트 시험 자체는 미수행. 기존 장의 파일을 변경하지 않고 Ch15 sparse checkout 적용.
- GREEN native P0 QA 46366055335 / job141671909507: PowerShell 5.1 parser, Plan 11 lines, 고정 wrapper parser, 보호 directory ACL, 실제 Task Scheduler fixed harmless task 등록/ACL 검증/exit0. P0 source raw SHA256 f70d362cf9aa7ce8a2e70d35ffbae842c9fefa19b13eb41463c2fa286a777712. Book 46366055303 PASS.
- 기존 Windows recovery 46366055312 RED: 기존 narrow scope 목록에서 인계/교육문서 및 신규 P0 script/workflow 누락; runner 본문 시험은 skipped. 범위 검사 제거/완화 대신 확인된 정확한 7개 파일만 명시적 목록에 추가(다른 파일 fail 유지). P0 native fixture에 가상 config 원자교체/드리프트 거부/원복 검수 추가. 재검수는 아직 결과 미확정.
- 모든 결과는 hosted fixture이며 실제 Owner 설치/실행 아님. Remote QA PR209 동결. 실제 P0 setup 전 사용자 1회 관리자 조치 불가피. setup result 검수 후 원격 일반/관리자 read-only smoke, 65s job, 정책 밖 명령 차단, P2 실제 단일 실행. P3 hard HOLD 유지, main HOLD.

## 후속 RED → GREEN 및 실제 Owner 설정 요청
- Native config fixture run46366374230/job141672924167 RED: File.Replace(tmp,dest,null)에서 Windows PowerShell 5.1의 null 문자열 변환으로 "The path is not of a legal form." 재현. 사용자 PC에서는 적용하지 않음.
- 기능 PIN 041cc1df408fdad649afe406952aceda6682afd4: 같은 디렉터리에 명시적인 고유 swap backup 경로 사용, 교체 직전 config hash 재확인, 성공 시 임시 파일 정리, 실패 시 swap backup 보존. 보호된 원본 백업 별도 유지. 041cc1df... raw source SHA256 eadf60a639f4cb9fec665aea074fe8e8223672e0ac7d12146d2db234e72642ed.
- Native P0 QA run46366503688/job141673337068 PASS: 실제 Windows PowerShell 5.1 parser, 보호 ACL, harmless scheduled task 실행 및 exit0, 별도 fixture config 원자 교체/드리프트 거부/원본 바이트 복원. P0_CONFIG_FIXTURE_REPLACE_DRIFT_ROLLBACK_PASS, P0_NATIVE_TASK_FIXTURE_PASS owner=false clock_mutation=false. 원본 SHA256 로그 확인.
- Windows time recovery QA run46366503611/job141673336458 PASS: scope guard, Windows PowerShell 5.1 및 pwsh raw source/native mock tests 모두 step success. Book run46366503595 PASS.
- Owner의 실제 WSL version3.0.1.0 kernel6.18.40.1-1 확인(읽기 전용). Canonical time sync 공식 설명 https://ubuntu.com/wsl/docs/stable/explanation/time-sync/ 는 24.04의 timesyncd와 Hyper-V implicit sync 충돌 가능성 및 비활성화 제안을 설명. Microsoft WSL issue #12583 https://github.com/microsoft/WSL/issues/12583 에 유사 tick9167 및 WSL3.0.2 kernel6.18.40.1에서 반대 방향 drift와 동기화 충돌 사례 보고. Docker Desktop #761 https://github.com/docker/desktop-feedback/issues/761 에 distro 밖에서 관측한 chronyd clock_adjtime 사례. 외부 이슈의 주장과 Owner의 독립 계측은 구분; 동일 원인 또는 동일 해결책을 확정하지 않음. 새 영구 변경 없음.
- 사용자 1회 설정 실행기: 관리자 Windows PowerShell(기존 SentinelX 로그인 계정 동일)에서 고정 raw PIN의 script를 다운로드, SHA256 일치 검증 후 powershell.exe -NoProfile -ExecutionPolicy Bypass -File <verified_file> -Apply. 설정 성공 마커 CH15_P0_SETUP_COMPLETE. 실패 시 메시지/rollback 판정 확인, 자동 재실행 금지. rollback은 동일 파일 -Rollback, 작업 running 중에는 차단. 설정 자체 P2 NOT_RUN. 기존 agent 작업이 Running/Interactive/Limited이며 action이 agent 설치 경로 내일 때만 진행. 실제 PC에서 agent reload/권한 및 별도 task trigger 검증 필요.
- 설치 뒤: 원격 capabilities 31개, script_run disabled 유지, 기존 agent medium token, 추가 read-only evidence 경로, fixed task query/run, 관리자 read-only 결과, 65s harmless background exit, root id 및 negative allowlist smoke. P2 실행은 모든 WSL stopped 및 기존 승인 확인 후 1회 remote dispatch. P3 release hard HOLD를 제거하지 않음. P0 actual setup NOT_RUN, F06 FAIL/F01 NOT_RUN, OWNER_HANDOFF_READY=false, main HOLD.
