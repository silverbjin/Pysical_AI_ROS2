# G09 최종 통합 QA — 제한 범위 Linux 인수 준비
판정 `PASS_SCOPED_LINUX_ENTRYPOINTS_OWNER_L3_PENDING`. T20 전체/L3 승인 아님. 실행 PIN `70ed8b509809b09db26f57e4f9a7aea9f83d095c`, bootstrap SHA256 `40c306ac8cf2ff7e652e9b36e3f880f771e2f9276ec17a5589a5e149d403c606`. 문서/영수증 closeout commit과 실행 PIN 구분.

## 실제 CI
| 경로 | CI | 판정 | 실제 근거 |
|---|---|---|---|
| Contract | 45969586572 | PASS | 5/5, C24/CLI7/Q12/guide9 mapping; source drift/asset 미승인 exit2; design 실제 |
| Build | 45969586572 | PASS | 6 packages, 11 explicit unittest files, rosdep/import/launch |
| Mock | 45969586572 | PASS | COMPLETED, exact terminal4 UUID, 23 events/134 statuses replay, clock160, control0 |
| Joint | 45969586572 | PASS | 4800 actual steps +800 synthetic LPF, scoped independent |
| Fault F06 | 45969586572 | PASS | 3 picks, 35 events, ABORTED; other 4 actual G08 cases reused |
| ICD | 45970210242 | PASS | 8 IDL and actual DDS |
| Markers | 45970210242 | PASS | actual marker and clock probes |
| Cube | 45970803433 | PASS | actual RGB-D normal10/invalid3/occluded3, max error2.045876541mm, min IoU .9216202813, stamp skew0; signal regression3/3; 4/4 exits0 force0, graph0/container0 |
| Physical basic | 45943468828 | underlying historical PASS | exact V6 downstream, assessor10/10, Ch13 tree same; new positive owner wrapper NOT_RUN |

V1/V2 cube function GREEN exit RED remains recorded. V2 traceback proves detector publish after context invalidation; RMW rollback alone did not resolve. V3 dedicated signal stop flag, no native handler, callback finishes before context shutdown, exception propagates. All detector thresholds/frames and physical safety contracts unchanged. [V1 RED](G09_V1_CUBE_SHUTDOWN_RED_KO.md), [V2 RED](G09_V2_CUBE_LIFECYCLE_RED_KO.md).

## 증거 및 브랜치
Public ZIP 10/10 SHA256, 163/163 manifest entries independently checked. Original evidence archives 12/12 and 258/258 file hashes verified by CI; raw tar not locally downloaded. Failure archives included. Graph/containers zero for passing applicable isolated paths, no global WSL2 residual claim. 14/14 protected chapter trees and existing 7 tags unchanged. [receipt](../../evidence/g09/final_receipt.json), [source audit](../../evidence/g09/source_closure_audit.json). No raw asset/MCAP redistribution; public summaries only (historical G08 incident remains recorded).

## 남은 인수
Actual WSL2 L3, native positive wrapper and complete all sequence NOT_RUN. Physical basic prerequisites validated environment/asset approval and original 94 asset bytes required; negative preflight verified. Faults wrapper actual F06 representative; other four G08 accepted probes unchanged, not claimed actual all-wrapper. External bag analysis and Git lab wrapper separately not run (normal record/replay decoder and earlier Git evidence reused). GUI manual WSLg NOT_RUN, excluded. Manuscript mapping C10/C21/C24 differences documented, manuscript edit not performed. Full pick/return/place and physical F01 BLOCKED; publication/license/redistribution HOLD. Owner evidence and separate approval before main merge. [WSL2 guide](G09_WSL2_OWNER_ACCEPTANCE_KO.md).

## 최종 Owner MVP 인수 — 2026-11-30 (최신 판정)
**OWNER_MVP_SCOPED_PASS — 9/9.** 이전 OWNER_L3_PENDING 및 clock HOLD는 합의한 MVP 범위에서 이 판정으로 대체하되 과거 실패 증거는 삭제하지 않는다. 사용자 조건부 지시 "성공 증거라면, G09 MVP 최종 인수 정리 및 사용자 승인에 따른 main 병합 단계로 진행하라."에 따른 PR208 단독 병합 준비. PR209/210 독립 시간/Remote QA 작업은 동결 및 미병합. 별도 환경 정확도/장시간 안정성 인수 DEFERRED_NON_MVP. 
| Owner scope | result |
|---|---|
| Build / Mock / Cube / Joint | PASS 4/4, R01 historical receipts |
| F03 transient / F03 persistent / F04 | PASS 3/3, R07 actual owner receipts (PR210 aa86cbd895b4021fcb89daca05d220f1eae9a31b) |
| F06 | PASS, actual owner 20261130T131824Z_88902bf1818e4ab680329416d6bdd6b5; 42/42 integrity, three picks, two retries, ABORTED, 7/7 exit0; old PIN 0b044f528ffd99b23d563f32eddf27833dea7566 |
| F01 | PASS, actual owner 20261130T134545Z_2c9394d2804240ce8a0a4d615041865c; new PIN 6d4fa07f8c101571ad4a2c3fc40630310a6bf623 |
F01 raw archive 322608 bytes, outer SHA256 226b6559338e5985e2b41bdc465905d5ad0514978c6b709b3a29fdc6fcfa3624, manifest SHA256 10d9085a044dc21058f33e713e5a3eda5416f04b38bff9f4f7b7b6478e76f9bd, unique safe regular files, exact manifest set, 42/42 hashes independently rechecked. Source receipt 392 file entries, requested/actual PIN equal, bootstrap verified true, 14 protected trees recorded. Actual owner PASS/exit0, injection observed PASS, record PASS, analysis PASS, scan receipt loss during NAVIGATING, UUID 58267ab2a2384fb3a33a50ed3831830c accepted/cancel requested/terminal status6, command block, MOCK_ZERO 7 samples, END ABORTED all_terminal=true, no pick, 11 events, 92 statuses, 11 recorded topics, exact payload count11. Last scan receipt to guard .342960934s, block to zero publish .000202106s, mission .705707847s; seven children exit0, forced0, container0, domain94 ten empty graph samples. Host 2601 samples COMPLETE no step observed; container 130 samples PARTIAL one gap, INCONCLUSIVE; no absolute clock/full stability guarantee. Owner full elapsed 131.156s, stage markers present; APT index43s/package14s/build29.1s. Prior F01 canceled retained.
Functional PIN CI46431069896 job141890679526 5/5 targeted progress tests and bash syntax PASS, Book46431069829 PASS; later docs-only head 5fc710b1aa110072493d68835f039d8460b46ee3 G09 CI46431248943/Book46431248869 success. No accepted lab rerun. F01 owner actual validates updated runner with preserved mission logic. Raw archive/MCAP/environment not published.
**Scope boundaries:** mock fault injection is not physical F01. Actual native positive owner wrapper NOT_RUN, GUI WSLg manual NOT_RUN, physical full pick/place and physical fault BLOCKED, rights/publication HOLD as previously recorded. Existing G04 physical V6 CI success only as scoped. Do not claim all T20/physical/L3 profiles complete. main merge is scoped code integration, not lifting publication/asset restrictions. Final merge SHA must be verified separately. 
