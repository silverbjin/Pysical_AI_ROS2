# G09-R10 격리 Windows/WSL2 인수 계약 — 사용자 PC 디버깅 금지

## 현재 차단
실제 격리 WSL2가 확보되지 않았다. 일반 hosted Windows에서 공식 이미지 import 실패(46225894430); 공식 서명 WSL3.0.1 MSI 설치 성공 후에도 System32 wsl.exe --version 확인 실패(46226541308). 추가 무근거 설정 변경·반복 import 금지. 사용자 일상 PC를 공개 저장소 self-hosted runner로 등록하지 않는다. 기존 사용자 PC 실행 요청 없음.

## 격리 환경의 필수 조건
- 일회용 또는 스냅샷 복구 가능한 별도 Windows Client VM (Windows 10 build19045, ko-KR, PowerShell7.7.0, WSL3.0.1.0 및 kernel6.18.40.1-microsoft-standard-WSL2). Nested virtualization 가능한 호스트 또는 별도 물리 PC. 실제 Ubuntu-24.04 WSL2, systemd PID1, normal user/root, pinned ROS image and working Docker. Exact owner package version currently unknown; actual file provenance and effective settings inventory mandatory.
- 개인 파일/계정/다른 서비스 없는 격리 환경. Public repo self-hosted runner 자동 연결 금지. 별도 private lab 또는 local/offline execution only.
- 실제 환경 접근/제공이 필요한 경우에만 사용자에게 요청한다. 유료 VM 임의 생성 금지.

## 검수 순서
1. Raw candidate PIN 0816a5d116063fd0816c3de50d3a00a4fe0043cb SHA256 6f4eb849209178be00ace6e0958a80b8d5fae6ebd08d35bd56c186bfdeb89cda 검증, canonical embedded12 bytes 비교. 현재 owner entrypoint hard HOLD; 실험실 전용 진입점은 실제 환경 확보 시 별도 검수하며 owner 승인 경로와 구분한다.
2. 실제 WSL target transport and complete inventory (unit/drop-in bytes, installed package/checksums, effective install links, protected clock settings, Docker, permissions).
3. Same exact collector 30s idle/load active guard + actual Windows QPC; preflight plumbing only, no clock PASS.
4. Authorized service-only disable, target restart, post-restart Docker readiness, real idle/load each620s, full min600s gates including independent rates and zero >100ms jumps. No safety contract change or time writes.
5. Lab always restores original service after proof (including successful candidate), exact links and immutable content/protected settings; no automated retry. Verify source, full archive, raw hashes and evidence, actual external host accuracy separately.
6. Independent review actual matched lab; after PASS only update final owner release entrypoint and test exact release bytes/actual path. A lab fixture or Windows CLI alone cannot satisfy this.
7. Mandatory QG07/QG08/QG10 PASS before a new owner command. Existing formal RG07/RG08/RG10 and F06/F01 remain HOLD/FAIL/NOT_RUN; main merge requires explicit final owner acceptance.
