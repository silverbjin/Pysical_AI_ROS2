# W08 D08 격리 venv 종료 독립 검수 및 OS 의존성 HOLD

고정 CI SHA e32391299dac032120ddf31e45ae29d2cbdc9e65, 동일 독립 WSL2 workspace 및 기존 사용자 범위 승인 계승. 실제 venv job job_3985940ad735 exit 0, 41.18초. pip check 및 Python 3.12.3 / MuJoCo 3.13.0 / Torch 2.9.0+cpu / ORT 1.31.1 import 성공. 고정 pip freeze 28/28 모두 설치, 별도 guide 요구 typeguard 4.4.4만 추가, 누락 없음. 원본 6개 파일의 manifest와 host 재해시 6/6 일치. 기존 환경 및 제품 코드는 수정하지 않음. 원본 자산 94/94 성공도 그대로 재사용. 두 background 준비 job 모두 종료되었으며 추가 실행 없음.

남은 OS package는 ros-jazzy-mujoco-ros2-control-msgs 1개. 실제 호스트 apt simulation 신규1/upgrade0/remove0 확인, sudo -n 불가. 기존 운영자가 WSL2 터미널에서 승인된 패키지 설치를 인증하고 실행 결과를 확인해야 한다. 전체 ROS/Nav2 upgrade, sudoers 변경, root runtime, 정책 우회 금지. 현재 Native Basic 미실행; 해당 설치 후 실제 ROSIDL 및 8-package build, install audit, process/lock boundary admission, 10개 Basic 기능+안전+종료 1회 검수로 진행한다. W09 원본/원고 및 GUI/fresh OS 공백은 유지. A01~A08 기준 변경 없음, main/reader 변경 없음, 신규 CI/유료 자원 없음.

다음: W08_D08_OWNER_MUJOCO_MSGS_INSTALL_AND_NATIVE_BUILD_ADMISSION
