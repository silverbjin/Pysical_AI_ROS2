# G09 RQA Cycle 30 — 복원 사전 조건과 실제 잔류 자식 종료 이후 최초 복원

2026-11-30 KST. 시작 HEAD 575f6c7805d8d010e402ad7cba49112b521b50bc. PR209 (base feat/ch15-wsl2-clock-stability), PR208 (base main) 모두 Draft/unmerged. 기존 사용자 승인, QG/F 판정, isolated lab 계약 보존. SentinelX 조회 결과 owner host offline; owner mutation/restart/dispatch 없음.

## 최초 실패 경계와 원인
기존 watchdog.watch는 worker lease 해제 이후 restore-attempt.json을 먼저 만들고 backend.restore를 호출한다. 기존 supervisor.watcher_main의 owned-child census는 그 호출 안에서 이루어진다. 자식이 실제 잔류하는 경우 첫 복원 쓰기가 전혀 없었어도 attempt marker가 남아 이후 안전한 최초 복원마저 차단된다. 불확실한 실제 쓰기 재시도 금지 정책은 옳으므로 marker 삭제/재사용은 해결책이 아니다. 별도의 사전 검증과 쓰기 소유권 획득을 구분해야 한다.

## RED/GREEN
- RED test PIN 15d7cb03cc6bf814644146deb041e9fe76d0a8d7, CI 46320523628, Ubuntu job141527325766 / Windows141527326041 모두 failure. Ubuntu 실제 로그: 9 tests, 2 errors, TypeError unexpected keyword argument 'pre_restore'. 기존 인터페이스 부재의 예상 RED이며 실제 WSL 실패가 아니다.
- GREEN PIN 989ff55de9e6194f1512ff9d4a551c95a7b3a027, CI46320570009 Ubuntu141527481139/Windows141527481436 both success. remote_qa_watchdog.py: worker lease 하에서 이전 restore claim을 먼저 검사하고 read-only pre_restore를 호출한다. False/exception이면 RECOVERY_REQUIRED, claim 없음. 승인된 독립 복원기가 종료 증거를 확보한 뒤 최초 복원 가능; 실제 claim 이후 결과 불확실하면 자동 retry 금지. RESTORED/CLOSED 재조회 시 기존 journal evidence hash 반환.
- Supervisor fixture binding fa3c7e271a0e9609047d973bff62a383179e0458, final integration test PIN bdacd945fb9ba77a6dd14785f30b4771ed113b6a. CI46320677375 Ubuntu141527829525/Windows141527829186 both success. test_real_residual_child_blocks_restore: native worker가 실제 child를 남기고 exit18, claim/dispatch 없음, fixture disabled 유지. 소유 child의 lease release/exit 확인 후 independent watch 호출로 최초 restore 수행, journal RESTORED, fixture active, dispatch marker 존재. 실제 Windows scheduled task fixture 단계도 success. Book Lab Acceptance46320677360 success. Artifact15333623192 API digest sha256:a55281f51910d2e17143adec8e26d31bce7345f0b991f790ada488d7ac94b04c, size1306; host profile only, 원본 ZIP 독립 다운로드 미수행.
- 이전 installer CI46317653560 Ubuntu/Windows 모두 success로 종료 확인. 이번 installer46320677407 Ubuntu success, Windows 최종 상태는 별도 조회 필요.

## 개발 판단 및 제한
실제 production guard는 아직 제공하지 않는다. optional pre_restore는 trusted native fixture seam이며 실제 WSL 자식 quiescence 증명은 아니다. 현 fixture supervisor는 recovery timeout에서 watcher를 kill하며, max worker3000s/total3500s가 collector stage3300s timeout과도 충돌한다. 기존 fixture를 실제 backend로 연결하면 안 된다. 다음 경계: Windows owned process tree containment, independently scheduled restore-only task, guest process/container ownership and quiescence, protected ACL/private baseline, production deadline/boot recovery. Pinned bundle의 generic docker label만으로 삭제 권한을 판정하지 않는다. No owner mutation; QG07 BLOCKED/QG08 NOT_RUN/QG09/QG10 HOLD/UTC previous FAIL/F06 FAIL/F01 NOT_RUN/main HOLD. 기존 isolated lab과 owner gate 별도.
