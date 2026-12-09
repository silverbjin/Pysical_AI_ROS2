# G08 WSL2 동적 R01 실패와 후보 수정

실행 PIN `2a40d1565a40c86abd770d871922201f0c6dba76`, `job_924e8dcbd5a2`, rc1. 전체 SHA256SUMS 검증. Preview 1.428s active, diagonal 2, feedback_loss 취소, 17.966s 관측; mission/force NOT_RUN. 종료 ACK true, residual false, RED false. 실패 경로 graph_after 미생성 보존.

직전 독립 관측기에서 joint timestamp가 관측기 clock보다 2ms(17.900) 및 7ms(17.906) 앞선 실측 사례. 기존 controller는 음수 age를 즉시 feedback_loss로 분류한다. 제어기 판정 순간의 age는 원본에 없어 직접 원인 확정 불가. 후보: 20ms 이내 순서 역전 때 최근 causal 유효 sample만 재사용(100ms wall/sim 상한); 없으면 최대 50ms 새 명령 발행 금지; 큰 미래 시각, 실제 stale 및 invalid frame fail closed 유지. 시계 불연속 때 history 폐기. 관측 카운터 및 실패 age 진단 추가. 7ms 주입, 200ms 미래, 실제 무수신 ROS 회귀 검수. Gate 수치와 보행 프로파일 변경 없음. CI 성공 및 새 PIN 실제 검수 전 승격 금지.
