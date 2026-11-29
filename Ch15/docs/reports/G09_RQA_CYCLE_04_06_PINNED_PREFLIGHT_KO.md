# G09-R10 Remote QA Runner — 고정 수집기 연결 및 최종 native CI 검수 보고서
2026-11-29 KST. Draft PR209. 기능 후보 PIN 0816a5d116063fd0816c3de50d3a00a4fe0043cb 및 기존 독립 실험실 인수 게이트/receipt는 수정하지 않았다.

## Cycle 04 — 정확한 기존 source 재사용
기존 guest_stability_bundle_map.json에서 12개 canonical source의 Git object 원본 바이트를 직접 읽어 SHA256 및 크기를 산출. SHA256 구현 abc known vector 일치. Manifest SHA256 631dc66d8a72446bdeabb8035d5436cd5f168d7f2c53ebca309b27e906b53213. 새로운 소스 재작성 대신 pinned 30초 preflight를 연결. Run46266916855 Ubuntu job141358833984에서 기존 8 tests 이후 신규 preflight_argv/preflight_blockers 미구현 오류 2개, 후보 checkout 없이 source test skip. 그 뒤 immutable candidate checkout 및 adapter 구현.

## Cycle 05 — Windows exact-byte 실패와 복구
기능 SHA3695b8ed5c6603a223f559ee62f2c0034a85e7be, Run46267140513. Linux job141359512922 11/11 success, Windows job141359513167 PINNED_MANIFEST_HASH_MISMATCH failure. Windows checkout 줄바꿈 변환 가설. 기존 SHA 검수 완화 금지. Ch15/python/.gitattributes에 manifest -text 설정, SHA d10832f7d2b8cf623a96466820fd445f5346daf5. Run46267252243 success. 이전 오류 당시 CRLF 개수 자체는 측정되지 않았으므로 가설과 확인 사실을 구분.

## Cycle 06 — 최종 추가 검수
검수 PIN a4d942e900fd4ad789f528f95b11f7c1cb0ccea1.
Run46267306776 실제 완료: Windows job141360053071 13/13 OK, Linux job141360053393 13/13 OK. 양쪽 manifest 2648 bytes, CRLF0, SHA256 631dc66d8a72446bdeabb8035d5436cd5f168d7f2c53ebca309b27e906b53213. pinned Git object 12개 SHA256/size 일치 및 변조 거부, 고정 30초 인자, 누락된 query 및 활성 workload 차단, 합성 archive의 SHA와 ZIP member 무결성 및 추가 member 거부, incomplete preflight 실제 dispatch 없이 종료. 실제 Windows host-profile HOLD INCOMPLETE 기록. Artifact15311549503 size1303 SHA256 8f204998dbb628a3d388c07d404e0d4fcf90a7dcef5b6332918efc76461a3ad1 (CI upload 로그와 API metadata 일치; ZIP 자체 재다운로드 독립 검수 아님). Book Lab Acceptance 46267306817 document-preflight success, ch12/ch02 pilots skipped. 전체 도서 L2 PASS 주장은 하지 않음.

## 구현 및 남은 범위
- RQA-01/02: 고정 Windows host-profile/inventory CLI, actual environment query, normal/root id, service/package/file hash/metadata 및 Docker read-only profile 코드 및 native/fixture 검수. 실제 owner runner 실행, 완전한 유효 링크/보호 설정 검수는 아직 필요.
- RQA-03/04: exact 12 source manifest, fixed 30초 preflight dispatch + pinned 기존 collector and verifier, active workload 차단, 실제 instance witness, manifest/ZIP 검수 코드. 실제 WSL2 preflight 미실행. 620초 qualification/동시 실행/연결 끊김 시 owned children cleanup 미검수. 현재 timeout은 직접 subprocess에 대한 것으로 전체 WSL descendant cleanup 보장 아님.
- RQA-06: native receipt and manifest, collector ZIP verifier fixture pass; 실제 원격 evidence archive 회수와 independent raw hash 검증 NOT_RUN.
- RQA-05: service mutation/restart/restore 원격 통합 미구현, 별도 승인 필요. 기존 transaction source는 immutable bundle의 일부일 뿐 실행 경로에 포함하지 않음.
- RQA-07: OWNER_REMOTE_QA full receipt 및 gate 통합 미구현; 기존 HANDOFF_HOLD 유지. 실제 사용자 원격 검수는 격리 VM으로 표시하지 않음.
- One-time 설치 및 제한 실행: runner/manifest/bundle은 operator-controlled directory에 배치해야 하며, 현재 agent-writable workspace에 실행 코드 두지 않음. 설치기 및 Windows 실행권한/고정 launcher에 대한 native 검수는 후속 개발. Existing allowlist 미변경, unrestricted/script_run 활성화 금지. Windows pwsh/WSL CLI 실제 quoting과 process execution policy도 실제 설치 전 검수 필요. 
- User daily PC 상태 변경 없음. QG07 BLOCKED, QG08 NOT_RUN, QG10 HOLD, F06 FAIL, F01 NOT_RUN, main HOLD. 기존 running container 임의 종료 금지. User approval 없이는 timesyncd disable/target restart/time setting/reboot 하지 않음.
- Native success ≠ Owner environment acceptance. 최종 사용자 배포 명령은 아직 발행하지 않는다.
