# G09 RQA Cycle 32 — Guest 및 Docker 소유권 관측

## 판정

- RQA_GUEST_OWNERSHIP_NATIVE_BOUNDARY_PASS
- RQA-06 운영용 통합 HOLD / RQA-07 배포 HOLD / Owner L3 NOT_RUN / isolated lab HOLD / main merge HOLD
- 이전 Cycle 31 추가 회귀: Runner 46321023486 Ubuntu/Windows PASS; Installer 46321023437 Ubuntu/Windows PASS.
- SentinelX 실제 Owner 호스트는 이번 재개 시 OFFLINE. 실제 서비스 변경, 재시작, Docker 생성/종료는 수행하지 않았다.

## 최초 실패 경계 및 수정

Windows Job Object의 active process count=0은 Windows 자손 종료만 설명한다. WSL guest Linux 프로세스 및 Docker daemon이 만든 컨테이너는 별도 소유권 관측이 필요하다. 기존 고정 Collector는 임의 UUID 이름과 범용 ch15.clock.diagnostic label을 사용하므로 요청별 소유권을 독립 증명하지 못한다. 범용 label을 근거로 삭제하지 않는다.

신규 remote_qa_guest_ownership.py:
- Linux /proc/PID/stat의 process start ticks와 guest boot ID/PID1 시작값 관측. 이름 내 괄호 처리. 기존 guest instance 문자열 스키마와 일치.
- 요청 ID로 고정된 cgroup v2 경로와 device/inode를 묶고 cgroup.events의 recursive populated 값만 관측. 경로 부재, 교체, symlink, boot/PID1 변경은 빈 그룹의 증거가 아니다.
- 일회성 scope 대신 향후 독립 검수까지 명시적으로 유지해야 하는 top-level request slice를 선택. 실제 slice 생성/유지 및 containment-from-birth는 미구현.
- Docker는 fixed local Unix socket에서 전체 ID(--all --no-trunc), active, 정확한 request label, legacy diagnostic label 및 daemon ID를 두 번 읽는다. 기존 stopped ID 집합을 보존하며 신규/잔존 ID 및 daemon drift를 차단한다. 삭제/kill 명령은 없다.
- 이 모듈은 관측과 순수 판정만 제공한다. sealed dispatch, 실제 소유권 증거, lease 및 보호된 journal 바인딩 없이 production restore adapter에 연결하지 않는다.

공식 참고:
- https://docs.kernel.org/admin-guide/cgroup-v2.html (recursive populated)
- https://docs.docker.com/reference/cli/docker/container/ls/ (all/full IDs)
- https://www.freedesktop.org/software/systemd/man/latest/systemd.slice.html (slice hierarchy)
- https://www.freedesktop.org/software/systemd/man/latest/systemd.scope.html (scope lifecycle)

## 개발 및 회귀 결과

| 단계 | SHA | CI Run | 결과 |
|---|---|---|---|
| 최초 관측 모듈 | 59b877766b412c50e9bdba6c237653ef6d0a5ce1 | - | 구현 |
| 최초 테스트 | 854e03ddc112013334e4fc7797c08ba1a0657410 | 46324980647 | Linux/Windows PASS |
| path trigger | 0d3db5a092d8bd7bc2f072064763e44f13b0c16a | 46324995133 | Linux/Windows PASS |
| retained slice + instance schema 정렬 | d882802116d83aa078f3bde6c908b2964e98e699 | 46325097410 | Linux/Windows FAIL |
| fixture schema 정렬 + native directory handle | 4ef4c8967da7999965ba66471b76a7e27b4d7ad6 | 46325115108 | Linux/Windows PASS |

중간 FAIL은 순차 contents API 커밋에서 production schema가 문자열로 정렬되었으나 테스트 fixture는 정수였기 때문이다. Linux Job 141541933968에서 CGROUP_RECEIPT ValueError 1건 확인. 검수 조건을 완화하지 않고 fixture를 기존 guest contract에 맞췄다. 최종 Linux Job 141541988629와 Windows Job 141541988901의 원본 로그 확인. Readiness/ownership 14 tests(OS별 2 skip) OK. Linux 실제 subprocess /proc birth identity 및 실제 임시 디렉터리 handle/symlink/replacement 검수 PASS. Docker는 fixture transport 검수이며 실제 daemon/컨테이너 검수는 아니다.

Artifact 15335645900 (rqa-native-windows-profile, 1306 bytes), API digest sha256:1668bbf5d8d2c274f4d9528282d0ac7f495a62c8abc99f1e602b6fd7f0cbc7ae. 이것은 host profile artifact이며 실제 WSL evidence가 아니다. raw ZIP 독립 다운로드/hash 검증은 수행하지 않았다.

## 다음 작업

Cycle 33의 전체 stage deadline 계약과 독립 recovery lifetime 분리. 이후 request slice를 실제로 생성·유지하고 프로세스를 처음부터 넣는 production adapter, 요청별 Docker create-ID receipt 및 잔존 검사, 복구 task의 startup/logon 재개 및 단일 restore dispatch를 구현한다. 기존 후보 collector PIN과 설치 PIN은 보존한다. 변경된 collector는 새 immutable manifest 및 독립 검수 필요. WSL reboot/instance 변경은 기존 slice receipt를 성공으로 간주하지 않으며 별도의 단계별 증거 설계가 필요하다. 모든 실제 게이트 PASS 전 배포 및 병합 금지.
