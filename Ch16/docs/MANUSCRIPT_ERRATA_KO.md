# Ch16 원고 — 실제 구현 차이 및 범위
| 원고 코드 | 실제 실행 계약 |
|---|---|
| 16-1/2 | existing Ch15 include, auto_start=false, ReadyToTest와 robot READY 구분, typed exact UUID, no full physical success |
| 16-3 | 14열 CSV bounded queue, START/END (BEGIN 아님), exact typed MCAP parity, receive/source clock domains 별도 |
| 16-4 | attempts denominator, Wilson95, linear quantile, N/A, 실제 10회 Mock과 inherited offline/physics 분리 |
| 16-5/6 | primitive SDF 파생, 원본 hash, light1/.5/.1, noise1/10/100; 실제 센서만, full manipulation 아님 |
| 16-7 | isolated relay app-layer drop, seeded normal stress, no host netem, F01 별도 representative, inherited FMEA5 |
| 16-8/9 | verified README/Mock ICD/TF, physical separate diagram; native unknown 유지 |
| 16-10 | typed is_mock_completed helper; independent safety verifier 아님 |
| 16-11 | Unreleased, no tag before approval |
| 16-12 | copy Image + header, ≤5Hz, UNKNOWN/LAST RX/STALE, no fake bbox, no control; actual camera vs synthetic status fixture 분리 |
| 16-13 | TODO owner/exit criteria, physical full/F01 BLOCKED, GUI NOT_RUN, rights HOLD |
Q1~Q12 [해설](EXERCISE_GUIDE_KO.md); Q3/Q11/Q12 가상 사례와 실측 구분, Q8 ReadyToTest 출력 ≠ robot READY, Q10 no host netem. Ch15 final Owner 9/9 scoped, F06 earlier FAIL 및 F01 earlier CANCELED 유지. 원고 자체의 별도 편집/출판 확정은 사용자 검토 필요.
