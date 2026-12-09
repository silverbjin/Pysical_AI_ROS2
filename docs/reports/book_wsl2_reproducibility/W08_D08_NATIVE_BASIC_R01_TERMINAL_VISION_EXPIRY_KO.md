# W08 D08 Native Basic R01 종료 독립 JOIN 및 Vision freshness 실패 분석

기준 HEAD 1f1238026e64fb8bd44abb77e69e3aadd12c8c65; 실행 PIN e32391299dac032120ddf31e45ae29d2cbdc9e65. 기존 Job job_f0f9e05d1aa6 RC1, 184.23초, 재실행 없음. 기존 Linux CI R02 48297834537 원본 ZIP 재회수 및 86/86 해시, CRC PASS. Native 원본은 독립 읽기 전용 감사기로 61/61, 58,516,384 bytes, 미등록 0, manifest SHA256 7c410eb12d16485d62582de32f6b10fc571f18084121686ef7c9c5b253d4c490 확인. 전체 native bytes 외부 회수는 하지 않았다. 동일 host에서 재해시한 증거와 외부 독립 archive 검증을 구분한다.

## 실제 판정
Basic FAIL (navigate 후 terminal 5 CANCELED, BT FAILURE), 경사로 통과·접촉 241.473 N, fresh find 미완료. 11/11 terminal controller 설정 readback 일치. engine COMPLETED, 잔류 0, lock free, 동일 boot, domain135 종료 빈 그래프, bag header/footer 일치, telemetry 오류 0. 마지막 약 1초 STOP 156 samples 모두 zero, 최대 XY 속도 0.01296 m/s, yaw rate 0.03299 rad/s, drift 2.10mm. 첫 fault 뒤 raw zero sample은 1.2944초 후: stop 전파 전체 안전 완료로 승격 금지. Basic 범위 외 pick_physics FAIL 유지.

## 실패 경계의 정량적 원인
VisionLease.valid의 기존 wall 최대 0.3s, sim 최대 0.3s. decision wall 534.900246934, sample capture wall 534.588981770, sim 37.242/37.220s. wall 311.265ms (11.265ms 초과), sim 22ms. 정상 fail-closed 판단. 37.220s frame render 대기 56.703ms, render 121.534ms, health validation 196.640ms. 후속 37.232s frame capture 534.735674162, render 종료 534.885852102, 마지막 receipt 534.919573056, health validation 534.921539552 (fault 뒤 21.293ms). 37.222/37.238s offer에 해당 renderer row 없음. 단일 원인 또는 메시지 유실로 해석 금지. later health native receipt 534.923483945와 processed 534.931831876는 후속 상태 스냅샷이며 fault 시 sample을 갱신한 동일 패킷임을 보증하지 않는다.

| 비교 | CI R02 전체 | Native 실패 국소 |
|---|---:|---:|
| render wall | p50 5.690, p95 8.452, max 15.424ms | 122.279 / 121.534 / 116.733ms |
| request→render | max 11.395ms | 56.703ms (37.220s) |
| capture→health | max 33.609ms | 196.640ms (37.220s) |
| 다음 frame health | 정상 terminal 4 | fault 이후 21.293ms |

정확한 capture 원본 wall time 및 safety 임계값을 유지한다. 렌더러 지연 및 최신 유효 RGBD+TF 검증 공백의 인과 경계는 증명. 렌더러 backend/CPU scheduling/worker contention의 기저 원인과 health relay 패킷별 지연은 아직 미분리. 전역 DDS QoS 변경, Gait Clock 변경, safety 300ms 완화, 단순 재실행 금지. 기존 camera isolation/latest mailbox 및 historical capture stage 시험을 우선 비교한 뒤 최소 단일 요인 진단으로 repair admission; 실제 stale/owner replacement/reorder 음성 회귀 필수.

W09 Ch10/14 raw, proof, 대표 GUI 복구, 격리 fresh OS 공백 유지. 신규 runtime/CI/제품 변경/유료 자원 없음. D08 기능 FAIL, D09 HOLD, W10 A01~A08 미완료. 다음: W08_D08_VISION_RENDERER_LATENCY_CAUSAL_REPAIR_AND_W09_REQUIRED_GAP_JOIN.
