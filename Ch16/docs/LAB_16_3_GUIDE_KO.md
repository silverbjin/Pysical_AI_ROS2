# 16.3 — 물리 센서/Stress
목표: 조명 relative intensity, IMU noise, S04 relay 및 별도 F01, seeded smoke; safety gate 그대로.
전제: Ubuntu24.04/Jazzy; 읽기 전용 증거 분석은 Python3 및 repository checkout만 필요. [README](../README.md) 참조. 실제 실행은 격리된 새 workspace/domain; G09 원샷 인수 전 host release 실행으로 주장하지 않는다.
근거 PIN 76d4a066ddca6b94f30e6dcf7f7505b2ae627471 (G04/G05; G08 자료는 이 PIN 이후 문서 커밋에 추가).
[검수 자료](reports/G05_FAULT_STRESS_REPORT_KO.md), [인수 원장](CH16_ACCEPTANCE_LEDGER.md), [연습문제 Q10,Q12](EXERCISE_GUIDE_KO.md).
실행 방법: [검증된 CI 스크립트](../scripts/g05_ci.sh)는 /repo read-only 및 /evidence 새 마운트가 있는 CI 전용이다. 그대로 호스트에 실행하지 않는다. 실행 환경과 명령은 해당 workflow 및 보고서에서 확인한다. 신규 실행이 필요하면 G09 진입점 사용; 이전 합격은 재사용한다.
기대 관측: 조명 relative intensity, IMU noise, S04 relay 및 별도 F01, seeded smoke; safety gate 그대로.
실패 시: 최초 실패 경계, 원본 receipt, SHA/Run ID를 보존하고 범위를 구분한다. 안전 제한 임의 완화/호스트 변경/전역 kill 금지.
정리: 실행한 경우 소유 프로세스 및 독립 graph 종료 확인, 새 evidence dir 유지; 읽기 전용 분석은 실행 없음.
제출물: 근거 경로, profile, SHA, 정상/실패/N/A, 결과 보고서, Q10,Q12 답안. 미검증 GUI/실물·권리 HOLD. 
