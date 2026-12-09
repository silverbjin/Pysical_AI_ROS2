# W08 D08 실제 WSL2 원본 자산 종료 검수 및 venv 준비

고정 PIN e32391299dac032120ddf31e45ae29d2cbdc9e65, 독립 reader workspace. 사용자 범위 승인 receipt 계승. Asset job job_699c2cb77a4b 실제 42.94초 정상 종료. 원본 upstream 94개 고정 경로·bytes·SHA256을 실제 assets.json과 GitHub lock을 독립 대조하여 94/94 일치, raw exact 23, text LF→CRLF restored 71 (기존 locked size/hash 일치 조건), unique 94. 호스트 원본 manifest 3/3 재해시 일치. apt-simulation 로그 digest 별도 기록. 자산 재배포 권리 미확정 보존. 실제 파일 bytes는 기존 준비기의 disk reread witness 및 host receipt이며 별도 전체 binary 반출은 하지 않음.

21개 일반 독자 가이드 OS package 확인: mujoco ROS interface 1개 누락, 나머지 설치. apt simulation 신규1/업그레이드0/삭제0. sudo -n 불가, 로컬 사용자 인증이 필요하다. 정확한 package version 설치만 요청, sudoers/agent 정책 변경, root runtime, 전체 upgrade 금지. Nav2 기존 1.3.13은 실제 admission/readback 검수 전 유지.

격리 Python venv 준비 job job_3985940ad735 실행 중 마지막 확인. 로컬 및 호스트 Bash syntax, upload SHA256 대조. 기존 guide의 torch CPU/pip freeze/typeguard 명령 재사용, 기존 venv 덮어쓰기 없음. 종료 결과를 회수하고 신규 system dependency 설치를 확인한 뒤 ROSIDL/8-package build 및 설치 감사, 실제 Basic의 process/lock admission 후 1회 실행한다. 추가 사용자 승인 불필요하나 기존 sudo 인증은 사용자 로컬 수행. W09 original read path, PDF, Ch14 archive, GUI recovery, fresh OS gaps remain. 기존 실패 기록 및 기준 그대로. 신규 CI/제품 변경/유료 자원/main/reader 변경 없음.

다음: WAIT_W08_D08_VENV_TERMINAL_JOIN_AND_OWNER_MUJOCO_MSGS_INSTALL
