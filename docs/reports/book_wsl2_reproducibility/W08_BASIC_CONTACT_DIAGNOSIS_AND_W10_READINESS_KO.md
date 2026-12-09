# W08 접촉 기하 진단 및 W10 인수 준비 상태 (2026-12-09 KST)

## 신규 근거
- R02 48242271555 원본 84/84 SHA 검증 및 물리 FAIL 보존. R07 설치 PASS, Ch06/07 reader dependency CI PASS 재사용.
- 48249955053 오프라인 진단 SUCCESS. ZIP 10,850 bytes, SHA256 83ea27a753b960e1496bacc91bd5a326471e6523a9d5140801a27681070b2c67, CRC 정상. 407 소스/94 자산 해시, 1175 원본 자세. 마지막 sim 95.55s, RR_calf geom77 / reuse_table_leg_1 geom8, contact distance +0.948067mm. 양수 거리이므로 침투 깊이 아님; 원본 충돌 단계 및 actuator PD 정확 재현 아님. 모델 원본 재배포 없음.
- 새 mission 실행 없음, controller/safety/geometry 수치 변경 없음. 다음은 위치-방향 수렴 실패와 경로/footprint/실제 제어 응답 인과성 검토. 확인된 원인에 대한 최소 수정과 CI admission이 없는 한 동일 미션 반복 금지. 정확한 원인 미입증이면 HOLD 유지.

## 최종 준비
- 기존 110행/기준 보존, Ch13/13.8 행에 R1 CI 범위 PASS, R2 실제 Linux FAIL, R3/R4 NOT_RUN 명시. 110행 상태 인덱스는 완전한 증거 JOIN이 아님.
- A01~A07 미충족, A08 NOT_RUN. A04 사후 Gazebo vendor RED 예외는 실행 중 기능 FAIL에 적용하지 않는다.
- W09-R01~R05 및 Ch14 원본/원고/신규 OS/GUI/권리 차단 상태는 W10_PRELIMINARY_READINESS_RECEIPT.json 참조.
- SentinelX 연결 정상이나 실제 allowlist 외부 경로와 task-specific 실행 경로 제한 유지. 재승인 요청이 아니라 지원 경로 적용 필요. 우회 금지. 원고 proof PDF 파일 내용 필요. main/독자 저장소/배포 변경 없음. 사용자 인수 아님.

## 재개
W08_BASIC_CAUSAL_REPAIR_REVIEW_AND_W09_REQUIRED_GAP_JOIN
