# W08 D08 사용자 범위 승인 및 실제 WSL2 사전 적격성

사용자가 W08/W09/W10 필수 검수에 대한 범위 한정 승인을 명시하였다. 승인 내용은 JSON receipt에 보존한다. 기존 보안 정책, D01~D09와 A01~A08, main 병합 금지 및 0원 정책 유지. 승인과 기술적 실행 권한을 구분한다.

## 실행 경로의 실제 증명
SentinelX 공식 help operations/access/security에 따라 기존 upload_file, allowlisted WSL bash 및 sha256sum 사용. W08 고유 사전 점검 및 독립 source checkout은 실제 통과. script_run 활성화, allowlist 확장, W07 거절 payload 재실행 없음. 3개 실행 스크립트에 대해 로컬 bash -n, upload digest 및 호스트 SHA256, 호스트 bash -n 확인. 실제 Ubuntu24.04 WSL2 UID1000, ROS Jazzy, DISPLAY/WAYLAND_DISPLAY 설정, /mnt/wslg 존재. 저장공간 8% 사용. GUI 시각 확인 및 전체 process/lock isolation 증명은 아직 아님.

## 의존성 및 소스
RPP 1.3.13 설치, CI 1.3.14와 다름. 기존 기준 유지, 실제 readback 우선. mujoco-ros2-control-msgs 미설치, candidate 0.1.4-1noble.20261105.061605. 단일 패키지 apt simulation rc0 (new1/upgrade0/remove0). sudo -n true 불가; sudo 인증을 우회하지 않는다. 추가 전체 guide package inventory가 asset job에 포함됨. git ls-remote 개발 브랜치 성공.

Source checkout job job_ad0503c914e4 terminal success 4.26s, pinned CI SHA e32391299dac032120ddf31e45ae29d2cbdc9e65, clean sparse workspace /home/jinho/book-w08-e32391299dac.wixZIK. 기존 Basic verifier/asset preparer/guide blob witness. 기존 환경 미변경. 새 asset 준비 job job_699c2cb77a4b, 540s, 마지막 조회 running; 종료 JOIN 필수, 재실행 금지. 실제 미션 NOT_RUN.

## W09/W10
Ch10 원본 접근 경로는 기존 허용 file_ops read root 밖이며 공식 operator path permission 또는 원본 제공 필요. Ch14 원본 아카이브는 대화/Library 검색에서 정확히 확보 못함. 원고 PDF 미확보, GUI recovery 및 isolated OS NOT_RUN. W10 HOLD. 신규 CI, 제품 수정, 유료 자원, main/reader 변경 없음.

다음: WAIT_W08_D08_ASSET_PREPARATION_TERMINAL_JOIN_AND_OWNER_SUDO_DEPENDENCY
