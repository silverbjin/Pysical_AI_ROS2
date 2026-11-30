# G09 P2 R05 — Owner 재개 읽기 전용 진단 (2026-11-30 KST)

## 범위와 기준
- 재개 기준 main 1931cac92585fc155357880b584c72c76d67257c, PR208 72db9392fa8e8c9fa3eb8e4033453bedeb299430, PR210 bfb4ff4f43a49ab3cbb7ee5c34f2730f35ab50e3, PR209 131ccd9a570ac59c8a023047421ab45c3e2d0268. 세 PR 모두 Draft/미병합. PR209 Remote QA 동결.
- 이전 HEAD CI Book46416401410, P0 46416401436, Windows46416401465 success 재확인. Owner L3와 구분.
- R03 기존 실제 2100.1784849s/420 heartbeats/8개 기대 결과 PASS 계승. 재실행하지 않음.
- SentinelX 실제 연결 19:21:44 KST부터 유지, 31개 exact allowlist, script_run disabled, 보호 증거 read-only. Ubuntu 22.04/24.04 및 Docker WSL 모두 Stopped. 관리자 직접 configuration query는 rc1 0x80070005. 기존 P2 one-shot task Ready, last result1(역사적 실패), 재실행 없음. 새 전체 53-row snapshot, R03 task census 및 verbose Last Sync Error 미확인.

## 실제 수치
기존 허용 명령 w32tm /stripchart /computer:<reference> /samples:5 /dataonly. 두 명령 모두 native returncode0, 개별 timeout 0x800705B4는 유효 표본에서 제외. 단위 ms, signed offset 양수. 아래는 tool 응답에서 전사한 실제 sample(원본 ZIP은 아님). 절대값 중앙값을 산정.

| 구간 KST | Reference | Signed samples ms (시간순) | 유효 | Median | Max |
|---|---|---|---:|---:|---:|
| 21:55:06–15 | Microsoft | 122.2361,121.4424,121.0789,timeout,timeout | 3/5 | 121.4424 | 122.2361 |
| 21:55:21–29 | Cloudflare | 122.2773,122.2819,122.0132,121.6780,120.1636 | 5/5 | 122.0132 | 122.2819 |
| 21:56:52–21:57:01 | Microsoft | 120.5995,119.8528,119.4094,timeout,timeout | 3/5 | 119.8528 | 120.5995 |
| 21:57:07–15 | Cloudflare | 120.7961,119.9344,119.8373,120.3445,120.3957 | 5/5 | 120.3445 | 120.7961 |

각 reference 유효 4~5, individual absolute median <=100ms, max <=200ms. 모든 median FAIL; Microsoft 양쪽 count FAIL; 모든 max PASS. 두 구간은 자연 poll 전후 진단이며 R05 formal consecutive final windows 아님.
- 21:54:48~55 status last sync21:39:42, LI0, stratum5, root dispersion176.0003ms, time.windows.com,0x8, peer poll1024s, host poll2048s, remaining108.6299919s.
- 21:56:33 peer remaining7.3240568s. 이후 status last sync21:57:02, LI0, stratum5, root dispersion170.9785ms. peer/host poll2048s, remaining986.9766553s. 새 sync timestamp는 자연 poll과 일치하나 event provenance/verbose sync error는 미확인. 수동 resync 호출 없음.
- 이전 21:10 medians171.6906/172.0502ms 대비 감소. 여전히 기준 미충족, 안정 plateau라고 단정할 증거 없음.

## 판단 및 다음 실행
R05 기능 PIN 041aaf6b22071ad34d227a6f9ec1832b92cb401b, raw SHA256 f176935e9cff5625f37c625abc9552d4101ecfa2c0bebc94a5139d9c3b867cff (기존 CI receipt). 소스 param 계약은 -Collect (switch) 및 -ExpectedSha (string), -Mode Collect 아님. 해당 immutable source에서 entry count/median/max, exact R03 task census, 1200~1800s 자연 sync, 30s 간격 final windows, archive receipt 마지막 생성 확인. 이번 회차 raw bytes 해시 재계산/actual Collect 미수행. 현재 entry FAIL이므로 사용자 실행 요청 금지. 다음 fresh measurement에서 두 reference 각각 gate 충족하면 한 번의 관리자 PowerShell 원샷으로 Collect 실행(기존 원격 allowlist에 해당 호출 없음); actual archive 독립 검증 후만 R05/R06 판정. 신규 코드 개발이나 인프라 변경 없음. Windows clock/registry/service/task/WSL 및 SentinelX 정책 변경 없음.
P3는 P2 full acceptance 후 기존 active-service read-only long 진단으로 재개. 기존 mutating bootstrap 우회 금지. F06 FAIL, F01 NOT_RUN, QG07/08/10 HOLD, main HOLD. 실제 로봇 미션 시작하지 않음. 본 기록은 측정 증거이며 신규 기능 구현/최종 인수 성공 아님.

## 재개 22:00–22:01 실제 추가 진단
- 22:00:41 status last sync21:57:02 LI0 stratum5, root dispersion170.9785ms, 0x8, peer/host poll2048s, countdown779.6044056s.
- MS22:00:56–22:01:04 signed ms 116.4263,116.6101,117.0597,116.7895,timeout: n4/5 median116.6998 max117.0597. CF22:01:09–18 signed ms117.4552,118.0137,116.8783,115.9012,116.9587: n5/5 median116.9587 max118.0137. Both command rc0. Coverage/max PASS, both median FAIL. No clock mutation, no new R03, R05 Collect NOT_RUN. Diagnostic only.
- Existing R05 collector requires new natural sync during 1200–1800s observation; peer poll interval now 2048s, so before actual launch inspect live countdown to avoid known no-poll window; do not modify thresholds/poll settings or guarantee future sync. Actual final archive and full administrator audit still missing.
- CI RED46423727792 job141865217421: first scope check rejected exact new educational report path; all later Windows tests skipped. Book46423727845 and P0 46423727703 GREEN. Not a robot/clock regression. Minimal fix commit a3de9e7c6117e08872c165b5cda9510c2bec86d0 adds only this specific report path to existing workflow allowlist; no wildcard, no test/threshold/release code changes. Next CI result pending at this record. Keep original R05 execution PIN and all prior receipts. P3/F06/F01/main HOLD.
