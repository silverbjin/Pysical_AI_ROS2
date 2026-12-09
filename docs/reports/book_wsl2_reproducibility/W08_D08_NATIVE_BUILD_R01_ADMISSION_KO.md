# W08 D08 실제 독자 빌드 R01 실행 준비

사용자 패키지 설치 완료 회신 수신. 실제 설치 버전 및 FreeJointStateArray import는 runner 선행 확인으로 구성. 기존 SHA e32391299dac032120ddf31e45ae29d2cbdc9e65, 독립 workspace 및 원본 94/94와 venv 28/28+typeguard 검수 결과 재사용. 변경 없이 기존 guide의 ROSIDL 및 실행 8-package build와 기존 install audit 수행. 감사 코드의 literal 디렉터리 이름 조건을 유지하기 위해 독립 workspace 안에 기존 venv를 참조하는 guide-name symlink를 만들고 realpath 및 numpy 실제 import 경로 확인. 기존 venv 복제/재설치, 감사 코드 변경 없음. 새 build basename은 guide와 동일. 본 실행기 업로드 SHA256 및 host bash -n 확인; wrapper 자체의 독립 CI는 미실행, underlying commands는 기존 CI 검수 재사용. 실행 job_7d896fd60850, 600s, 종료 원본 대기. 사용자 설치 회신만으로 package PASS 승격 금지. 실제 미션 및 W09 GUI/원본/원고/fresh OS는 아직 미완료. 신규 제품 변경, CI, 유료 자원, main/reader 변경 없음.

다음: WAIT_W08_D08_NATIVE_BUILD_R01_TERMINAL_JOIN
