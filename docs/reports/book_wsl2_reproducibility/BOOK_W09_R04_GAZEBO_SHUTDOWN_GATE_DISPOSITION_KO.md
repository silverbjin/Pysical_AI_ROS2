# 도서 WSL2 Gazebo 종료 Gate 조정 및 W09-R04 통합 검수

## 결정
사용자 조건부 지시에 따른 최종 검토. 도서 필수 실습의 기능 및 결과 확보 이후 발생한 Gazebo vendor 자체 종료 오류를 단독 합격 Gate에서 제외한다. 원본 exit/FAIL/RED/HOLD/NOT_RUN과 모든 기능 합격선은 보존한다. W07 실제 exit1을 0으로 변경하지 않는다. 제품 노드 종료 장애, 실습 중 crash, 결과 손실, 안전 실패, 잔류·복구 실패는 예외 대상 아님. 범위 한정 도서 검수 정책이며 Ch10 별도 인수 및 제품 안전 계약을 변경하지 않는다.

기존 A04: 실제 독자 명령 종료·복구·잔류 및 대표 다음 실습 성공

개정 A04: 실제 독자 명령의 필수 기능·결과 저장 완료, 안전한 종료 경계, 잔류·복구 및 대표 다음 실습 성공. 정상 실습 결과 확보 이후 Gazebo vendor 자체의 종료 오류/비정상 종료 코드/소유 범위 종료 신호 격상은 단독 필수 실패 Gate에서 제외하고 RED 진단으로 보존. 실행 중 crash, 필수 결과 손실, 제품 노드 종료 실패, 미확인 안전 경계, 잔류 및 다음 실습 차단은 계속 FAIL/HOLD.

## 증거 및 영향
W03 13행, W04 2행, W05 3행, W06 6행, W07 1행, 총25개 기존 RED 관련 행에 정책 링크 추가. 110개 행 전부 보존. R0~R4, current_status, criteria, scope 원문 동일. 이는 25개 자동 PASS가 아니다. W03/W05의 강제 신호 격상, W06 traceback, W04 원래 카메라 실패는 각각 원인 분리 필요. W07 실제 38/38 원본, 401/387 active, 50Hz, STOP ACK true, vendor exit139, ROS clean, graph0. OS residual 독립 검수 미완료. 각 원인 동일하다고 확정하지 않음.

## 재사용/통합 검수
1. Choose existing ordinary required Gazebo GUI lab and next ordinary lab from verified reader guide, record exact PIN and env; no simultaneous same host runs
2. Record pre-run existing PIDs/start-times and relevant ROS graph, own launch process/group, simulator partition and window baseline
3. Perform only required function witness; flush and validate mandatory outputs before normal stop
4. Capture raw server/launch/child exit, stop ACK if supported, owned PID/start-time and process group absence, relevant ROS graph and simulator window/transport residue; do not kill unrelated processes
5. Run representative next lab in ordinary reader conditions on same host without reboot/reinstall/global kill; verify startup, required function and bounded cleanup
6. Record function, vendor diagnostic, recovery and acceptance separately; if residual/next lab fails, investigate only causal gap
기존 증거 재사용을 우선하며 25행 전체 반복하지 않는다. CI에서 새로운 검수 명령을 검증하고 WSL2 실제 독자 실습을 필요한 범위만 직렬로 수행한다. 별도 지원된 SentinelX 실행 경로 확보 전 원격 실행 HOLD. A04 잔류·복구·다음 실습은 유지하며 미확인 상태는 HOLD. Gazebo upstream 결함 해결 자체는 선택 진단, 필수 기능 오류 또는 복구 실패 유발 시 원인 범위로 복귀.

## 남은 인수 범위
W07 H05 비종료 필수 증거 검토, 원고 12.3/종료 설명의 정합성(A02), goal 모델 환경 provenance/권리, 실제 active target mapping 및 보호 동작 범위, W09-R04 대표 복구. W10/R4 미승인, main/독자 저장소 변경 없음. 원고 전문 없으므로 원고 반영 완료로 주장하지 않음. 신규 CI/실행/학습/과금 없음.

권위 Receipt: BOOK_GAZEBO_SHUTDOWN_GATE_REVISION_RECEIPT.json.
