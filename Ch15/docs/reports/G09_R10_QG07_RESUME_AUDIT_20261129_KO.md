# G09-R10 QG07 재개 감사 및 격리 환경 확보 차단 보고서

- 일자: 2026-11-29 KST
- 범위: Ch15_실습_개발_4 인계 이후 읽기 전용 원격 감사, 기존 CI 원본 로그 확인, 후보 Git blob 무결성 및 현재 실행 환경의 실제 capability 확인.
- 판정: QG07 BLOCKED / QG08 NOT_RUN / QG10 HOLD / HANDOFF_HOLD.
- 본 사이클은 소스 수정이나 실제 WSL2 환경 실험이 아니다.

## 1. 재개 기준선
| 구분 | 실제 재조회 |
|---|---|
| main | 1931cac92585fc155357880b584c72c76d67257c |
| PR208 | OPEN / Draft / merged=false |
| 통합 HEAD | 72db9392fa8e8c9fa3eb8e4033453bedeb299430 |
| 독립 HEAD (감사 시작) | e3fafd62163259b4c3e0770a7db3bc4269146442 |
| 기능 후보 PIN | 0816a5d116063fd0816c3de50d3a00a4fe0043cb |
| 후보 bootstrap SHA256 | 6f4eb849209178be00ace6e0958a80b8d5fae6ebd08d35bd56c186bfdeb89cda |

최신 CH15_ACCEPTANCE_LEDGER, G09_R10_PREVENTIVE_QA, G09_R10_ISOLATED_WSL_LAB_CONTRACT, r10_guest_preventive_handoff_receipt, guest_preventive_handoff_gate 코드 재열람. 기존 인수 계약 유지.

GitHub contents API base64로 후보 PIN과 감사 HEAD의 Ch15/scripts/wsl_guest_stability_bootstrap.ps1 각각 원본 blob을 조회. 두 base64 동일, blob 86d6d6d656178f33ba5a8c61f1f0747825223a4f, decoded 100966 bytes, 계산 SHA256 양쪽 모두 위 후보값과 일치. SHA256 구현 abc 표준 벡터 일치. 직접 raw.githubusercontent.com 접근은 DNS 실패로 이번에는 재확인하지 못함. 이전 실제 Raw/12 embedded bytes CI proof 재사용, 새 Raw 조회 성공이나 E2E PASS 주장 없음.

## 2. 실제 종료 CI 원본 확인
Run [46227178868](https://github.com/silverbjin/Pysical_AI_ROS2/actions/runs/46227178868), checkout b401a1f55aca7234235f841993b244a4a9c9059a.
- regression job141234773402 completed/success, 원본 로그 Ran 6 tests, OK.
- handoff-required job141234819031 completed/failure, 실제 decision HANDOFF_HOLD, blocked QG07/QG08/QG10, actual_lab_verified=false, owner_environment_acceptance=false, main_merge_authorized=false, exit1.
- Artifact15295539529 미만료, API digest 및 실제 업로드 로그 SHA256 e720cb6c479efcffe96d926507ece7857bbe1eddf48794f29c46d19c087aa679 일치. 이전 독립 다운로드 검증 기록 재사용; 이번 ZIP 바이트 재다운로드/압축 해시 재계산은 하지 않음.
- 새 CI 미실행: 보고서만 추가하며 기존 PASS 반복/의도적 RED 제거는 불필요.

## 3. QG07 실제 실행 경계
현재 작업 컨테이너에서 uname -srm, systemd-detect-virt, command -v, /dev/kvm 및 /proc/cpuinfo 읽기 전용 확인.
| 항목 | 관측 |
|---|---|
| kernel | Linux 6.18.57 x86_64 |
| virtualization | container-other |
| wsl.exe / powershell.exe / pwsh | 없음 |
| virsh / qemu-system-x86_64 / docker / gh | 없음 |
| /dev/kvm, /dev/vhost-net | 없음 |
| VMX/SVM flag | 조회 결과 없음 |

관측은 현재 컨테이너의 capability만 의미한다. 외부 호스트의 가상화 기능 자체가 없다는 결론은 아니다. 현재 제공된 연결 도구에서 접근 가능한 matching Windows/WSL2 lab 없음. 별도 원격 실행 연결은 설치 및 해당 격리 lab의 명시적 접근 허용이 필요. 사용자 일상 PC에는 연결하지 않는다. 기존 hosted WSL2 import 실패 Run46225894430 및 signed MSI 이후 version 확인 실패 Run46226541308 재시도 금지. 비용 발생 VM, feature toggle, reboot, 외부 서비스 변경 미수행.

## 4. 교육용 분석: 왜 여기서 개발을 멈추는가
기존 코드 결함은 RED→GREEN 및 native 검증으로 좁혔으나 현재 실패는 환경 capability/증거의 부재다. 검수 조건을 낮추거나 실제 Linux/native Windows fixture를 WSL2로 대체하면 false positive가 생긴다. 다음 단일 실험은 동일 후보의 실제 격리 WSL2 transport 및 inventory 검증이며, 새 가설 없이 hosted 실행을 반복하지 않는다.

## 5. 다음 실험의 외부 전제 및 실행 순서
별도 물리 PC 또는 snapshot 복구 가능한 Windows Client VM의 접근을 확보한다. 원래 계약 유지: Windows10 build19045, ko-KR, PowerShell7.7.0, WSL3.0.1.0, kernel6.18.40.1-microsoft-standard-WSL2, Ubuntu24.04 WSL2 systemd PID1, normal user/root, pinned ROS/Jazzy Docker. 개인 파일 없는 격리 환경. public self-hosted runner 금지. 별도 private lab/오프라인 실행 허용. 신규 mutation 승인 필요.

1. QG07: 실제 environment profile, target user/root transport, Docker readiness 및 service/package provenance inventory. 조건 불일치/미확인이면 정지. 후보 source 해시 및 canonical12 검증.
2. QG08: 별도 lab 전용 진입점 승인/검수. 실제 Windows QPC+WSL/Container/ROS 30초 idle/load plumbing. 승인된 timesyncd 단일 변수 disable/restart, 실제 idle/load 각각620초 관측 및 각 최소600초 전체 coverage, >100ms step 0, 독립 rate/guard/anchors. Windows external UTC 별도. 성공해도 lab 원래 상태 항상 복원; exact links, protected settings, archive manifest, residual0 검증.
3. QG10: 실제 QG07/08 증거 후 동일 release bytes 및 실제 matching entrypoint 검수. HANDOFF_READY 이전 owner 실행 명령 금지. Formal RG07/RG08/RG10 별도.
4. Owner Windows 정확도/WSL2 안정성 실제 인수 후 F06, F01 순차. 기존 7개 Owner PASS 보존, 안전 계약 불변, native physical full 별도 BLOCKED. main 병합은 Owner 최종 인수 및 별도 승인 이후.

## 6. 현재 판정 및 변경 범위
QG01~06/QG09 기존 scoped PASS 보존. QG07 BLOCKED, QG08 NOT_RUN, QG10 HOLD. lab_receipt=null, release_entrypoint_verified=false, Owner acceptance=false, main authorization=false. Windows accuracy 기존 FAIL, F06 FAIL, F01 NOT_RUN, main/publication HOLD.
이번 변경은 이 교육용 보고서 추가만. 기존 기능 PIN, receipt/gate, 안전 기준, main/PR208 미변경. 실제 lab을 확보하지 않았고 E2E/Owner 검수는 수행하지 않았다. 실험 승인 및 환경 접근만 다음 전제이다.
