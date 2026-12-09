# W08 R07 설치 CI 인수 및 Level2 Basic CI 적격성 준비

R07 run 48239895377 / job 148084094162 / PIN 9a0248f126e6e88abfed74c1a05f660079a86629, 223초 SUCCESS. ZIP 88405 bytes / SHA256 90512cee94b0edaebfd25a004a4efd1f9c8625862cb38b1ef6e3c0fc29649e51, CRC/PIN/33개 내부 SHA 검증. 외부 자산94, BT exact deb5, 인터페이스1+실행8 build 및 prefix9/9, Python/rosdep exit0, 실제 BT API/mock/snapshot14/14, 설치 감사44/24/6/75 PASS. Linux container scope, 실제 WSL2/신규 OS/Level2 물리 미검수. 기존 R01~R06 실패 및 BT pin 변경 이전 freeze 보존.

다음 Basic CI는 R07의 설치 절차를 동일 고정 이미지의 새 컨테이너에서 재사용한 뒤 일반 13.8 guide의 residual/freeze/stage/basic/inspect 블록을 그대로 실행(증거 경로만 고유 경로로 변경). Level2 Basic 한 번, full/Level3/pick 실행 금지. 기존 10개 basic checks, 3개 요청/완료, recording/telemetry, 잔류/lock 및 boot ID, 실제 exit와 raw case를 보존. 새 러너는 CI admission 후보이며 WSL2 dispatch 미승인 상태. 사용자 승인과 현재 Agent 정책을 구분하며 denied external asset 읽기 우회 금지.

W09-R04: 기존 허용 workspace에서 W03 Gazebo/control 및 W04 camera/CV/detector 결과 5개를 읽기 전용 재조회했다. 과거 GUI 기능·vendor RED·잔류 없음과 후속 CV/detector 성공 재사용 근거. 현행 일반 독자 명령의 대표 연속 실습, 독립 PID/start-time, transport/window baseline 및 raw archive JOIN은 남음. 신규 실제 runtime 0, main/reader 변경 없음.
