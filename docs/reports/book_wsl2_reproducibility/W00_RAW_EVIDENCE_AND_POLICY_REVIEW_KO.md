# W00 후속 교육용 감사 — 원본 CI 회수 및 명령 정합

기준 1931cac92585fc155357880b584c72c76d67257c. 27개 CI Artifact 목록 조회(기존 26+별도 종료 1), 2개 존재/25개 목록 없음. 두 ZIP 원본 다운로드, GitHub digest 및 CRC 모두 일치. 실제 재계산은 새 물리 실행이 아니다. 원본 보존을 위해 SentinelX 업로드 시도했으나 trusted_fetch_hosts 미설정으로 fetch_blocked; 원본은 현재 대화 작업 파일로 확보, Owner PC 보존 완료로 표시 금지. 만료일 2026-12-13(UTC metadata).

## PR head와 실제 checkout
Ch07 run 43473755483: API head 1a25fcfe25930ad935fc212d36938722f018e873, checkout bf0ea1219bc9a845fbe6763c1a9564c6da5693e7. Ch09 run 43477731785: API head 5aa46abfc7fd448ab1ade11aaad0f19992709270, checkout bc11adec6cf08671ca22c123ad6c475b84359029. 둘 다 pull_request event, 실제 checkout merge commit의 second parent가 API head이며 tree도 일치. SHA 차이를 런타임 drift로 오판하지 않음.

## Ch07 7.2 광학 좌표
ZIP 14062231150: SHA256 6705ccb4b102ceb210555edd99b54ab192a33ff364246857f34dd8fe7ca5b439, 25,831 bytes, 29 entries. OGRE2 실제 headless EGL / test-only target, shutdown owned groups. raw receipt의 cloud native X-forward에서 optical 좌표 (-y,-z,x) 변환 후 K 기반 기대점과 Euclidean 거리 재계산. 기록 70개 중 15개 표본 개별 보존, 전 15개 거리 일치(max delta 0); 저장 subset median 1.064818698mm, max 1.064899471mm; 원래 전체 median 1.064882353mm는 나머지 표본 미보존으로 독립 재계산하지 않음. 원본 camera xacro 및 ci world fixture 2 Blob 기준 Tree와 일치. 전체 depth/RGB photometric alignment, GUI, full grasp 미검수 보존.

## Ch09 9.8 기립 접촉
ZIP 14064470470: SHA256 e97f470ce931d4bf71eb63f9261db06b57c4b5c64c5acd9bd67d90ef678a979c, 1,668,328 bytes, 29 entries. raw 19,551,910 bytes hash 87a73c28ff2d6d8e1e0b10070a0166e013988a2ae23cf92d7b881de0ed38559e. Native text contact block 27,548개, 4 feet 각 6,887건 양의 Z force, 같은 stamp 네 발 6,887. 합계 수직 지지력 평균 117.600593962N (117.583859174~117.632239928N). Force norm 최대 FL24.026781942/FR24.024910748/RL35.049623732/RR35.050635248 N 원본 receipt 일치. 첫 파서가 nsec 생략(정수초, protobuf text의 기본값)을 누락하여 28개 제외한 문제를 발견하고 기본값 0 처리 후 전체 0 parse failures. force magnitude와 vertical component 구별. 원본 stand_up, xacro, world 3 Blob 기준 Tree 일치. 정적 지지력만, 동적 slip/마찰계수/GUI/Ch10 불변.

## WSL2 실행 권한과 제한
사용자가 좁은 실행/파일/정리 권한을 명시 승인. 실제 Agent allowlist 31 / script_run disabled / config 경로 write 불가. 읽기 전용 nproc probe도 command_not_allowed. 권한 우회/설정 변경 없음. scripts/book_w01_preflight.sh는 bash -n PASS (작업 컨테이너만), Git blob 4cef68d57b64b92f5c09c596d82bf0cb131f1628, SHA256 a0d4429eb5d868ac3ec662c5848055e68f50b9e95e53292706640c28bb63ddec. SentinelX upload 실제 2935 bytes same SHA256; local execution NOT_RUN. WSLg window actual NOT_RUN, FRESH_OS_NOT_RUN. Agent가 허용할 최소 정확한 sha256sum 및 bash 스크립트 명령만 operator 정책에 추가할 수 있음. 기존 config 경로는 접근 정책 밖이라 변경하지 않음. 전체 wsl.exe prefix 또는 unrestricted 모드 금지. 원본 ZIP fetch 정책 우회 금지.

## 진행과 재개
102 non-HOLD literal run/launch source checks 165 occurrences, 5 문맥 예외 해결. W02 15절 기준 초안, Ch07 7.7 stale guide mismatch 기록. 나머지 W03~09 세부 수치/명령/의존성/runner 계약과 raw 부족 대체 범위 확정 전 W00 PASS 불가. New CI=0, new sim=0, new paid resource=0. 기존 main/reader 변경 없음. 다음 상태 W00_FINAL_REQUIRED_SCOPE_AND_RUNNER_ADMISSION_WITH_W01_POLICY_BLOCKER.
