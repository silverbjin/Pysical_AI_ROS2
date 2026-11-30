# RQA Cycle 01~03 — 읽기 전용 원격 인벤토리 Runner 개발 및 CI 디버깅
2026-11-29 KST / Draft PR209 / 기준 a8e2bcbb83143ba6aefd3fa2828c78b3030dd926.

## Cycle 01 — RED
구현 전 Ch15/tests/test_remote_qa_runner.py 8개 계약 시험 및 native Linux/Windows matrix 구성. Run46266538404, Ubuntu job141357653500 원본 로그 8/8 failure (RQA runner not implemented), Windows job141357653215 failure. 의도한 실패를 확인한 뒤 구현. 테스트는 실제 subprocess, exit code, timeout, UTF16LE, 고정 WSL 인자, hash 변조, 경로 이탈, 증거 및 release HOLD.
## Cycle 02 — 기능 구현, CI 증거 실패
기능 SHA4b3f50bbabd61803ed250f8f7aec87fcf63bf4a8. CLI host-profile/inventory만 허용, shell=False, 고정 Ubuntu24.04, timeout, exact SHA/receipt, owner/main false. Run46266657112: Linux job141358027613 8/8 OK; Windows job141358027390 8/8 OK, actual host-profile output HOLD INCOMPLETE (실제 hosted WSL 부팅 없음). Artifact upload failed: path /SentinelX/workspace/ch15-rqa/**. 원인은 GitHub expression env.LOCALAPPDATA가 Windows process 환경 변수와 달리 비어 있음. 기능은 수정하지 않고 Windows step output으로 실제 경로 전달.
## Cycle 03 — GREEN
SHA8f6ceb389c2bb687efcd3dc6bca0b08ddd42353c, Run46266686538, Linux141358119699 8/8 PASS, Windows141358119999 8/8 PASS; native host profile HOLD INCOMPLETE 정상, Artifact15312067399 size1303 SHA256 282b0af4aaa621343f5ee1fc14cf1de82ceba3e042448a46f92859d14b00838c (API and upload log agree, ZIP raw bytes not independently downloaded). Book Lab Acceptance 46266686461 success. 실제 사용자 PC 원격 설치/실행 없음. QG07 BLOCKED, QG08 NOT_RUN, QG10 HOLD; original candidate PIN and release gate unchanged. Next: exact canonical12 source and preflight 30s adapter, no mutation.
