# Ch10 최종 기술 검수 — G08 종료 / L4 사용자 인수 대기

## 판정
G00~G08의 고정된 교육용 필수 범위 검수 완료. 전체 8개 절의 현행 기술 HOLD를 해소하되 기존 HOLD/FAIL/RED/NOT_RUN 이력을 보존한다. 최종 사용자 인수(L4)는 아직 미승인이다. main 병합, 독자 저장소 반영, Issue #123 종료는 수행하지 않는다.

- 최종 실제 실행 SHA: 68c74e51c61746637b93a4647ec186147fdb4b54
- 선행 증거 재사용 SHA: 2a40d1565a40c86abd770d871922201f0c6dba76 (변경 없는 단일 다리·CLI·3개 Viewer 및 관련 기구학 자산).
- 환경: 실제 Owner WSL2 Ubuntu 24.04, ROS 2 Jazzy, Gazebo Harmonic 8.15.0, WSLg GUI. 동일 호스트 직렬, 기존 Free SentinelX 권한 유지.
- 최종 실제 repair_foundation/dynamic/force: 91.82/92.55/98.04초, 합계 282.41초. 기존 검수 반복 제외. SHA256SUMS 및 개별 receipt/raw 해시 원장 기록.

## 정량 증거
| 항목 | 결과 | 범위 판정 |
|---|---|---|
| 원본 IK 목표 오차 | 268.821mm | 역사적 FAIL |
| 실제 XML 독립 FK/IK | 4064 유효/24 음성, 최대 2.55e-14m | CI PASS |
| 4 gait 수치 workspace | 3360 targets | CI PASS |
| feedback 개선 ROS fixture | 18 checks, 10104 joint commands | CI PASS |
| 단일 다리 | 0.39502rad excursion, 0.01905rad tracking, FK 5.50e-7m | 이전 Owner 동일 의존성 재사용 |
| 기립 | 10.03 sim s, tilt 0.429834°, XY drift 0.369mm, 네 발 접지 | 실제 PASS |
| 동적 preview | 4 diagonal exchanges, active 2.346s, min lift 25.02mm | 실제 PASS |
| 전진 / 회전 | 177.953mm / 0.454618rad | 실제 PASS |
| zero / expiry | 0.006107 / 0.008193m/s, STAND, 만료 후 command_fresh false | 실제 PASS |
| 10N 외란 | 0.200s, 0.691°, 16.15mm, 자세 중단 없음 | 실험 PASS |
| 50N 외란 | 0.200s, 37.839°, 358.04mm, posture abort | 실험 PASS / 복구 성공 아님 |
| native 50Hz/TF/서비스 | 12 checks, 정지 자세에서 4 gait 구성 적용 | 실제 범위 PASS |
| Viewer | 이전 실제 신규 창 3개 + CI callback | 범위 PASS |

## 외란 독립 검수
job_f790e9a15870 rc0, native wire 10N/50N 모델 Y방향, 200×1ms native step ACK, force clear 발행, 0.200sim s. 10N no abort; 50N pause request 24.814, ACK 관측 25.094 sim s (0.280s 차이), 최대 37.839°. 순간 정지/50N 견딤을 주장하지 않는다. 실제 force sensor 측정 아님. 두 세션 종료 ACK/RED 없음/잔류 0. Manifest SHA256 18e019426a7a9e2ed1239960ab4b80458169770d645975586fb88408c8455543, 모든 파일 실제 호스트 재검증 완료. Raw 22609/17626 lines 및 receipt/wire hashes 원장 보존.

## 피드백 순서 문제
실제 WSL2 50Hz 1회, 기립 6회, preview 0회, mission 5회, 외란 10/50N 각각 1회 causal fallback. 총 14회; 모든 해당 시험 범위 PASS. 직접 미래 sample 사용하지 않고 bounded causal fallback 또는 일시 발행 보류. 실제 순서 역전 mitigation의 검수 성공이며 원래 R01의 정확한 발생 조건을 유일 원인으로 확정한 것은 아니다.

## RED와 미검수 범위
원래 launch의 Gazebo vendor Ruby ESRCH exit -2를 RED 보존. 서버 종료 ACK, 상위 rc0 및 잔류 없음. repair_foundation/dynamic/force 모두 도메인 91~97 종료 그래프 및 관련 프로세스 0. 50N 자세 복구, 비트롯 동적 보행, 역방향, 50Hz 자체 동적 주행, 실제 하드웨어, 실제 수동 Viewer 모든 조작은 미검수/미주장. 독자용 실행 명령은 검수된 명시적 trot profile을 사용한다.

## 사용자 인수
절별 범위는 CH10_G07_LAB_EVIDENCE_MATRIX.json, SHA/receipt/원본 위치는 CH10_STAGE_STATE.json. 위 제한을 포함한 기술 범위 인수에 대한 별도 L4 승인이 필요하다.
