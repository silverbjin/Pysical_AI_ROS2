# 16.7 — RCA/KPT/기술 부채
목표: 실제 F06 RED→PASS와 F01 CANCELED→PASS 구분. 원인 UNKNOWN, 환경 QA 동결.
전제: Ubuntu24.04/Jazzy; 읽기 전용 증거 분석은 Python3 및 repository checkout만 필요. [README](../README.md) 참조. 실제 실행은 격리된 새 workspace/domain; G09 원샷 인수 전 host release 실행으로 주장하지 않는다.
근거 PIN 8316b1cae8a13a3f9483de036626772aae4fd3bf (G08; G08 자료는 이 PIN 이후 문서 커밋에 추가).
[검수 자료](../portfolio/RCA_TEMPLATE_KO.md), [인수 원장](CH16_ACCEPTANCE_LEDGER.md), [연습문제 Q3](EXERCISE_GUIDE_KO.md).
실습 방법: 템플릿을 복사하여 실제 source/scope를 매핑하고 [claim 원장](../portfolio/claims.json)을 확인한다. 기존 원본은 수정하지 않는다.
기대 관측: 실제 F06 RED→PASS와 F01 CANCELED→PASS 구분. 원인 UNKNOWN, 환경 QA 동결.
실패 시: 최초 실패 경계, 원본 receipt, SHA/Run ID를 보존하고 범위를 구분한다. 안전 제한 임의 완화/호스트 변경/전역 kill 금지.
정리: 실행한 경우 소유 프로세스 및 독립 graph 종료 확인, 새 evidence dir 유지; 읽기 전용 분석은 실행 없음.
제출물: 근거 경로, profile, SHA, 정상/실패/N/A, 결과 보고서, Q3 답안. 미검증 GUI/실물·권리 HOLD. 

## G09 검수 후보 실제 실행 진입점
[Owner 원샷 가이드](OWNER_ACCEPTANCE_GUIDE_KO.md)의 다운로드·PIN·SHA256 확인 후 해당 BOOT와 환경변수를 사용한다. 기능 PIN 20683938537bcc6c2a5bfb2a5bcdae5c1e4d8b8d. 아래 실행은 기존 합격 검수를 반복할 필요가 없는 경우 실행하지 않는다. 사용자 로컬 실습 시 새 evidence/run을 사용한다.
```bash
bash "$HOME/ch16-owner/sources/20683938537bcc6c2a5bfb2a5bcdae5c1e4d8b8d/Ch16/scripts/run_lab.sh" 16.7 --guide
bash "$BOOT" --check faults --reuse-evidence
```
검수 결과와 실제 archive 경로를 제출하고 scope/한계를 기재한다.
