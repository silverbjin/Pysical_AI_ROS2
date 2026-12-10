# W10 R10 실제 이동·정지·복구 및 정오표 부분 완료
2026-12-10 KST. 사용자 승인 Gate 정책은 W10_R10_GATE_POLICY_ADJUSTMENT_RECEIPT.json에 고정했다. 실제 결과의 상세 수치와 SHA는 W10_R10_ACTUAL_MOTION_RECOVERY_AND_ERRATA_RECEIPT.json을 참조한다.

- Ch11 실제 459개 이동/정지 표본 확보. 영속도 및 명령 만료 후 물리 정지 상태 관측. 0.5초 내 실제 정지 또는 일반 안전 합격은 주장하지 않는다. 제품 RC0, IMU 소멸자 예외와 vendor -15, 엄격 RC1 보존.
- Ch11 IMU 협력 종료 수정 및 실제 DDS SIGINT/SIGTERM 각 3/3 성공. 전체 mapping_total 수정 후 재검수는 미완료.
- Ch11.5 분리 launch 실제 137×137 지도, known 1502, map→odom, 동일 boot Graph/Transport 잔류 없음, 다음 ROS 교육 데모 RC0. 엄격 RC1 vendor -15 보존. 분리 launch는 imu_processor 검증이 아니며 GUI 표시 품질 미검수.
- 별도 Ch12.1 동일 배포판 기존 학습 환경 1000 step, 낙상 0, RC0. Ch12 ROS ABI와 동일 boot 연속성의 증거 아님.
- Ch12.8 가이드 핵심 의존성/선택 이미지 진단 분리. 기존 차단 요청 미재시도. ABI 실측 HOLD.
- Ch08.4 목표/거리 출력과 finally close 수정, 합성 fixture만 검증. 실제 GUI 미검수.
- 독자용 BOOK_ERRATA_KO.md 및 README 연결. 신규 원고 집중 검토 5행, 누적 47/110, 잔여 63. 원본 PDF 재취득 안 됨.
- Ch10 별도 L4 승인 범위의 기존 증거 재사용, 런타임/QA 변경 없음. 오프호스트 원본 HOLD 유지. Ch13 D08 Basic 재사용, D07/D09 HOLD. Ch06/07 필수 잔여 확인 대상 유지.
- 모델 권리 미확정, 원본 회수 제한 유지. A01~A07 최종 승인 미충족, A08 미승인. main/reader 변경 없음. 신규 CI 0, 유료 자원 0.
- 활성 자체 Job 없음. 다음 재개: R10_CH11_INTEGRATED_IMU_AND_GUI_CH12_AUTHORIZED_ABI_CH06_CH07_REQUIRED_PROOF_JOIN.
