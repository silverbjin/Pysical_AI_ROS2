# G09-R10 QG07 독립 시험환경 구축 타당성 검토

- 날짜: 2026-11-29 KST
- 기준 HEAD: 8d380ea06b5fa182d3ac3a54ce62e80ac9c132ab
- 사용자 확인: 별도 시험환경 없음. 이번 요청은 구축 방안 검토이며 유료 자원 생성 승인이 아님.
- SentinelX 실제 조회: hosts=0, free active slot=1, integrations=0. Azure 직접 VM provision 연결 없음.
- 판정: QG07 BLOCKED / QG08 NOT_RUN / QG10 HOLD. 기능 후보 PIN 0816a5d116063fd0816c3de50d3a00a4fe0043cb 및 기존 안전 계약 불변.

## 1. 후보 검토
| 후보 | 판단 |
|---|---|
| Azure Dsv5 (Intel) Standard security | 중첩 가상화 공식 지원. Windows 10 Client dev/test 사용 권리, 실제 이미지 SKU/빌드 및 지역 할당 가능 확인 후 단기 실험 권장 |
| 기관/교육시설 대여 물리 PC | 실제 Windows10/WSL2, 적절한 라이선스 및 완전 격리 가능 시 시간 계통 재현성 측면 우선. 현재 확보되지 않음 |
| AWS EC2 | 일부 virtual instance에서 Hyper-V nested 지원. Windows10 Client BYOL/Dedicated Host 조건 때문에 현재 우선순위 낮음 |
| AWS WorkSpaces | Windows10 bundle nested 미지원 |
| Google Compute Engine | Windows VM Hyper-V/WSL2 공식 미지원 |
| GitHub hosted runners | nested 공식 미지원, 기존 두 실패 반복 금지 |
| Owner PC / 그 위 VM | 사용자 정책에 따라 제외 |

Azure Windows10 일반 지원 종료(2025-10-14); 정확한 버전의 보안/라이선스 조건 확인. Windows10 Enterprise N과 기존 owner edition의 차이도 기록. Azure Dev/Test는 적격 Visual Studio 구독 등 사용 권리가 필요하며 일반 무료 Azure 계정만으로 Windows Client entitlement가 보장되지 않음. 이미지 및 SKU 실제 조회/할당은 아직 하지 않았다.

## 2. 권장 설계 (조건부)
Azure Korea Central 우선, D4s_v5 4vCPU/16GiB 저비용 후보, D8s_v5 8vCPU/32GiB 부하 여유 후보. Standard security type(Trusted Launch 아님), non-Spot, SSD 128~256GiB(설계값), 전용 resource group, 접근 통제된 관리 경로 및 제한된 outbound. 공개 RDP 금지, 별도 계정 및 개인 데이터 없음. GPU는 R10 clock/ROS collector에 필수 아님. F06/F01 실제 사용자 GUI/물리검수 별도. 컴퓨팅 참고 단가(외부 Linux PAYG 표, 2026-11-29 확인) D4s $0.236/h, D8s $0.472/h; 적격 Dev/Test VM Linux 요율 근거. 실제 계약 가격, OS entitlement, disk/snapshot/network/Bastion/세금 별도 확인. 신규 과금 및 구독 구매 없음. 예산 알림은 강제 지출 상한 아님. 사용 후 deallocate, 필요 없는 디스크/스냅샷/네트워크 자원은 승인된 범위에서 삭제.

## 3. 시간 계통 실험의 한계
Azure VM은 외부 Hyper-V 호스트와 VM IC Time Provider/시간 동기화의 영향을 받을 수 있다. OS/kernel 동일만으로 owner 물리 Windows의 시간 계통 동등성이 입증되지 않는다. OS edition/build/UBR/locale, WSL exact version/kernel, PowerShell7.7.0, Windows QPC 및 W32Time source/providers, hypervisor, package/inventory, Docker image digest, normal/root transport을 실제 비교하고 차이를 명시한다. 보호 설정 변경이나 인위적인 clock 조작 없이 원본 baseline의 9.096% 상대 clock 진행 차이/약32s step 현상 존재 여부를 별도로 기록한다. 재현되지 않으면 건강한 VM에서의 예방·복원 검수 범위만 주장하고 원래 장애의 원인 해소나 owner accuracy PASS는 주장하지 않는다. 실제 차이가 인수 계약을 훼손하면 QG07/QG08 HOLD 및 별도 물리환경 검토. 기존 gate/receipt 수동 수정 금지.

## 4. 순서
1. Windows Client 사용권, Korea Central image/VM quota, 실제 총비용 및 사용자 승인 확보.
2. 격리 VM 단기 할당 후 Windows10 build19045/ko-KR, 정확한 버전의 PowerShell7.7.0, WSL3.0.1.0/kernel6.18.40.1, Ubuntu24.04 WSL2 systemd PID1과 pinned Docker/ROS 준비. 검증된 패키지 서명/원본 해시 확인. 자동 업데이트에 의한 drift 기록/예방, 보안 업데이트 무단 차단 금지. 깨끗한 baseline snapshot.
3. 새 lab에만 SentinelX 등록(Windows 사용자 컨텍스트 확인: WSL distro 등록은 사용자별이며 agent 서비스 계정과 다를 수 있음), read-only 권한부터 검수. 이전 일회용 enrollment 재사용 금지.
4. QG07 실제 OS/transport/package/time profile 검수. 일치/차이 독립 평가.
5. QG08 lab 전용 진입점과 기존 immutable candidate, 실제 30s plumbing, 승인된 단일 timesyncd 변경/restart, 실제 idle/load 각620s/coverage>=600s, step0, rate/guard/anchors 및 외부 UTC 별도, 정확 복원/manifest. QG10 release exact bytes/path 검수 후에만 Owner 명령 검토.
6. Owner 환경 인수 이후 F06→F01, main 별도 승인.

## 5. 공식 근거와 가격 참고
- https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/enable-nested-virtualization
- https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/general-purpose/dsv5-series
- https://learn.microsoft.com/en-us/azure/virtual-machines/windows/client-images
- https://azure.microsoft.com/en-us/pricing/offers/dev-test/
- https://learn.microsoft.com/en-us/azure/virtual-machines/windows/time-sync
- https://learn.microsoft.com/en-us/azure/virtual-machines/states-billing
- https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/amazon-ec2-nested-virtualization.html
- https://docs.aws.amazon.com/vm-import/latest/userguide/licensing-considerations.html
- https://aws.amazon.com/workspaces-family/workspaces/faqs/
- https://docs.cloud.google.com/compute/docs/instances/nested-virtualization/overview
- https://docs.github.com/en/actions/concepts/runners/github-hosted-runners
- https://costcalc.cloudoptimo.com/azure-pricing-calculator/vm/Standard-D4s-v5
- https://costcalc.cloudoptimo.com/azure-pricing-calculator/vm/standard-d8s-v5
- https://www.microsoft.com/en-us/windows/extended-security-updates

이번 보고서는 공개 문서 및 연결 상태의 검토이며 실제 VM 부팅/WSL2 검수 증거가 아니다. 후보 소스, gate, receipt, main, PR208 변경 없음. 새 CI 미실행.
