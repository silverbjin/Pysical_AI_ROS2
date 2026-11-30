# SentinelX Windows 설치 실패 — 원격 QA 연결 진단

2026-11-29 KST. 사용자 제공 설치 로그: 두 차례 모두 Python/venv 및 core0.23.60/protocol1.13.5 설치 성공, identity/config 단계 이후 WinSW 서비스 등록 실패. 오류 `Could not find WinSW-x64.exe in the latest WinSW release.` 실제 hub host count=0, free slot=1. 등록 코드/identity/개인 경로는 공개 기록하지 않는다.

## 소스 확인
공식 pensados/sentinelx-cloud-installer main install.ps1 blob 0cd8c9024ebf0c20ff04fc032c86e86be3936d0d의 Resolve-WinswUrl은 GitHub latest release assets에서 정확한 WinSW-x64.exe 이름을 선택하고 없으면 Fatal exit1. 현재 latest asset 목록은 독립 확인하지 못함. 반복 pip 설치, WSL 변경으로 해결되지 않는다.

공식 -User 모드는 WinSW 없이 Scheduled Task를 Interactive/Limited 현재 사용자로 등록하고 로그인 시 실행. -ImportFrom으로 이미 생성된 identity.json을 재사용하며 대상 config가 있으면 기본 config 복사/생성 분기를 건너뛴다. 서비스/태스크 중복 등록 금지. 사용자 모드 별도 LocalAppData 경로, 초기 제한 config(allowlist, disabled_ops script_run, QA workspace/upload 전용, 개인 홈 및 config 쓰기 미노출) 권장. 기존 identity 파일은 출력/공유하지 않는다. 기존 서비스가 등록되었거나 대상 폴더가 이미 존재하면 자동 덮어쓰기 금지. 기존 실패 설치 파일은 보존. 정식 Windows 사용자 모드로 연결 후 identity, capabilities, actual WSL transport와 사용자 계정 일치 검증. WSL은 사용자별 등록이므로 LocalSystem 서비스보다 적합. Windows PowerShell allowlist는 완전한 보안 샌드박스 아님. 시스템 변경은 별도 승인.

## 현재 판정
S01 설치 미완료, S02 NOT_RUN, QG07 BLOCKED. 실제 사용자별 재설치와 WSL 접근은 아직 수행하지 않았다. 신규 사용자 실행기, 안전 계약, candidate PIN, gate/receipt 및 main 미변경. 사용자에게 최초 1회 사용자별 설치 안내. 성공 후 실제 remote access부터 검수. 새 CI 불필요(문서만).

근거: https://github.com/pensados/sentinelx-cloud-installer/blob/main/install.ps1 ; https://github.com/pensados/sentinelx-cloud-core/blob/main/README.md ; https://github.com/pensados/sentinelx-cloud-core/blob/main/THREAT_MODEL.md
