# 16.2 — Metric/KPI/Replay
목표: typed MCAP/CSV parity, attempts 분모, offline CPU/joint 분석과 replay clock 단일/control0. PlotJuggler GUI는 Owner.
전제: Ubuntu24.04/Jazzy; 읽기 전용 증거 분석은 Python3 및 repository checkout만 필요. [README](../README.md) 참조. 실제 실행은 격리된 새 workspace/domain; G09 원샷 인수 전 host release 실행으로 주장하지 않는다.
근거 PIN 87b7e126afe44c758fe9d54dc3a25638c5190524 (G02/G03; G08 자료는 이 PIN 이후 문서 커밋에 추가).
[검수 자료](reports/G03_KPI_ANALYSIS_REPORT_KO.md), [인수 원장](CH16_ACCEPTANCE_LEDGER.md), [연습문제 Q1,Q7,Q11](EXERCISE_GUIDE_KO.md).
실행 방법: [검증된 CI 스크립트](../scripts/g03_ci.sh)는 /repo read-only 및 /evidence 새 마운트가 있는 CI 전용이다. 그대로 호스트에 실행하지 않는다. 실행 환경과 명령은 해당 workflow 및 보고서에서 확인한다. 신규 실행이 필요하면 G09 진입점 사용; 이전 합격은 재사용한다.
기대 관측: typed MCAP/CSV parity, attempts 분모, offline CPU/joint 분석과 replay clock 단일/control0. PlotJuggler GUI는 Owner.
실패 시: 최초 실패 경계, 원본 receipt, SHA/Run ID를 보존하고 범위를 구분한다. 안전 제한 임의 완화/호스트 변경/전역 kill 금지.
정리: 실행한 경우 소유 프로세스 및 독립 graph 종료 확인, 새 evidence dir 유지; 읽기 전용 분석은 실행 없음.
제출물: 근거 경로, profile, SHA, 정상/실패/N/A, 결과 보고서, Q1,Q7,Q11 답안. 미검증 GUI/실물·권리 HOLD. 

## G09 검수 후보 실제 실행 진입점
[Owner 원샷 가이드](OWNER_ACCEPTANCE_GUIDE_KO.md)의 다운로드·PIN·SHA256 확인 후 해당 BOOT와 환경변수를 사용한다. 기능 PIN 20683938537bcc6c2a5bfb2a5bcdae5c1e4d8b8d. 아래 실행은 기존 합격 검수를 반복할 필요가 없는 경우 실행하지 않는다. 사용자 로컬 실습 시 새 evidence/run을 사용한다.
```bash
bash "$BOOT" --check mock --headless
# 분석만 추가 수행 시, mock의 실제 evidence dir/runs 절대경로 사용
bash "$BOOT" --check metrics --input "/absolute/mock_evidence/runs"
bash "$BOOT" --check report --input "/absolute/mock_evidence/runs"
```
V4 실제 mock의 동일 Run 분석은 자동 수행됨; 별도 metrics/report --input은 실제 Owner 추가 경로(부모 runs 폴더에 instrumented run 하나), CI standalone 미실행. 기존 G03 표준10회 CSV 및 CPU/MuJoCo 데이터는 기존 결과 분석만.
