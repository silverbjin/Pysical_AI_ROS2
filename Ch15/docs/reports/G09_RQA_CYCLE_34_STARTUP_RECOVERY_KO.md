# G09 RQA Cycle 34 — 독립 startup/logon 복구 재개 경계

## 판정
RQA_STARTUP_RECOVERY_NATIVE_BOUNDARY_PASS. RQA-06 운영용 실환경 연결 HOLD. RQA-07, QG08~10, F06/F01, Owner L3 및 독립 lab은 완료되지 않았다. Main merge 금지. 실제 사용자의 서비스/시각/WSL/Docker 변경 없음.

## 문제와 변경
독립 watchdog이 비정상 종료하면 원본 worker를 재실행하지 않고 durable journal로부터 복구 후보를 안전하게 재발견해야 한다. 기존 watcher는 개별 transaction arbitration만 수행했고 startup 전체 scan 경계가 없었다.

remote_qa_recovery_startup.py:
- 전용 root state lock으로 전체 기록을 검토하며 미종료 기록 복수, 알 수 없는 entry, malformed journal을 거부.
- ARMED/APPROVAL_CONSUMED는 HOLD_NO_RETRY; RESTORED는 review only. CLOSED는 보존.
- MUTATION_POSSIBLE에서 이전 restore-attempt/dispatch 또는 guest-only restore marker가 있으면 자동 재시도 금지. Broken symlink 역시 marker로 간주.
- worker lease가 사용 중이면 restore 금지; 해제 후 journal 및 claim/ack 바인딩, original/backup/apply-attempt를 검증.
- apply-attempt 부재는 변경 없음의 증거가 아니므로 MUTATION_POSSIBLE_NO_APPLY_RECEIPT.
- 실제 independent guard가 통과해야 첫 restore claim을 허용. guard 거부에는 claim을 소비하지 않는다. 이미 dispatch된 uncertain restore는 재시도하지 않는다.
- startup result는 initial_phase와 실제 journal의 final phase를 구분. 자동 CLOSED 처리하지 않는다.
- trusted native callback seam만 구현. 실제 Windows startup/logon task, 실제 WSL quiescence/ACL/pin 및 production restore binding은 미구현.

## CI
- 모듈 4608aaa1fdcb0e61e54e647bf9ae38e6d53ed5dd
- 시험 ee4bc19257935c73ee2167953475fb72d068cd31: Runner 46325528711 Ubuntu/Windows PASS
- path trigger 164f36e35ac93e20cc57b646e0d0983a27bcd833: Runner 46325538239 Ubuntu/Windows PASS
- 최종 phase 정렬 fb6eabc57cf8c3a7a6c7d3ded9a20e0758e4baa1
- 기능 PIN 92c4c3fbd5ef54e5cbe3de0826a964ad8cb826df: Runner 46325579444 Ubuntu/Windows PASS. Windows job 141543466429 및 Linux job 141543466753 원본 로그에서 6 startup tests OK. 실제 native worker process kill 후 first restore fixture PASS. 보호 파일 변조, prior claim, 복수 open, missing apply marker, unknown entry 거부. Windows independent scheduled fixture RQA_TASK_BOUNDARY_PASS owner_mutation=false. Book 46325579423 document-preflight PASS, unrelated jobs skipped. Installer 46325579427은 상태를 별도 확인한다.
- Artifact 15336031556 host-profile 1303 bytes, API digest sha256:8b2c2cfeb7d2c6a11b608923f04f5edb24197ad277e7a8ec4cb2bbdec4261d49. 실환경 artifact 아님. raw ZIP 독립 hash 미수행.
- Cycle 32/33 후속 Installer 46325115083 및 46325222455 Ubuntu/Windows PASS.

## 자동 재개 및 다음 작업
다음 Cycle 35는 production guest containment 및 request-owned collector source의 새 immutable PIN 설계·구현: retained request slice, containment from birth, 각 stage/restart instance 전이, 실제 Docker full container ID receipt와 정확한 daemon/label/이미지/마운트 binding. generic label/name 기반 종료 금지. 기존 collector PIN 및 read-only Broker 정책 보존. 이후 independent task startup/logon 등록, 고정 production entrypoint, fresh census 승인 바인딩, QG07~10 및 실제 F06/F01로 연결한다.
apply-attempt가 없을 때는 pinned prepare의 별도 private snapshot을 사용한 독립 read-only 확인 후보를 검토하되, 누락 marker만으로 no-op restore나 CLOSED를 선언하지 않는다. 실제 소유권 및 복구 증거가 확보될 때까지 기존 restore-only adapter를 연결하지 않는다.
SentinelX는 이번 재개 시 OFFLINE이었다. 연결 복구와 무관하게 GitHub 개발 가능 항목을 진행한다. 다음 실행은 원격 latest HEAD와 CI부터 읽고 중복 쓰기를 피하며 기존 사용자의 승인 범위를 계승한다. 모든 인수 계약을 충족할 때만 PR #209 및 #208 순차 병합 가능.
