# W08 R01 — 독자 설치 CI 적격성 준비

2026-12-09 KST. 이전 PIN ba238de57dcfc574af9133a285017da3c06d5412. 개발 main 34df56bfec11897bdf667d519347f88450c2994b, 독자 main 084c967bffa01f4690fc0c78b39ff39f116a0441 확인. Matrix 110행(8e1bd3ff2ea6e7869071a1ff62e8443c75e18458), Registry ef5cb6db365b1583585f8d10b0a252c83ebbb466, 최신 branch CI 모두 종료. 이전 자산 94 CI 증거 유지.

## 추가 발견과 최소 수정
13.5/13.6 sparse checkout은 13.5 준비3에서 실행하는 새 Ch13/scripts/prepare_locked_upstream.py를 가져오지 않는다. 13.5에는 integrated_robot_vision/setup.py가 설치하는 Ch13/config/vision_assets.json도 빠져 있다. 두 경로를 포함. 13.8 전체 Ch13 sparse 범위는 Git tree 기준 27,444 blobs / 5,327,854,853 bytes이며 대부분 과거 원본 evidence. 기본 실행에 필요한 docs/dependencies/config/scripts/verification/src/두 준비기록 경로로 축소. 13.8 freeze/stage source 집합은 이 범위 내에 있으며 frozen runtime 및 lock 수정 없음. 문서 링크의 과거 원본은 원격에서 별도 확인. 기존 PASS나 R0-R4 전이 없음.

## CI 계약
공개 저장소의 표준 ubuntu-24.04 runner + 기존 고정 GHCR image를 사용. 13.8 guide sparse와 CI checkout 일치 검사, 실제 guide 설치 블록 추출(컨테이너 root apt privilege/noninteractive만 변경), 5 BT exact pin 가용성 선행 검사, 기존 준비 스크립트와 venv/8-package build/audit, 실제 prefix 및 rosdep. BT unprivileged extraction은 기존 5 deb 해시 및 imports로 별도 확인하므로 rosdep check에서 py_trees/py_trees_ros만 구분. 기타 의존성 미해결이면 FAIL. 실제 CI 설치를 WSL2/fresh OS 합격으로 해석하지 않는다. 외부 자산 및 모델 자체 artifact 업로드 금지. 신규 CI 성공 미확정.

## SentinelX 승인과 실제 상태
사용자가 R03 §5의 목적 한정 권한을 승인. host DESKTOP-4B51LPI online, agent 0.23.60, allowlist 32, script_run disabled, exec 최대600초, running/orphaned 0/0. file_ops 읽기/쓰기 경로는 SentinelX workspace/uploads와 Ch15 P0 evidence read만 허용; 외부 Ch13 경로는 아직 실제 적용 안 됨. 이전 N04 및 W07 safety denial 유지, 우회 없음. 별도 지원된 W08 admission 및 exact source/command CI 종료 후 실제 원격 실행. 이 단계에는 host 실행/설정 변경 없음.

## 재개
CI terminal run/attempt/PIN 및 raw artifact digest JOIN → 실패 시 최소 원인 분석/수정 → PASS 후 W08 별도 지원 실행 적격성 확인. W07·Ch10 및 A01~A08 기존 범위 유지. main/독자 저장소 변경 및 사용자 인수 없음. 신규 유료 자원 없음.
