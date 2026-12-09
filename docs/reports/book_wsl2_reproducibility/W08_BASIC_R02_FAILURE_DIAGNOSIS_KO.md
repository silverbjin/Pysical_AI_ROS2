# W08 Basic R02 종료 검수 및 최소 진단 결정

- 실행: 48242271555 / 148091988778, 06:23:18 UTC 종료 failure. ZIP 17,056,083 bytes, SHA256 5fdeece272df0030168fe83b7303bbf478cfabb7014dd6dfc2febf0dfbbb5113, CRC PASS 및 내부 84/84 검증. 원본은 Actions artifact 16255830741 보존. 모델 및 전체 원본 재배포 없음.
- 설치 9/9, BT 14/14, 자산 94/94, pip/rosdep, source freeze 407 및 staging 통과. 실제 Level2 Basic만 Linux CI에서 실행. Owner WSL2 미실행.
- 최초 기록 오류 RR_calf:world:WAITING 금지 접촉. 이후 NAV_INPUT_TIMEOUT 및 action canceled(5). engine ERROR/exit1, 정상 종료 요청 false, 다른 10개 child 정상, 잔류 0, lock free, bag closed. launch exit0만으로 PASS 불가. Gazebo vendor 종료 예외 정책 적용 대상 아님.
- survey/경사로 접촉/초기 RGB-D 관측 성공; 최종 find 실패. 목표 최근접 XY 3.978mm 당시 yaw 0.233635rad. 최소 yaw 0.039613rad 당시 XY 22.734mm. release 이후 6420 저장 샘플 중 XY 15mm 이하 187개, XY와 yaw 0.06rad 동시 충족 0개. 연속시간 전체에 대한 증명은 아님. 최종 XY 오차 0.368646m. RPP collision warning 28회. 정확한 world geom은 미확정.
- 역사 v53 407 파일 대비 406 동일, BT 준비 스크립트만 변경. Nav2 1.3.13→1.3.14 RPP/parameter handler/SimpleGoalChecker 동일 blob. 버전 원인 단정 금지. 역사 Level2 PASS는 당시 범위에서 보존. 전체 미션/Level3/임의 파라미터 튜닝 재시도 금지.
- 다음: 원본 저장 qpos로 해당 모델의 접촉 기하만 오프라인 재구성, 실제 접촉 순간의 완전 재현이라고 주장하지 않음. 기존 collision gate/물리/목표 허용오차 변경 없음. 확인된 원인이 없으면 W08 HOLD 유지. 독립 W09 준비 병행. SentinelX 현재 정책상 외부 파일 경로 및 task-specific 실행 경로 미승인 상태 유지; 우회하지 않음. W10 A01–A08 게이트 완화 없음.
