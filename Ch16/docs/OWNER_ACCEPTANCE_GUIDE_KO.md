# Ch16 G09 — WSL2 사용자 인수 가이드 (검수 후보)
기능 PIN `20683938537bcc6c2a5bfb2a5bcdae5c1e4d8b8d` / Bootstrap SHA256 `407a4ec37729cf73616a7f12e11647370402e9a0d71184b1988dfcf0eb2619fd`. [실제 CI](https://github.com/silverbjin/Pysical_AI_ROS2/actions/runs/46537447576), [정제 영수증](../evidence/g09_v4_receipt.json). 현재 CI_LINUX L0~L2 PASS, **Owner L3 NOT_RUN / RELEASE_HOLD / PUBLICATION_HOLD**. 이 가이드는 승인된 로컬 검수용이며 출판 배포가 아니다.

## 1. 전제
WSL2 Ubuntu24.04, Python3.12, Linux 홈 디렉터리, Docker 실행 가능(Desktop WSL integration 또는 WSL Docker), 인터넷 및 저장공간, WSLg X11 DISPLAY/socket. 기존 설치에 sudo/clock/service/network 변경 없음. Ubuntu 호스트 ROS 설치 불필요(Docker 내 Jazzy/Harmonic). 직접 APT 19개 버전과 이미지 digest 고정; 전이 의존성 설치 목록 기록. CI headless CPU 렌더링, WSLg Viewer는 사용자 직접 확인. GUI 요청 실패 시 headless로 자동 대체하지 않는다.

## 2. 원샷 자동 인수 (O01~O05, 자동 증거 무결성)
아래는 같은 기능 PIN에서 **CI에서 실제 성공한 3개 모드**를 순서대로 실행한다. 각 모드 별 독립 container/run/archive이며 빌드를 모드별 수행한다. 이전 Ch14/15 Owner 실험 및 native94 asset/model은 재실행하지 않는다. 실패하면 즉시 멈추고 로그/아카이브를 보존한다. 성공 모드 재실행 금지.

```bash
(
  set -Eeuo pipefail
  umask 077
  export CH16_SOURCE_SHA=20683938537bcc6c2a5bfb2a5bcdae5c1e4d8b8d
  export CH16_BOOTSTRAP_SHA256=407a4ec37729cf73616a7f12e11647370402e9a0d71184b1988dfcf0eb2619fd
  export CH16_WORK_ROOT="$HOME/ch16-owner"
  mkdir -p "$CH16_WORK_ROOT"
  BOOT="$(mktemp "$CH16_WORK_ROOT/bootstrap.XXXXXXXX.sh")"
  curl --proto '=https' --proto-redir '=https' -fsSL --connect-timeout 15 --max-time 90 \
    "https://raw.githubusercontent.com/silverbjin/Pysical_AI_ROS2/$CH16_SOURCE_SHA/Ch16/scripts/bootstrap_ch16.sh" -o "$BOOT"
  printf '%s  %s\n' "$CH16_BOOTSTRAP_SHA256" "$BOOT" | sha256sum -c -
  printf '%s\n' "$BOOT" > "$CH16_WORK_ROOT/current_bootstrap_path.txt"
  bash "$BOOT" --check mock --headless
  bash "$BOOT" --check physical --headless
  bash "$BOOT" --check faults --scenario matrix --headless
  echo CH16_AUTOMATED_OWNER_REVIEW_REQUIRED
)
```

`--check mock`은 preflight/build(O01), 새 정상 Mock(O02) 및 동일 Run의 independent typed MCAP/CSV·KPI/plot(O03)을 하나로 수행한다. `--check physical`은 light3/IMU3(O04), `--check faults --scenario matrix`는 relay3 및 F01(O05). `--check all --headless`도 동일 adapter 순차 실행 옵션이나 V4 CI에서는 별도 모드로 검수했으므로 기본 Owner 지침은 위 독립 모드. 추가 10/50/100회 stress는 필수 Owner 범위 아님.

## 3. 실제 WSLg GUI (O06)
자동 인수 성공 후 별도 실행. 같은 PIN·Bootstrap SHA 검증을 다시 수행한다. OpenCV 지원 상태 뷰에서 원본과 Overlay, 동일 Header, Run ID, UNKNOWN을 확인하고 화면을 로컬 캡처한다. 창이 표시되지 않거나 확인하지 못하면 O06 BLOCKED/NOT_RUN. 렌더 패널 PNG는 OS screenshot을 대체하지 않는다. 30초 표시 동안 충분히 확인한 후 Q/ESC; 10쌍 이상 표시 필요.

```bash
(
  set -Eeuo pipefail
  export CH16_SOURCE_SHA=20683938537bcc6c2a5bfb2a5bcdae5c1e4d8b8d
  export CH16_BOOTSTRAP_SHA256=407a4ec37729cf73616a7f12e11647370402e9a0d71184b1988dfcf0eb2619fd
  export CH16_WORK_ROOT="$HOME/ch16-owner"
  BOOT="$(cat "$CH16_WORK_ROOT/current_bootstrap_path.txt")"
  printf '%s  %s\n' "$CH16_BOOTSTRAP_SHA256" "$BOOT" | sha256sum -c -
  bash "$BOOT" --check demo --gui
)
```

## 4. 결과 제출 및 O07
각 실행의 stdout 마지막 CH16_EVIDENCE_DIR / CH16_ARCHIVE / CH16_ARCHIVE_SHA256 / CH16_ARCHIVE_VERIFIED / CH16_OWNER_RESULT를 보존한다. 외부 `<run_id>.archive_receipt.json`의 verdict=PASS 및 archive_verified=true가 필요하다. 같은 PIN의 4개 실행 영수증(자동3+GUI1), 실제 화면 확인, 사용자 범위 승인 후 O07. 원본 archive는 로컬 보존; 정제 요약/해시 및 필요한 경우 비공개 archive 제출. 공개 업로드 금지. 

```bash
# stdout에 출력된 실제 절대 경로로 변경 (파일 이름 추측 금지)
ARCHIVE="/absolute/run_archive.tar.gz"
(cd "$(dirname "$ARCHIVE")" && sha256sum -c "$(basename "$ARCHIVE").sha256")
bash "$HOME/ch16-owner/sources/20683938537bcc6c2a5bfb2a5bcdae5c1e4d8b8d/Ch16/scripts/verify_ch16.sh" --evidence "$ARCHIVE"
```

| Gate | 기대 영수증 |
|---|---|
| O01 | same PIN, WSL2, 19 apt direct pins, build4/4 |
| O02 | COMPLETED, exact4 UUID, independent clean, physical=false |
| O03 | same O02 run typed parity/CSV flush, KPI 1 attempt 및 plot; 표준10회는 기존 정제 데이터 |
| O04 | light3/IMU3, actual independent audit, clean |
| O05 | relay3, 대표 F01 expected ABORTED, guard≤1.15s, block→zero≤0.1s, no pick, clean |
| O06 | same run header/pixel, visual display receipt, actual screenshot/recording and user confirmation |
| O07 | same SHA, archive integrity, scope acceptance, rights separately HOLD |

현재 O01~O07 NOT_RUN. Owner 승인 전 main 병합/태그 생성 금지. 실제 전체 물리 조작·실물/AI 모델 일반화·native physical F01 미검증. WSLg failure 원인 최소 진단; clock/remote QA 확대 금지.
