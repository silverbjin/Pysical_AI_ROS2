# W08 격리 SE(2) 원인 분리 검수 후보
- 기준 e56d51ca2343824f47426418fb5db22256984aa2; 기존 run_r2_probe.py의 service_call 및 기존 platform_adapter, ingress, command_gateway, 원본 R07 설치 절차·고정 CI 이미지 재사용.
- 실제 실패 궤적은 R02 원본으로 보존. 회전 중 병진의 원인을 Nav2/평활기/안전 gateway/보행 정책과 물리의 경계로 분리한다.
- 1차: 설치된 velocity_smoother 실제 lifecycle, Level2 파라미터 직접 조회, synthetic clock domain136, zero/-0.1/zero/+0.1/zero yaw 입력에 vx 생성 여부. 물리와 Nav2 controller 제외.
- 2차: free scene actual MuJoCo, 원래 안전 경계와 정책, domain135, 회전 전용 -0.1/+0.1 각 3 sim s, 실제 정착 경계·정상 종료, raw/safe/odom/engine 기록. 추가 0.25m 관측 중단 한도는 진단 한정이며 제품 gate 변경 아님. RPP/smoother 제외. Level2 pick scene 동일성이나 정책/접촉의 독립 인과 확정 아님.
- 신규 CI 실행 적격성 및 원본 receipt 검수 전 제품 수정·반복 미션·Owner 배포 금지. R07 재설치는 ephemeral CI의 실행 전제만 확보한다.
- SentinelX Owner offline (2026-12-09 17:00:57 KST), jobs 0. W10 최종 준비 이전에 실제 WSL2 검수 필요. Agent 연결 복구·정책 허용·CI 통과 조건 유지. W09 필수 공백 병행.
