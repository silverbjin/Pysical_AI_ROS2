# Ch10 IK·URDF recovery development spec (G00 부분 감사, 실행 승인 전)
기준 71010265a3b809b1105f4717fff0a1bace5be8c2, 독립 branch feat/ch10-kinematics-gait-recovery. 기존 원장과 다른 장의 소스/증거 보존. 이 문서는 실제 Xacro 확장 전 초안이며 G00 최종 완료 선언이 아니다.
## G00 완료 계약
정식 xacro CLI 또는 xacro.process_file로 pinned source의 robot.urdf.xacro를 확장, XML 파싱해 4개 joint chain/limits/foot fixed origin을 추출, CH10_GEOMETRY_CONTRACT.json의 source-derived 값을 JOIN. 원본 IK 직접 import/실행 및 독립 FK로 Issue #123 witness/실패 재현. 입력 source SHA와 expanded URDF digest, 환경 및 결과 보존. Ch12 독립 자산 상세 확인 및 G05/G06 기준 확정 후 G01 admission. 현재 host offline, 계산 환경 ROS/xacro 미설치. 기존 원본 artifact 404.
## G01 설계 후보
URDF 그대로 보존. 런타임 설치 경로/소스 경로에서 동일 expanded Xacro를 기준으로 제원 로딩 또는 명시적인 정합 검증을 사용. 기존 solve(x,y,z,is_right_leg=False) API 유지 검토; q 결과는 URDF 명령 각, 실패 None(또는 진단 API에서 reason)으로 구분. 외부 호출자와 교육용 FK/visualization 함께 변경하고 숨은 clamp 금지.
- Hip unrotated origin 기준: lateral d=±0.05, hip roll 회전 전 z'=±sqrt(y²+z²-d²). qhip=atan2(z,y)-atan2(z',d) (2π equivalent 후보 포함).
- +Y 회전에서 -Z 링크의 x 성분은 -L*sin(theta). planar knee k=±acos((x²+z'²-L2²-L3²)/(2L2L3)), thigh t=atan2(-x,-z')-atan2(L3*sin(k),L2+L3*cos(k)).
- command qthigh=t-1.2, qcalf=k+2.4; 2π equivalent 각도 중 URDF limit 내 후보만 채택. 양쪽 roll/planar 분기 및 singular case를 처리하고 nominal reference 또는 마지막 유효 명령 기준 선택 연속성 검증. 식은 source-derived 설계 후보, 실제 G02 독립 FK로 입증 전 PASS 아님.
- finite / outside workspace / limits / singular 검증. numerical roundoff clamp만 허용 (도달불가 projection 금지). 12개 명령 atomic validation 후 발행, 실패 시 검증되지 않은 fallback 금지.
## Gate (L1 정량 기준은 사전 고정 제안, actual expansion 확인 후 최종 freeze)
- L0 xacro/XML/YAML/Python/package/entrypoint/guide and actual contract equality.
- L1 seed=20261209, 모든 4개 다리별 FK→IK→FK 유효 100개 이상 (400+), 각 제한의 경계 포함, 최대 위치오차 ≤0.001m, 실패/NaN/Inf/limit 위반/false success 0. 샘플 제외 사유와 전체 분모 공개; 빈 집합 실패. Issue original target 양측, zero, mirror, front/rear, reachable & unreachable, singular 별도. FK는 일반 XML origin/axis/position homogeneous chain으로 독립 구현; IK의 식을 복제하지 않음. 특이점에서는 각도 동일성 대신 FK/limits.
- G03: 4개 gait/duty/frequency 및 cycle wrap, swing/stance 끝점 (수치 오차 ≤1e-9m 후보), height, input immutability, transition continuity, target workspace. 실제 가이드 유지.
- G04: 12 Float64 commands, measured /joint_states only, single active command owner and TF authority, service semantics, cmd expiry/zero/invalid, sim clock dt/reset, parameter validation+application, safe shutdown. 50Hz teaching entrypoint preserved, share existing controller computation rather than duplicating.
- G05: single leg in safe isolated condition then measured-feedback smooth stand; actual joint/foot ground truth independent of command, stable stand 10 simulated sec, no fall. Actual thresholds for joint/foot tracking, roll/pitch/height/contact to be frozen before first run using model and historical Ch09 contract. No new PID/friction/torque tuning before geometry PASS.
- G06: stand, stationary trot, limited forward, yaw, zero/expiry stop; actual body displacement/yaw, contact/swing/stance, limit/safety; 10N/50N perturbation as analysis experiment per guide, no invented robustness pass. Quantitative scenario limits and force application duration pre-freeze. Not_run dynamic patterns explicit.
- G07: update 8 guide rows, command/code/evidence/limits, preserve teaching scope, distinguish dead reckoning from ground truth.
- G08: independent fixed-SHA WSL2 Jazzy/Harmonic WSLg install/build/run and receipts; reuse exact-environment G05/G06 if valid; no repeat passed scope. Row-by-row HOLD release only with evidence. L4 user acceptance separate, no main/reader repo update before approval.
## Operation
History-first, no paid resources, same host serial, local per run ≤1200s, no new Remote QA infrastructure, no global changes. Existing SentinelX permissions only. Preserve historical FAIL/HOLD/RED/NOT_RUN. Exit failure may be diagnostic RED only after clean functional/safety/owned process recovery, not for geometry or physical failure. Current state CH10_STAGE_STATE.json is authoritative for this recovery branch.

## CI-first 운영 개정 (2026-12-09)
사용자 지시에 따라 G00~G07의 검수 환경을 CI로 변경한다. G08만 SentinelX WSL2 WSLg 최종 일괄 검수; L4는 사용자 승인. 기존 G00 실물 Xacro 및 원본 IK 요구사항은 CI에서 충족할 수 있다. 상세 정책 CH10_CI_FIRST_EXECUTION_KO.md. 기존 HOLD/FAIL/NOT_RUN 유지.
