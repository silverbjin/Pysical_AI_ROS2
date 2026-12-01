# 연습문제 Q1–Q12 — 해설·예시 답안·채점
각 문항 10점, 총120점. 모든 실제 측정값은 출처와 profile 명시; 가상 문제를 실측으로 보고하면 해당 근거 점수 0점.

## Q1. KPI 정의 (Level 1, 16.2)
요구: 표16-1에서 3개, 분자/분모 또는 측정 구간 및 단위, 정상/고장 구분.
답안: 정상 성공률=유효 정상 COMPLETED/시작 정상 시도×100%; 인프라 실패·미실행 별도 집계. 미션 시간=같은 observer monotonic START→END 초; P95는 유효 표본 분위수. 고장 처리 합격률=기대 안전 종료 및 독립 계약 충족/유효 고장 시도×100%. ABORTED가 고장 처리에서 합격일 수 있다. [실제 G03](../evidence/g03/v1_receipt.json).
채점: KPI 3개 각2, 분모/단위2, 정상/고장 구분2.

## Q2. Cold/Hot Start (Level 1, 16.1)
요구: 차이와 ReadyToTest/READY.
답안: cold는 새로운 프로세스/도메인과 준비 확인, hot은 실행 중 세션 재사용으로 잔여 상태·epoch 점검 필요. ReadyToTest는 테스트 시작 허용 신호이며 로봇 readiness가 아니다. READY false/old epoch/안전 block이면 start 금지. [G01](reports/G01_COLD_START_REPORT_KO.md).
채점: cold/hot4, 신호 구분3, fail-closed3.

## Q3. 5 Whys (Level 2, 16.7)
요구: 가상 좁은 통로 충돌·AMCL 이상, 최소 3단계 및 증거/가설/미확정.
답안: [RCA](../portfolio/RCA_TEMPLATE_KO.md)의 가상 5단계. 접촉·명령, AMCL covariance/GT, Scan/TF/odom을 대조하고 원인 확정 전 UNKNOWN.
채점: 질문3, 증거3, 반증2, 가상 구분2.

## Q4. STAR (Level 2, 16.6)
요구: 실제 Ch15 사례 약300자, 실제 측정/가상 개선 구분.
답안: [STAR 예시](../portfolio/STAR_TEMPLATE_KO.md); F01 최종 ABORTED/7 clean은 실제 Mock, 물리 개선은 제안.
채점: STAR 4요소4, source/scope3, 측정과 제안 구분3.

## Q5. README (Level 3, 16.4)
요구: 필수 5개 목차와 내용.
답안: 범위·환경, 설치/실행(PIN), 아키텍처/ICD, 검수/증거, 문제 해결/권리(또는 별도 license). [실제 README](../README.md).
채점: 목차5, 내용5.

## Q6. V-Model (Level 2, 16.1)
요구: unit, integration, system validation 예시.
답안: unit은 safety 입력/조건, integration은 DDS READY/Action/arbiter, validation은 요구사항 대비 실제 프로파일 성공·한계 확인. Mock 통합은 실물 validation 아님.
채점: 정의3, 세 예시3, 요구사항 매핑2, 범위2.

## Q7. Metric Logger (Level 3, 16.2)
요구: typed MissionEvent/Status→CSV, run_id/mission_id/epoch/monotonic/state/UUID, 누락/중복/다른 mission, MCAP 대조.
답안: [metric_logger](../ros2_ws/src/ch16_metrics/ch16_metrics/metric_logger.py)와 [validate_g02](../python/validate_g02.py). callback에서 bounded queue, 단일 writer, 종료 flush/receipt; event key와 typed payload/order 대조, stale/foreign/overflow를 별도 판정. CSV가 MCAP을 대신하지 않는다.
채점: 타입/필드3, queue/flush2, 누락/중복/foreign2, 독립 대조3.

## Q8. launch_testing (Level 3, 16.1)
요구: 빈칸 A 및 출력 관측의 한계.
답안: A=ReadyToTest (launch_testing.actions). assertWaitFor 출력은 프로세스 로그이지 로봇 READY나 성공이 아니다. fresh IDLE+READY/epoch/안전 permit 후 Trigger, UUID terminal/END/zero/cleanup 독립 확인. [등록 테스트](../ros2_ws/src/ch16_validation/test/test_integration_mission.py).
채점: A2, 출력/READY 구분4, terminal/cleanup4.

## Q9. Overlay (Level 3, 16.5)
요구: Image/Status→cv_bridge→Overlay, header/QoS/freshness, bbox 금지.
답안: [노드](../ros2_ws/src/ch16_visualization/ch16_visualization/debug_visualizer.py) 및 [가이드](LAB_16_5_GUIDE_KO.md). Image BE/V/1→copy→상단 글자→원본 Header→BE/V/1; Status R/TL/10, 같은 id/epoch/profile/source, 무수신 UNKNOWN, 1s 초과 STALE, LAST RX 동기 아님. 5Hz 제한, control0.
채점: 흐름3, 헤더/QoS2, freshness3, no fake bbox/control2.

## Q10. Chaos Monkey (Level 4, 16.3)
요구: separate Run ID/seed/domain, READY와 승인된 전용 200ms relay, 관측/제한/cleanup; 심화 gravity 별도.
답안(설계): subprocess Popen(start_new_session=True), isolated graph 확인, READY 및 명시적인 fault admission, source node-only remap→relay 200ms/drop 지정 seed, 실제 receipt/age/latch/UUID, bounded wait 후 owned signal+graph 검사. 실행 예시는 [G05](../scripts/g05_ci.sh)와 [runner](../scripts/g05_single_runner.py); 실제 G05 S04는 relay-only이며 F01은 별도 active scan loss, 둘을 통합 시험으로 주장하지 않는다. gravity는 독립 파생 SDF, 원본 hash 및 gz sdf -k, 비교 및 cleanup; 심화 미실행. host netem 금지.
채점: 격리2, READY/허용2, 실제 계측2, bounded owned cleanup2, gravity/host 금지2.

## Q11. PlotJuggler (Level 4, 16.2)
요구: 가상 2초 IMU 진동 및 실제 정지 확인, 개선 전후 검수.
답안: command zero와 실제 velocity/odom/pose/IMU/접촉, 같은 clock domain 및 stamp/epoch 확인. 기구 진동·센서 noise·PID·마찰·지연 가설을 구분. dwell/overshoot/settling 기준을 보존하고 동일 초기조건 A/B, 실제 데이터와 가상/합성 신호를 별도 그래프. [G03 replay](reports/G03_KPI_ANALYSIS_REPORT_KO.md), [G04](../evidence/g04_receipt.json). 가상 2초는 실측 아님.
채점: 원인 후보2, 추가 관측3, A/B와 안전 기준3, 가상 구분2.

## Q12. Sim-to-Real (Level 5, 16.3/16.8)
요구: 가상 95%/40%, A4 반 페이지 로드맵.
답안: (가상 수치) 실패 조건을 분류하고 실제 시스템 식별 계획(마찰/질량/응답) 수립, 센서 noise 분포와 latency 측정 계획, 독립 domain randomization, 기존 safety layer/stop 검수. 반복 실험·confidence interval·holdout으로 일반화 평가, 실물은 별도 위험 평가 및 승인 후 단계적으로 접근. 이 도서는 실제 로봇 시험을 수행하지 않는다. [한계](../TODO_List.md).
채점: 4키워드4, 검수 단계3, 안전/가상 범위3.
