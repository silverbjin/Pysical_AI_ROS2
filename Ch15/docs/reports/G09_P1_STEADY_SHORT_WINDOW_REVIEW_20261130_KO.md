# G09 P1 — 기존 장기 원본의 짧은 구간 재계측 및 P0 운영 권한 경계 (2026-11-30)
기준 PR210 HEAD 099096d1a827c76f2252cac61ca40e45666458cd. Remote QA 추가 개발 없음. 원래 검수의 10s window / ±1000ppm / step >100ms / 620s x2 gate는 변경하지 않는다. 본 보고서는 기존 실제 Owner 관측의 추가 원인 분석이며 새로운 실험 실행이나 acceptance PASS가 아니다.

## 1. 문제와 가설
기존 620s x2 active steady 진단의 load 10s window32 FAIL(+1401~1838ppm), idle 전체 cross-layer candidate, 그러나 idle timex 순간 위반 2건. 전체 평균이나 10s 평균만으로는 짧은 속도 변화를 놓칠 수 있다. 부하가 있을 때만 발생하는 현상인지, REALTIME 단발 step인지, RAW/MONO 상대 속도 변화인지 좁힌다.

## 2. 실제 원본 범위 및 방법
- Private workspace 기존 archive 4081160B, sidecar SHA256 008fd25f8cbd9db72d8840bf50020cf53d9f8bf642b1d9cc0a2d0c48e3ee39e2. Extracted raw JSONL을 SentinelX read로 구간 회수. 각 timex 파일 125행 전수(총250), docker/host/samples.jsonl 6001~7100행(1100), idle/host/samples.jsonl 7801~8400행(600). Load 세부 adjacent pair 재조회는 6460~6520, 6620~6680, 6770~6850. 각 read 100행 이하, 필요한 구간 응답 잘림 없음. 개인정보/절대 호스트 식별자 미공개.
- 첫 행 MONOTONIC을 각 phase 경과시간 원점으로 설정. 원본 RAW read bracket m0/m1를 사용한 20 sample 간격(약1s) 비중첩 endpoint 비교. lower_ppm=(delta_RAW/(m1_end-m0_start)-1)*1e6, upper_ppm=(delta_RAW/(m0_end-m1_start)-1)*1e6. 기존 analyzer의 보수적 bracket 식과 동일. 짧은 gap/끝 구간은 별도 기록. 이 표는 새로운 gate를 제정하지 않는다.
- Timex instantaneous predicted RAW/MONO ppm = (1/(tick_us/10000 + freq_ppm/1e6)-1)*1e6. 실제 5s sample은 연속 writer trace가 아니고 offset 항에 따른 미계측 보정까지 모두 설명하지 않는다.
- Windows 이전 ZIP의 공식 single-use private download link 생성 성공(88510B); 격리 분석 runtime의 POST 다운로드는 DNS resolution 실패. 다른 등록 host도 없음. Archive bytes 독립 검증 NOT_RUN; 링크/경로 미공개. 원본 F06 ZIP 추가 회수 미완, 기존 receipt는 보존.

## 3. 실제 결과
### Load: 1100개 raw host 표본 / 300.132~355.134s
| 약1s 시작 (phase s) | lower~upper RAW/MONO ppm | REALTIME minus MONOTONIC delta (ms, 약) |
|---:|---:|---:|
| 320.132 | -456.63~-456.13 | +0.004 |
| 324.132 | +17971.24~+17971.95 | +0.011 |
| 325.132 | -455.16~-454.46 | +0.001 |
| 332.132 | +3963.66~+3964.27 | +0.015 |
| 340.184 | +2507.64~+2508.24 | 0.000 |

약1s peak는 +17971ppm(약 +1.797%). 인접 50ms 구간 재조회에서 324~325s 안의 여러 표본쌍이 +18030~18138ppm 근방. 예: t325.031568236, delta MONO50.018351ms, delta RAW50.9312ms, excess0.912849ms, delta RT-MONO0.009529ms, bracket +18034.375..18050.349ppm. t324.231653502 및 t324.881625162에서도 유사. 따라서 1s 이상은 단일 큰 REALTIME step 하나가 만든 결과가 아니라 복수 인접 구간에서 관측된 상대 속도 이상이다. RT-MONO 수치는 1s 표에선 일반 수치 계산(큰 epoch 정수 표현 오차 소량 포함), 인접 쌍에선 원본 정수 문자열 BigInt 차분 사용. 332.681618624s 인접 쌍 RAW excess0.202323ms, 340.583670867s 0.131786ms. QPC/RAW 절대 원인은 이 데이터만으로 확정하지 않는다.

### Idle: 600개 raw host 표본 / 389.999~419.949s
| 약1s 시작 (phase s) | lower~upper RAW/MONO ppm |
|---:|---:|
| 394.999 | +1274.86~+1275.96 |
| 395.999 | +1278.16~+1279.56 |
| 402.999 | +1801.16~+1802.26 |
| 409.999 | +1846.77~+1847.37 |
| 410.999 | +1318.74~+1319.94 |
| 417.999 | +1428.17~+1429.77 |

동일 원설정 idle에서도 1s 단위 변화가 확인됨. load 단독 원인 가설은 지지되지 않는다. 기존 idle 10s window max400.308364ppm 및 idle candidate 판정과 모순 아님(시간 해상도 다름). 별도 full timex gate 위반으로 idle qualification PASS는 원래도 아니었다.

### Timex 250행 전체 독립 계산
- idle: tick9961, freq+45.565429688ppm → +3869.349ppm; tick9983, freq+5.14175415ppm → +1697.736ppm. 125행 모두 status0.
- load: tick9970, freq+21.121337891ppm → +2987.779ppm; 125행 중 status8193 1건. 5s timex 표본 자체의 t=340.2456s(첫 timex 표본 기준), host phase 기준으로 약340.494s. 원래 320~330s 실패 window와 같은 시점이라고 간주하지 않는다. 324~325s RAW/MONO peak를 5s 샘플이 놓칠 수 있다. 두 시간 원점이 다름.
- 결론: WSL 공유 clock discipline의 간헐 속도 변화가 idle/load 공통으로 관측되며 기존 10s 평균은 peak 크기를 은폐한다. 실제 writer(chronyd/timesyncd/host correction)의 causality, Windows UTC와의 직접 인과, F06 최초 watchdog 조건은 여전히 미확정. 정상적인 안전 차단을 오류로 취급하거나 freshness/timeout을 완화하지 않는다.

## 4. 다음 실제 검수와 P0 사용자 필요 경계
- 현재 P2 PIN f2aae0eeb4e81cbaa6d9e9c4aef19258c46c100e Windows script source를 재확인. L988~991 hash/pin/single mode/admin 요구, L997 고유 evidence root. 기존 실험에서 사용한 adaptive mode만 허용. Admin token 없으면 직접 실행 불가.
- P3 PIN 0816a5d116063fd0816c3de50d3a00a4fe0043cb 실제 L284~304: VerifyBundleOnly는 실행 가능하지만 actual WSL2 E2E hard HOLD는 유지되어 실제 Run-GuestTransaction 호출 전 차단. 사용자 PC 승인과 별개로 복원/배포 gate 해결 필요. 이 PIN을 실행 가능하다고 안내하거나 hard HOLD 우회 금지.
- 공식 Task Scheduler fixed task의 관리자 등록/실행 권한 분리 검토: https://learn.microsoft.com/en-us/windows/win32/taskschd/security-contexts-for-running-tasks 및 https://learn.microsoft.com/en-us/windows/win32/taskschd/registeredtask-setsecuritydescriptor. 기존 SentinelX Limited/Interactive 유지. 관리자 승인된 고정 PIN 실행기에만 실행/조회 권한을 부여하는 방식은 후보이며 실제 PC에서 아직 실증되지 않음. 범용 admin task, 사용자 쓰기 가능 코드의 elevated 실행, agent 전체 privilege 확대, shell/script_run 활성화 금지. P2 작업 등록 시 고정 SHA, 보호된 code/output root, task action/ACL 고정, 단일 on-demand task, 재시도 방지 및 독립 복원 계약 필요. P3는 hard HOLD 해결 이전 privileged 등록 금지.
- 현 정책상 직접 고정 NTP probe, harmless65s 및 root id 실행도 막힘. 기존 report의 최소 allowed_commands 후보와 공식 operator backup/reload 절차 적용은 로컬 operator만 가능. 한 번의 제한 설정으로 진단 개통은 가능하지만 P2/P3 전체 원격 수행 권한 확보로 과장할 수 없음. 신규 privileged 실행 경로는 검증 후 등록, 기존 RQA task 변경 금지.
- 향후 실제 Guest 단일 변수 검수에서는 기존 620s 조건을 유지하며 1s diagnostic review 및 필요할 경우 기존 읽기 전용 timex/writer 계측 주기 해상도를 조정해 짧은 변화와 writer를 같은 boot/MONO 기준으로 관찰한다. 새 acceptance 수치로 사용하지 않는다. 현재 증거만으로 동일 조건 반복/영구 timesyncd disable하지 않는다.

## 5. 상태
P0 partial/REMOTE_EXECUTION_POLICY_BLOCKED, P1 raw extracted subset analysis complete / F06 original NOT_RECOVERED. QG07 BLOCKED, QG08 NOT_RUN (prior original-config diagnostic FAIL), QG10 HOLD, F06 FAIL, F01 NOT_RUN, main HOLD. 현 회차 문서/분석만; clock/service mutation, Remote QA 추가 구현, 로봇 코드 변경, 신규 CI PASS 주장 없음.
