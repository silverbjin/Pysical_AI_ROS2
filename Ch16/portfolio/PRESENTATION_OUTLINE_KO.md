# STAR 기반 기술 발표 10장 구성
발표 자료는 학습자가 제작한다. 다음은 PPT 원고 구조이며 실제 로봇 영상 또는 실물 결과가 아니다. 각 정량 주장은 [claims.json](claims.json)의 source와 scope에 연결한다.

| 장 | STAR / 목적 | 슬라이드 핵심 / 증거 |
|---|---|---|
| 1 | S 문제 | 로봇 기능 성공과 검수 성공을 구분해야 하는 이유 |
| 2 | T 목표 | READY→실행→독립 증거→판정; [원장](../docs/CH16_ACCEPTANCE_LEDGER.md) |
| 3 | A 구조 | [Mock 그래프](../docs/system_architecture.mmd)와 [물리 그래프](../docs/physical_architecture.mmd) 분리 |
| 4 | A 미션 | Mock 정상 및 별도 FMEA, full_mission_success=false; [normal](claims.json) |
| 5 | R 정상 | 10/10 Mock 완료, 표준 실험만; [normal](../evidence/g03/v1_receipt.json) |
| 6 | R 고장 | 360 입력/338 전달/22 의도적 drop; [fault](../evidence/g05_v2_relay_receipt.json), 실제 watchdog latch, 이동 없음 |
| 7 | R KPI | 평균3.563882866s, P95 3.67993117975s; [normal](../evidence/g03/v1_receipt.json); 표본 10, 실물 일반화 금지 |
| 8 | A/R 실패 분석 | F06 RED→PASS, F01 CANCELED→PASS; [RCA](RCA_TEMPLATE_KO.md) |
| 9 | R trade-off | 실제 카메라 대조14/14, 미관측1개; [camera](../evidence/g07_v2_receipt.json). 기존 native 기본 주행 SUCCESS, 전체 물리 성공 false; [physical](../../Ch15/evidence/g04/t10_mission_green_receipt.json) |
| 10 | R 향후 | [기술 부채](../TODO_List.md), WSLg·권리·실물 한계, 안전망과 향후 검증 계획 |

발표 화면마다 실제 source SHA/Run ID/profile/범위, N/A를 표기한다. 증거가 없으면 UNKNOWN. 서로 다른 실험을 동일 미션처럼 편집하지 않는다.
