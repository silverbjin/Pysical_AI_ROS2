# Ch01~Ch14 WSL2 독자 환경 재현성 검수 명세 (W00 초안)

기준 1931cac92585fc155357880b584c72c76d67257c, Tree 0d67e7f2bb3e83632a840fec36e54895f0a8c912. 독자용 main 283856489ea6a65ad050c3c5ae20c1ed4ea42108 Tree 동일. 개발 main 023eb2a9542f72b99c58f4243d29d1cabf23b488은 실행 기준 제외. 독립 브랜치만 변경. 최신 main/독자 저장소 병합 금지.

목표: 실제 독자 명령의 신규 작업 디렉터리 설치·빌드·WSLg·기능 재현성. 새 기능/정책학습/Remote QA 확장 금지. 기존 성공 증거는 source/env/raw/scope/impact JOIN 뒤 범위 한정 재사용. R0 문서, R1 설치/빌드, R2 기능, R3 실제 WSL2/필요 GUI, R4 사용자 승인. 전체 원고 인수와 별도. FRESH_OS_NOT_RUN 유지.

|단계|대표 검수|최소 판정 계약(세부 기존 수치 JOIN 전 잠정)|
|---|---|---|
|W00|110개 가이드, 증거, 명령|목록 100%, 파일/명령 정합 100%, 증거/범위/실행 계획 명시|
|W01|실제 호스트|24.04/Jazzy/Harmonic, 실제 renderer·display·자원·ABI·DDS·권한·증거 회수 확인|
|W02|Ch01/02|설치·빌드 성공, 토픽/서비스/Action 결과, turtlesim WSLg 및 소유 종료|
|W03|Ch03~05|URDF/TF/JointState/RViz/Gazebo 실제 실행, 실제 관절 응답 기존 기준, 수동 조작 별도|
|W04|Ch06/07|MoveIt 계획+실제 궤적, RGB/Depth/Cloud/TF, gripper 기본 구성 요소; 7.7 full BLOCKED 유지|
|W05|Ch08/09|Viewer/물리 step/동결 PPO 추론, 기립·발 접촉, 8.7 성능 0/10 유지, 동적 슬립 미인수; Ch10 제외|
|W06|Ch11|격리 Gazebo, IMU/LiDAR/odom/TF/EKF/SLAM/RViz, 공식 Nav2 CLI PGM/YAML, 원본 서비스 FAIL 유지|
|W07|Ch12|동결 모델 Hash, obs48/정책 관절12, sim-time 50Hz 기존 계약, 명령 만료 및 안전 정지, 장기 보행 미인수|
|W08|Ch13|외부 94자산 hash/권리, basic navigate/find/finish, 이동·관측·상태·종료·실패판독, full 미인수|
|W09|Ch14|기존 CPU headless Owner 재사용(최종 영향 JOIN), GPU/GUI 요구는 가이드 계약 감사 후 결정, 공통 변경 회귀|
|W10|인수 준비|필수 실습 미해결 FAIL/BLOCKED/증거 누락 0, 원장/원본/배포 변경 명세, R4 승인 요청|

실행당 1200초 이하, 같은 호스트 직렬, 명령·스크립트·소스 SHA와 격리·소유 프로세스 회수. 권한 확장은 최소 승인 범위만. 전역 설정/재부팅/기존 배포판 삭제 금지. RTF 공통 gate 없음. 안전/만료/freshness 완화 금지. 외부 자산 재배포 HOLD. 기존 기준 실행 전 확정; 실패 뒤 완화 금지.

자원 계획(실측 전 잠정): W02~W09 단위별 1~3개 1200초 이하 세션 후보, 기존 증거 재사용 후 확정. 디스크/다운로드 바이트는 W01 df 및 lock/cache 확인 전 확정 불가. 유료 서비스/새 CI 실행 없음. PR207 sparse 수정의 두 경로 및 보고서가 이미 기준 SHA에 존재하므로 재적용하지 않는다. workflow 전체 blob 차이는 필요시 별도 영향 분석한다. 실제 검수 전 명령/기대값/종료/의존성/정량 계약을 matrix에 보완해야 한다.

## W00 scope freeze (2026-12-09)
실습별 계획은 BOOK_WSL2_LAB_MATRIX.json의 plan (110행) 및 W00_SCOPE_AND_RUNNER_ADMISSION_KO.md를 권위 계약으로 사용한다. W02 15 + W03~09 84 번호 실습, Ch10 HOLD8, 지원3. 과거 CI 26 root/25 recursive + 1 absent. 공통 변경 영향과 실행기 범위 분리 완료. R0 동적 경로/설치 의존성과 known guide corrections는 아직 미완료이며 W01 실제 Agent 정책 차단 상태에서 실행 금지. 새 성능 하한, 추가 학습, full pick, remote automation 확장 금지.

## R02 최종 인수 계약 (2026-12-09)
이 절은 앞선 역사적 scope freeze의 실행 범위 및 기존 판정을 보존하되 W10의 필수 인수 범위를 개정한다. Ch10 8행 제외는 역사적 실행 범위이며 최종 인수에는 적용하지 않는다. W07→W08→W09→W09-R01~R05→W10, 필수 장애는 선행 처리 가능. 동일 호스트 직렬 실행, 기존 성공 증거 재사용, 신규 학습·불필요 CI·유료 자원·자동화 확장 금지. Ch10 독립 개발 결과를 JOIN한다.

- W09-R01: Ch10 독립 복구 및 8행 JOIN
- W09-R02: 필수 의존성·동적 경로·최초 설치
- W09-R03: Ch07/Ch11 원고/정상 실습 경로 정합
- W09-R04: 공통 종료·복구·대표 수동 GUI
- W09-R05: 110행 통합 영향·증거 감사

### A01~A08 (R02 §11)
- A01: 필수 설치·빌드·실행 차단 결함 0; Ch10 8개 포함
- A02: 원고·코드·명령 불일치 0; 110행; 원고 전문 없으면 HOLD
- A03: 필수 R0~R3 증거 누락 0; source/env/scope/impact/digest JOIN
- A04: 실제 독자 명령 종료·복구·잔류 및 대표 다음 실습 성공
- A05: 교육용 FAIL과 기능 성공 명확히 분리; 필수 결함 사후 재분류 금지
- A06: 선택/미검수 명시; 필수 범위 축소는 사용자 승인 및 원고 변경
- A07: 승인된 신규/격리 OS부터 설치 및 대표 필수 실행·GUI; 기존 workspace와 구분
- A08: A01~A07 충족 후 R4 사용자 인수, 별도 배포 승인 전 main/독자 저장소 변경 금지

Gazebo 종료 RED는 실제 독자 종료/복구 및 후속 실습 PASS에 한하여 보존한다. PPO 성능 FAIL 보존. 공식 Nav2 CLI 저장 경로 채택; 원본 SaveMap FAIL 및 탐사 미검수 유지. R02 적용은 실행/인수 PASS가 아니다.
