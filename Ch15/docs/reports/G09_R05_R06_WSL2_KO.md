# R05/R06 WSL2 targeted owner acceptance — 4개 PASS 재실행 금지
기존 owner execution SHA 70ed8b509809b09db26f57e4f9a7aea9f83d095c의 build/mock/cube/joint는 R01에서 증거 보존. 아래는 R02 read-only 진단 추가 실행 PIN 0b044f528ffd99b23d563f32eddf27833dea7566. R02 V1 actual F03 transient PASS, V2 idle apt dependency only. R03 controlled /clock regression2/2 PASS. R04 offline archive classification 별도. Windows/WSL2 원인 자체는 미확정; 시간/안전 기준 변경 금지.
```bash
export CH15_SOURCE_SHA=0b044f528ffd99b23d563f32eddf27833dea7566
export CH15_BOOTSTRAP_SHA256=40c306ac8cf2ff7e652e9b36e3f880f771e2f9276ec17a5589a5e149d403c606
export CH15_WORK_ROOT="$HOME/ch15-owner"
mkdir -p "$CH15_WORK_ROOT"
curl -fsSL "https://raw.githubusercontent.com/silverbjin/Pysical_AI_ROS2/$CH15_SOURCE_SHA/Ch15/scripts/bootstrap_ch15.sh" \
  -o "$CH15_WORK_ROOT/bootstrap_ch15.sh" && (
  set -e
  for scenario in F03_transient F03_persistent F04 F06 F01; do
    bash "$CH15_WORK_ROOT/bootstrap_ch15.sh" --check faults --scenario "$scenario" --headless
  done
)
```
첫 F03_transient 실패 시 즉시 종료. 성공한 경우에만 R06 네 시나리오를 각 독립 run으로 순차 실행. 자동 재시도 없음. 각 프로파일의 원래 result/exit code 유지; fault clock 진단에서 no step observed는 전체 시간 안정성 보증 아님. 각 run local archive + .sha256 제출. host-clock/samples.jsonl+summary.json, F03 등 clock-samples.jsonl+clock-diagnosis.json, 원래 mission/scan/guard traces. OS clock 수정/NTP 변경/sudo 불필요. 원본 MCAP/환경 로그 공개 업로드 금지. 필요 시 독립 idle `--check clock_diag --headless` (진단 수집 자체의 PASS이며 시간 안정 보증 아님). R05/R06 owner NOT_RUN; native physical basic positive 별도 NOT_RUN; main HOLD.

## 2026-11-30 Owner MVP 우선 정책 (최신; 위 역사적 실행 순서 대체)
사용자 지시: "MVP에 집중한다. 이 과정이 MVP와 직접적인 관련이 없으면, 넘어간다." 외부 UTC 절대 정확도 및 coverage는 진단 전용. Windows P2 R05/R06 독립 관리자 설정 인수, P3/QG07~10 독립 장시간 시간계통 안정성/복원 인수, Remote QA 추가 개발은 MVP release prerequisite에서 제외하고 DEFERRED_NON_MVP로 보존한다. 이는 이전 실패를 PASS로 변경하거나 환경 전체 안정성을 보증하는 것이 아니다. PR210 및 PR209를 병합하거나 mutating bootstrap의 hard HOLD를 해제하지 않는다. Windows/WSL clock/service/registry/agent 변경 없음.
- G00~G08 scoped evidence 및 R01 owner build/mock/cube/joint PASS 계승. PR210의 R07 실제 receipt at aa86cbd895b4021fcb89daca05d220f1eae9a31b (Ch15/evidence/g09/owner_l3_r07_receipt.json): F03_transient, F03_persistent, F04 owner PASS 재사용. F06 FAIL 유지 (1 pick abort, 1 RETRY, readiness_or_safety_lost); F01 NOT_RUN. 기존 9.096206% rate/2.93s step은 실제 위험 신호로 보존.
- 다음 직접 MVP 검수는 동일 immutable mission PIN에서 F06 한 번, 성공 후 F01 한 번. 기존 fault clock trace, safety freshness, UUID/terminal/STOP, graph/container/child exit 판정을 그대로 유지. 시간 불연속이 실제 mission을 차단하면 최초 failure boundary를 분석하여 필요한 최소 로봇 실행환경/코드 수정만 수행. 독립 620s 검수로 자동 회귀하거나 blind retry하지 않는다.
- F01 owner faults runner는 actual ROS2 mock mission/fault injection scope; actual Gazebo physical F01은 BLOCKED_PHYSICAL_FAULT로 유지. Full physical pick/place도 BLOCKED, original CH13_NATIVE RED 보존. G04 alternative physical V6 CI success 재사용; native positive WSL wrapper는 기존 94 asset/build/venv가 준비된 경우 별도 1회 시각/실행 검수, 준비되지 않으면 미검수 범위를 명시하여 MVP 사용자 범위 확정. 모든 실제 결과 및 사용자 승인 전 main HOLD.
- 원격 SentinelX에는 이 임의 WSL mission 실행 호출 허용이 없음. 아래 기존 검증 PIN의 사용자 WSL Bash one-shot (Windows 관리자 PowerShell 불필요). Docker 준비 상태 확인, 첫 실패에서 중단, 각 run 고유 archive/manifest 보존. 원본은 private. GUI 미검수 별도. 이 command의 actual Owner F06/F01 결과는 아직 없음.

```bash
(
  set -Eeuo pipefail
  export CH15_SOURCE_SHA=0b044f528ffd99b23d563f32eddf27833dea7566
  export CH15_BOOTSTRAP_SHA256=40c306ac8cf2ff7e652e9b36e3f880f771e2f9276ec17a5589a5e149d403c606
  export CH15_WORK_ROOT="$HOME/ch15-owner"
  mkdir -p "$CH15_WORK_ROOT"
  file="$(mktemp "$CH15_WORK_ROOT/bootstrap-mvp.XXXXXXXX")"
  trap 'rm -f -- "$file"' EXIT
  curl -fsSL "https://raw.githubusercontent.com/silverbjin/Pysical_AI_ROS2/$CH15_SOURCE_SHA/Ch15/scripts/bootstrap_ch15.sh" -o "$file"
  printf '%s  %s\n' "$CH15_BOOTSTRAP_SHA256" "$file" | sha256sum -c -
  docker info >/dev/null
  for scenario in F06 F01; do
    echo "CH15_MVP_OWNER_START=$scenario"
    bash "$file" --check faults --scenario "$scenario" --headless
    echo "CH15_MVP_OWNER_SCOPED_PASS=$scenario"
  done
  echo CH15_MVP_FAULTS_CANDIDATE_REVIEW_REQUIRED
)
```

증거 검토 후만 Owner MVP PASS 판단. 사용자 최종 승인 전 main merge 금지. 별도 환경 gate PASS/전체 물리 제품 인수로 표현 금지.

## 2026-11-30 — MVP Owner F06 완료 및 F01 전용 실시간 실행기 인수 (최신)
이 절은 앞의 F06/F01 반복 실행 명령을 대체한다. F06 실제 Owner PASS: run 20261130T131824Z_88902bf1818e4ab680329416d6bdd6b5, archive SHA256 2262f914f8a3307d28915364ef98d99441df426ea22523a1e2f4aefc40e165bf, 내부42/42 verified. F01 run 20261130T133214Z_5bd3cea0b2a94359a7bb267b1b47a607 SHA256 a71fe75fb462969e4088e35208f06ce66d1b397cbf9a17eed9795203b899f921, 내부10/10 verified, operator interrupt exit130; forced cleanup true/residual container0. 미션 NOT_RUN. 기존 RED 및 scope 제한 보존. F06 재실행 금지.
### 교육용 디버깅 기록
F06 전체 829.58s, apt index 617s, package download133s, build33.8s, mission 약2.16s. F01 79.45s에 interface 생성 중 취소. 원인: owner_runner.run_logged stdout/stderr를 raw file에만 쓰고 wait() 하여 사용자 터미널이 침묵, --rm 격리 컨테이너마다 apt/build 재수행. 로봇 미션 실패 증거 없음.
최소 수정: 기존 raw file descriptor 유지, 별도 reader로 64KiB씩 UTF-8 incremental decode하여 stdout 표시, 15s heartbeat, 종료 시 파일 크기 snapshot까지만 drain. 기존 monotonic timeout/INT/25s/KILL 및 원본 evidence 보존. Runtime stage marker만 추가, 미션/안전/의존성/timeout 변경 없음. 캐시/Remote QA/time 계통 확장 없음.
실제 CI 46431069896 job141890679526 success: 5/5 tests (live-before-exit 및 byte exact/stderr/nonzero, quiet heartbeat, large output, timeout reap, interrupt reap), bash syntax PASS. Book Lab 46431069829 success. ROS 전체 재시험 skipped 의도적. 초기 full-checkout CI는 별도 기록, 최신 sparse checkout exact PIN에서 GREEN. Owner F01 actual 아직 NOT_RUN.
### Owner F01 단독 원샷
기능 PIN 6d4fa07f8c101571ad4a2c3fc40630310a6bf623, CI 실제 bootstrap digest 40c306ac8cf2ff7e652e9b36e3f880f771e2f9276ec17a5589a5e149d403c606. WSL2 Ubuntu24.04, Docker running, no sudo. Headless mock fault, physical F01 remains BLOCKED. APT/download/build 반복 시간은 남음; 단계 및 진행 로그 확인, 실제 runner timeout 1200s 유지. F01만 실행.
```bash
(
  set -Eeuo pipefail
  export CH15_SOURCE_SHA=6d4fa07f8c101571ad4a2c3fc40630310a6bf623
  export CH15_BOOTSTRAP_SHA256=40c306ac8cf2ff7e652e9b36e3f880f771e2f9276ec17a5589a5e149d403c606
  export CH15_WORK_ROOT="$HOME/ch15-owner"
  mkdir -p "$CH15_WORK_ROOT"
  file="$(mktemp "$CH15_WORK_ROOT/bootstrap-f01.XXXXXXXX")"
  trap 'rm -f -- "$file"' EXIT
  curl -fsSL "https://raw.githubusercontent.com/silverbjin/Pysical_AI_ROS2/$CH15_SOURCE_SHA/Ch15/scripts/bootstrap_ch15.sh" -o "$file"
  printf '%s  %s\n' "$CH15_BOOTSTRAP_SHA256" "$file" | sha256sum -c -
  docker info >/dev/null
  bash "$file" --check faults --scenario F01 --headless
)
```
Submit new archive + SHA256 privately; compare actual F01 stop/fault receipt/mission terminal/cleanup. Main merge requires final user approval. SentinelX existing allowlist cannot dispatch this mission; user action only. No raw private logs committed.
