# 문제 해결 및 원고 실행 범위 정오표
| 증상 / 원고 표현 | 확인할 실제 근거 | 해결/보류 |
|---|---|---|
| 빌드 성공인데 test 0 | G01 discovery RED | overlay --base-paths와 등록 테스트 수 확인 |
| Logger shutdown 실패 | G02 V1 wrapper exit -15 | 직접 설치 executable, flush/graph 확인 |
| relay payload/order mismatch | G05 V1 off-spec RED | 원인 UNKNOWN; V2 독립 history와 명세 matrix, 원본 RED 보존 |
| 200ms delay인데 안전 차단 | S04 source age 325.148ms | callback 지연과 freshness 구분; 안전 한계 변경 금지 |
| Gazebo 검은 화면 | renderer/asset/WSLg | 로그와 GZ_SIM_RESOURCE_PATH 점검, 소프트웨어 renderer는 headless CI 범위 |
| TF extrapolation | stamp/use_sim_time/clock publisher/epoch | [TF 경계](TF_TREE_KO.md), 절대 clock 오차 gate 및 host 변경 금지 |
| 인식률 저하 | 실제 RGB/GT/모델 | Ch14 fixed scene 및 G04 HSV는 일반화 보증 아님 |
| 원고 BEGIN / END 표현 | Ch15 실제 이벤트 START / END | START 기준 분석 |
| 원고 전체 물리 미션 | Mock completed != physical success | physical full / F01 BLOCKED |
| PlotJuggler 및 데모 GUI | G03 numeric CSV PASS | 실제 GUI Owner NOT_RUN |
| 실행 SHA / SHA256 | immutable PIN 및 원장 | 최종 릴리스/원샷 G09 전 HOLD |
| 라이선스/외부 데이터 | [권리 원장](ASSET_RELEASE_REGISTER_KO.md) | 권리 확정 전 재배포 금지 |

[실패 보고서 G01](reports/G01_V1_TEST_DISCOVERY_RED_KO.md), [G02](reports/G02_V1_LOGGER_SHUTDOWN_RED_KO.md), [G05](reports/G05_V1_RELAY_RED_KO.md)에서 원인 후보·수정·반증을 비교합니다. 원고의 예시 Sphinx 명령은 선택 활동이며 필수 런타임 의존성이 아닙니다.
