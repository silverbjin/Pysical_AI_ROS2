# R16 Ch06 공식 원본 취득 경로 — 검수 후보, 실행 승인 아님

R13 R03 Linux CI (48559876224)의 두 패키지 패치 성공 증거를 유지한다. R14 WSL2는 공식 Git fetch 타임아웃으로 컴파일 전 실패했다. 기존 전체 CI 재실행, 시스템 APT 변경, WSL2 실행 허용 정책 변경은 하지 않는다.

## 공식 취득 후보

- upstream commit: https://github.com/moveit/moveit2/commit/1ade0e9dcf50dbbbc3a984b995c786cf12736235
- official archive: https://codeload.github.com/moveit/moveit2/tar.gz/1ade0e9dcf50dbbbc3a984b995c786cf12736235
- Git tree move_group: 9ae303f54748e0bfad722b1a540c06b60b4a50cf (49 files)
- Git tree planning: 78e1ce3f1552e0f183d11e9233cbc1dd3992c72f (140 files)
- 두 트리 값과 파일 수는 공식 Git Trees API에서 독립 조회했다. tar.gz 자체의 압축 SHA는 provenance 기록용이며 두 트리 검증을 대체하지 않는다.
- 원격 Git clone 대신 공식 HTTPS archive를 정상적인 독자 환경에서 취득하거나, 독자가 적법하게 취득한 동일 원본을 명시 입력한다. SentinelX 정책 우회 전송이나 비인가 실행 금지.
- 현재 컨테이너의 codeload DNS 오류로 원본 수신은 미확인. 전용 source-only Actions가 실제 다운로드, 두 트리, 두 수정 대상 blob 및 git apply --check만 확인하도록 구성했다. 결과 확보 전 실행 스크립트 배포/실제 PASS 주장 금지.

## 검수 범위
원본/트리/patch 적용 가능성만 확인한다. R03 CI로 검증된 독립 두 패키지 overlay 빌드 계약과 패키지 버전, 실제 executable/library maps 확인 및 WSL2 motion/GUI/종료 회귀는 그대로 유지한다. 미승인 archive나 대체 코드 사용 금지. R14 실패, 기존 move_group SIGSEGV 및 Gazebo vendor RED 보존. 일반 독자에게 패치 설치를 필수화하거나 시스템 MoveIt 패키지를 교체하지 않는다.

## R16 source-only CI 종료 (2026-12-11)
Run 48681389343, job 149632865588, source baafe8571b7a7f527dac3fadc307f0e49d61244e, conclusion success. 공식 tar.gz 실제 약 7.7MiB, SHA256 05ef2aab39a163a455741e98b2c619d44d007d13e687450ce45e95390cd885fa. 두 패키지 49+140 files/tree exact, 두 blob exact, patch SHA256 및 git apply --check PASS. Artifact 16471921840 (1092 bytes), API digest sha256:6509329fcea0c69d15a01e4f637b192e0afb8e20b780822dcc89d811f062f504, job raw log independently reaccessed; archive bytes not independently rehashed. Source-only scope. Reader WSL2 network/overlay/physical regression still HOLD. No further duplicate source CI needed.
