# G09 RQA Cycle 33 — Qualification 및 독립 복구 시간 예산 계약

## 판정
RQA_QUALIFICATION_DEADLINE_NATIVE_CONTRACT_PASS. RQA-06 실제 운영용 task/supervisor HOLD. Owner L3, 독립 lab, main merge 미승인.

## 문제
기존 read-only Broker subprocess timeout 1080초와 scheduled task 1200초는 620초 idle + 620초 docker/load의 측정 구간 1240초만 고려해도 부족하다. 기존 fixture supervisor worker 최대 3000초, worker+recovery 3500초, watchdog 최대 3600초는 운영용 전체 stage의 시간 예산을 수용하지 못한다. 이를 단순 연장하거나 read-only Broker의 권한을 넓히지 않는다.

## 구현
remote_qa_deadlines.py에 고정된 stage별 예산과 독립 scheduled task 계약을 정의했다.

| Stage | cap(s) |
|---|---:|
| apply | 120 |
| terminate | 60 |
| verify | 120 |
| postflight | 180 |
| collect | 3300 |
| evaluate | 180 |
| final | 120 |
| 합계 | 4080 |

추가 overhead 예산 420초, worker 4500초, 독립 restore 300초, worker task 5400초, recovery task 6000초. 이는 최악 stage cap 기반 설계값이며 실제 성능 측정 결과가 아니다. 별도 task가 각각의 종료 경로를 갖고 독립 복구가 worker job의 kill 영향을 받지 않아야 한다. verify_budget은 부족한 cap과 bool 등 잘못된 타입을 거부한다.

remote_qa_wsl_stages.py의 dispatch는 고정된 stage timeout 계약과 불일치할 경우 stage claim도 남기지 않고 호출을 차단한다. guest_action은 apply/verify/postflight/final만 허용한다. restore는 독립 adapter 전용이며 worker guest_action으로 호출하지 않는다. 기존 collector PIN, 620초 조건, read-only Broker cap/권한과 fixture supervisor 한계를 변경하지 않았다.

## CI 증거
- 계약 모듈 736277c6248672deb95427cedd3b177e0586bebc
- stage 연동 263c028aaf6c23dd88d307268b01342c5842a268
- 테스트 9f596acca0922a831d000714fdd965653a12aab3: Runner 46325212177 PASS
- path filter 및 최종 기능 PIN f6834b029cdd016bab62be457e6a50242a9ca8eb: Runner 46325222424 PASS, Book 46325222413 PASS
- Linux Job 141542335393 및 Windows Job 141542335075에서 complete fixed sequence와 deadline contract 거부 테스트 원본 로그 확인. Windows scheduled recovery fixture RQA_TASK_BOUNDARY_PASS, owner_mutation=false.
- Artifact 15335462561, host profile 1303 bytes, API digest sha256:1bbc1e0becc2fa3d32bfe9082c38842cd25533146e900e6a159573097ca55910. raw ZIP 독립 hash 검증 미수행, 실환경 evidence 아님.
- Book 46325212109는 cancelled이며 최종 PIN Book PASS로 대체 확인. Installer 46325222455는 보고서 작성 시 in_progress.
- 실제 620초+620초 측정, 실제 장시간 task와 실제 복구는 수행하지 않았다.

## 정확한 다음 재개 지점
Cycle 34 — 독립 startup/logon recovery discovery 및 durable journal/lease 계약. 선행 복구 attempt가 있으면 자동 재시도 금지. mutation 가능 상태에서 적용 attempt가 없을 경우 실제 read-only state/protected baseline 확인 없이는 원상복구를 증명하지 않는다. 실제 request slice/collector containment와 Docker ID receipt 생산·검증을 별도 새 immutable PIN으로 구현하고, 실제 Windows scheduled task를 고정 경로/권한 및 독립 lifetime에 연결한 후에만 RQA-06/07 운영 검수로 진행한다. 
