# RCA 및 5 Whys — 관측과 가설을 분리
양식: 최초 실패 경계 → 원본 증거 → 가능한 원인 → 반증할 시험 → 최소 변경 → 재검수 → 남은 UNKNOWN.
| 사례 | 최초 증거 | 원인과 반증 | 최종 범위 |
|---|---|---|---|
| F06 이전 Owner RED | 1 pick abort, 1 RETRY, readiness_or_safety_lost | 안전/준비 손실 관측; 시간 계통 자체가 원인이라는 직접 증거 없음. 동일 PIN의 새 Owner 결과 확인 | F06 actual Owner PASS, 3 picks/2 retries/ABORTED; [이력](../../Ch15/docs/reports/G09_R05_R06_WSL2_KO.md), [최종](../../Ch15/docs/reports/G09_FINAL_CLOSEOUT_KO.md). 이전 FAIL 유지 |
| F01 CANCELED | 인터페이스 빌드 중 exit130, 미션 NOT_RUN | 무출력 대기와 반복 apt/build가 원인 후보; live log/stage 표시 및 interrupt reap 시험. 미션 회귀 근거 없음 | 최종 F01 Owner PASS; [이력](../../Ch15/docs/CH15_ACCEPTANCE_LEDGER.md), [최종](../../Ch15/docs/reports/G09_FINAL_CLOSEOUT_KO.md) |
| F03 과거 Owner RED | CLOCK_DISCONTINUITY_CORRELATED | source/mission stamp 불연속 상관, OS origin UNKNOWN; F06 원인으로 전이 금지 | [실제 RED 분류](../../Ch15/evidence/g09/r04_owner_red_classification.json), 환경 QA 동결 |
| Ch16 G07 V1 | unknown DDS owner와 CDR digest mismatch | 정확한 owner 연속 관측, 의미 기반 Image digest, copy; V2에서 CDR 변동 확인, V1 세부 원인 UNKNOWN | [RED](../docs/reports/G07_V1_DISCOVERY_AND_DIGEST_RED_KO.md), [PASS](../evidence/g07_v2_receipt.json) |

## Q3 가상 충돌 5 Whys
1 왜 충돌했는가? 실제 충돌 접촉·속도·stop 로그를 확인한다. 제동 실패/잘못된 경로 가설, 미확정.
2 왜 경로가 잘못되었는가? AMCL pose/covariance와 GT, TF stamp를 비교한다. 위치 추정 이상 가설, 미확정.
3 왜 AMCL이 튀었는가? Scan/map 정합, 가림, 시간 차이 및 odom drift를 비교한다. 센서 이상/동기화 후보, 미확정.
4 왜 감지되지 않았는가? freshness/guard/arbiter 로그로 실제 차단 여부 확인. 안전 계약 미충족 가능성, 미확정.
5 왜 검수에서 놓쳤는가? 좁은 통로/위치 오차 negative fixture와 요구사항 추적표를 비교한다. 검수 범위 누락 후보, 미확정.
실제 충돌이나 AMCL 실험 결과로 발표하지 않는다. 가설마다 반증 가능한 로그/대조 실험을 설계하고 gate 완화 금지.
