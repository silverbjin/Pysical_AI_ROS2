# Code 16-13 — 기술 부채 원장
| ID | 상태 / 우선순위 | 담당 역할 | 근거 | Exit criteria |
|---|---|---|---|---|
| D01 | DONE scoped | Ch15 fault | [F06/F01 최종](../Ch15/docs/reports/G09_FINAL_CLOSEOUT_KO.md) | Owner Mock F06/F01 PASS 보존, 재실행 불필요 |
| D02 | BLOCKED | Physical integration | [Ch15 native receipt](../Ch15/evidence/g04/t10_mission_green_receipt.json) | 실제 전체 pick/return/place 및 물리 fault 안전 증거, 별도 승인 |
| D03 | NOT_RUN | Owner/QA | [G07 receipt](evidence/g07_v2_receipt.json) | 실제 WSLg/PlotJuggler/Overlay 시각 검수 |
| D04 | DEFERRED_NON_MVP | Environment QA | [R05/R06](../Ch15/docs/reports/G09_R05_R06_WSL2_KO.md) | 별도 요구 시 범위 승인; 독립 clock/remote QA 확장 금지 |
| D05 | HOLD | 출판/권리 | [권리 원장](docs/ASSET_RELEASE_REGISTER_KO.md) | 명시적 라이선스 및 자산별 재배포 확인 |
| D06 | NOT_RUN | G09 release QA | [원장](docs/CH16_ACCEPTANCE_LEDGER.md) | 4 packages clean build, L3 owner receipt, 승인 전 병합 금지 |
| D07 | DONE scoped | Observability | [G07 RED](docs/reports/G07_V1_DISCOVERY_AND_DIGEST_RED_KO.md), [V2](evidence/g07_v2_receipt.json) | 실제 typed pixel/header 대조 및 정확한 owner 확인; 원인 UNKNOWN 유지 |
