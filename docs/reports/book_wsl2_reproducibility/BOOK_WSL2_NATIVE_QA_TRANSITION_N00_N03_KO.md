# N00~N03 GitHub 중심 WSL2 검수 계약 전환 (2026-12-09)

기준 e78f7a840e1955e2a404e49c016a8896f85e018c. Ch10 동일 호스트 실행기 및 실제 성공 원장, SAMSUNGAXI ec4ec5c62402deb352f45404038083e6ef3e1f69의 고정 SHA/실행 승인/독립 QA/종료 JOIN 계약을 감사하였다. Ch10 기존 upload 성공은 특정 실행기의 성공 이력이며 새 W07 요청 안전 승인 근거가 아니다. SAMSUNGAXI의 다른 호스트와 script_run 경로는 그대로 이식하지 않는다.

N01: 고정 source/asset digest, host, serial, unique run, effective timeout, exact scope approval 및 raw JOIN 데이터 계약. N02: 기존 Wheel/Replay/ROS/H05 후보 자산 레지스트리 작성. 실행기 신규 구현·배포 없음. 차단 요청 재전송 및 대체 경로 금지. N03: 정상1/부정14 데이터 정적 검수 15/15. 초기 검수 실패 후 실제 blob 직접 조회로 레지스트리 재구성, 재검수. 실제 원격 승인 또는 runtime 적격성 아님. script_run disabled, trusted fetch hosts empty, allowlist32, 일반 exec 최대600초. 과거 1200초 상한과 실제 유효 한도 구분. notifications running/orphaned0은 전체 프로세스 부재를 입증하지 않음.

기존 설치/GUI/33 기능/4 config/6 모델 동일성 유지. Wheel/replay 원본 결과 디렉터리 없음, 수동 요청 보류. N04 지원되는 경로 및 범위 확인 HOLD, N05 필수 증거 HOLD, N06 NOT_RUN. 110행 원장 파일 그대로 유지, A01~A08 변경 없음, 기존 Ch10 publication 및 RED 보존. 신규 원격 upload/exec/CI/학습/유료 자원 없음. main/reader 변경 없음. 기존 S03 안전 경계 유지.
