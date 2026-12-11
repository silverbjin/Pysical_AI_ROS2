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

## 동일 소스 취득만 하는 일반 개발자 명령 (R16 CI 검증 경로)

아래 명령은 개발 브랜치에서 작업하는 개발자용이다. 기존 R03 전체 build runner를 재실행하거나 시스템 패키지를 교체하지 않는다. BookQA/일반 독자 WSL2에서의 실제 다운로드와 overlay build는 아직 미실행이다. SentinelX 실행 정책을 변경하거나 우회하는 방법이 아니다. 작업 중인 다른 WSL 실습과 별도이며, 다음 단계는 기존 실제 회귀 계약을 유지한다.

~~~bash
(
  set -euo pipefail
  # 현재 폴더는 R16 개발 저장소의 루트. 기존 checkout은 수정하지 않는다.
  REPO="$(pwd)"
  PIN=baafe8571b7a7f527dac3fadc307f0e49d61244e
  WORK="$(mktemp -d "$HOME/ch06-source-r16.XXXXXX")"
  git -C "$REPO" show "$PIN:ci/ch06_r16_stage_upstream.py" > "$WORK/stage_upstream.py"
  git -C "$REPO" show "$PIN:ci/patches/moveit2-2.12.4-pr3996.patch" > "$WORK/candidate.patch"
  test "$(git hash-object "$WORK/stage_upstream.py")" = 8b63229fe733a84ae69c3236339c138932f969cd
  printf '%s  %s\n' '93b41864a24d0485d66854a20bd95d719a5ce780eca51f471a47532b65715585' "$WORK/candidate.patch" | sha256sum -c -
  curl --proto '=https' --proto-redir '=https' -fL --connect-timeout 15 --max-time 120 --retry 1 --retry-max-time 150 \
    'https://codeload.github.com/moveit/moveit2/tar.gz/1ade0e9dcf50dbbbc3a984b995c786cf12736235' \
    -o "$WORK/moveit2.tar.gz"
  python3 "$WORK/stage_upstream.py" --archive "$WORK/moveit2.tar.gz" --output "$WORK/source"
  test "$(git hash-object "$WORK/source/moveit_ros/move_group/src/move_group.cpp")" = 2389100756b420935a911a4b4764b196ec0a430f
  test "$(git hash-object "$WORK/source/moveit_ros/planning/trajectory_execution_manager/src/trajectory_execution_manager.cpp")" = 126469542aa546046e6e305b18b56213e91d69a8
  (cd "$WORK/source"; git init -q; git apply --check "$WORK/candidate.patch")
  printf 'CH06_SOURCE_ONLY_PASS=%s\n' "$WORK"
)
~~~

압축 SHA는 CI 관측값과 비교 기록하되 압축 컨테이너 bytes가 변경되었을 때도 공식 두 package tree exact 및 두 blob/patch 검증이 필수다. 위 명령은 source-only이며 patch 적용, colcon build, 제품 종료 또는 물리 실행 결과를 주장하지 않는다. 실제 source stage 실패 시 원본 로그와 실패 RC만 보존하며 새 payload로 반복하거나 보안 검사를 완화하지 않는다.
