# W07 R02 재개 증거 감사 및 실행 admission (2026-12-09 KST)

## 판정
W07 정적 부분 감사. 실제 설치·실행·GUI NOT_RUN. 원격 기준 71010265a3b809b1105f4717fff0a1bace5be8c2, tree 9206c4c924cb4bf8f0df9c35f99b64328705d139; HEAD 동일. 기존 110행과 W06 R03, 15건 실제 실행·신규 CI 0 보존. SentinelX 대상 DESKTOP-4B51LPI last disconnect 2026-12-08T22:32:12.665049Z, state query agent_offline. 현재 active job/lock/timeout/allowlist 확인 불가; no dispatch. 기존 안전한 allowlist 재사용, 기존 환경/전역 설정 변경 금지.

## Ch10 독립 개발 연결
cf61864e4e3e003f4a02e0b0de4940354642113d: G00_PARTIAL_SOURCE_AUDIT_COMPLETE_HOLD_XACRO_EXPANSION; 실제 Xacro/원본 IK 재현 대기. 8개 HOLD 유지, 변경은 독립 브랜치 문서 4개. 소스 재구성에서 268.821mm 오차, 실제 URDF 확장 및 독립 FK 미실행. 중복 개발/병합 없음. Ch12는 별도 RL 패키지, Ch11 overlay 사용.

## W07 8개 가이드 및 기존 증거 재조회
|절|기존 근거|남은 실제 gap|
|---|---|---|
|12.1|가이드 30/45 obs, 12 action, .01s|격리 설치·실제 viewer·reset/close|
|12.2|MuJoCo 3.3.7 고정, 31 obs, .02s/50Hz|headless/position vs torque, 실제 Ctrl+C130|
|12.3|CI 43151284864 chapter tree 동일, raw 미회수|48 obs, reward·termination/truncation/reset 집중 검수|
|12.4|result blob 확인 64 transitions, delta .2268910259, success 0|manifest/checkpoint hash·replay JOIN; 신규 학습 금지|
|12.5|가이드 목표/heading 및 wheel viewer|목표 의미·연속성·실제 viewer/패키지 gap|
|12.6|기존 109 tests, 24 combinations/12000 steps, 0% proficiency; summary|16/32 ray, seed·충돌/낙상 계약, 원본 JOIN|
|12.7|summary delay2 step 1/2 0, step3 0.1; historical robust CLI 256 transitions|seed/nominal/force 제거 증거 JOIN, 신규 학습/benchmark 확장 없음|
|12.8|MuJoCo401, Gazebo334 active, both 50 sim Hz, 48 obs, historical joint_name_counts 12/13; pause true/false|정책 12관절 이름과 raw 13관절 구분, dry_run/hold/expiry/foreign pub, model hash 및 GUI, 실제 설치/ABI|

가이드 8개 blob은 기존 matrix와 동일. pyproject 0.8.0, mujoco==3.3.7, gymnasium==1.2.1, test pytest==8.4.2, train SB3==2.7.1; ROS extra numpy==1.26.4. ros_env.sh Ch11/Ch12 install overlay 선택, Python site + source; 실제 installed prefix와 import 증거 필요. 12.8 학습 생성 명령의 정상 독자 경로와 검수용 동결 모델 재사용은 구별한다. 동결 번들 위치/manifest/hash/권리 및 실제 artifact 원본 미확정; 무조건 새 학습으로 대체 금지. 실행기 미배포.

## W09-R03 선행 부분 처리
Ch11 §11.7 정상 수동 저장 안내가 미검수 래퍼를 먼저 호출하던 순서를 검증된 공식 Nav2 CLI로 통일. W06 R01 receipt b826ca3dd2374cee1d434607ab63687665163e94: rc0 저장, 68×68/1705 known cells, PGM4637 bytes, explorer=false. 서비스 FAIL255 및 탐사/자동 저장, Gazebo 종료 RED 보존. 실제 독자 명령 경로 재확인/원고 전문 JOIN 대기. 기존 정상 지도 실행 불필요 반복 금지.

## 다음
W07_NATIVE_PACKAGE_AND_VIEWER_GAP 유지. 호스트 복구 후 read-only 권한/lock/timeout 확인, 동결 번들 및 기존 runner 계약 JOIN, 최소 검수기 검증 후 직렬 실제 실행. R02 A01~A08 계약 적용, 기술 gate 충족 전 인수 요청 금지. main/독자 저장소 미변경. 신규 CI, 학습, 유료 자원, 원격 실행 0. 본 보고서는 정적 감사이며 실행 Receipt를 생성하지 않는다.

## 후속 정적 감사 — 모델 바이너리 회수 경계
12.4 goal manifest(2befe7bd7a8322e7ef31f1af5b548c74323e4ee9, v0.5.0, goal-polar-sincos-v1-48)와 12.8 locomotion manifest(7779d717451bfd84512d94b0a4e8e01188a4f3c0, v0.8.0, locomotion-v1-48, obs48/action12, NumPy1.26.4)를 실제 조회했다. 12.8 기존 2048-transition 번들은 seed42/n_steps128/eval_every512/eval_episodes2이며 현재 가이드의 n_steps64/eval_every1024/eval_episodes1과 다른 실행이다. 두 task를 서로 대체하지 않는다. 12.4 final_model.zip, 12.8 final_model.zip 및 best_model/best_model.zip 직접 조회는 모두 HTTP404. Ch12/.gitignore(6dc92b66e364fa09d6a69d933db3f9ca2ca31374)의 runs/ 및 evidence ZIP 제외 규칙 확인. Owner 원본 삭제를 의미하지 않는다. 기존 허용 경로에서 원래 모델 파일과 manifest를 회수하고 SHA256, 출처/권리, 실제 schema, 환경 호환 및 원본 실행 JOIN 확인 전 policy 로드 금지. LICENSE 및 Ch12/LICENSE 조회 404로 권리 미확정(라이선스 부재 단정 아님). 무조건 재학습, 새 모델을 역사적 증거로 혼용, 강제 git add, 접근 정책 우회 금지. 모델 회수 전 12.8 활성 추론 검수 HOLD, 12.1~3/5~7의 독립 실제 검수는 호스트 연결 후 별도 진행 가능. 기존 결과의 기능 범위 보존. 새 실행 0, 새 CI 0.
