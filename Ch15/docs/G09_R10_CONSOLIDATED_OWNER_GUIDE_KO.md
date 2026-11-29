# G09-R10 통합 사용자 인수 최소화 가이드 — RELEASE_HOLD

## 현재 상태
기능 후보 PIN 96186f9f4cc33f9ac5be77abdf9c931bf0a59fd7, Raw SHA256 cdf36d0d4cf230ad87e37cbb2040360b53d354221f9e5d4a54a0ad530de1c8cb. 이는 개발 검증용 후보이며 사용자 실행 승인/배포가 아니다. RG07 HOLD, RG08 NOT_RUN, RG10 HOLD. 이전 승인된 G02-B 일반 시작 1회/재동기화 1회는 이미 소비되었다. 기존 ZIP은 마지막 Running, rollback FAILED_OR_UNVERIFIED였으며 현재 PC 상태는 조회하지 못했다. 반복 실행/임의 stop/resync 금지. 실제 시계 보정/정상 runtime 값을 되돌리지 않는다.

## 다음 인수는 통합 1회로 계획
1. 우선 격리 Windows Client 10 19045 / ko-KR / Pktmon19041.4522 / PowerShell7.7 환경을 확보할 수 있는지 확인. 공유 CI/실제 W32Time을 무단 변경하지 않는다. 없으면 RG08 NOT_RUN 유지.
2. 동일 후보의 실제 전체 진입점 및 정상 상태 전이/캡처/복원 검수. 64MiB/all-component scope의 변경 근거와 원복 계획 검토. 이미 확보한 실제 NTP 샘플과 현재 사용자 미복원 증거 재사용.
3. 실제 사용자 PC의 현재 서비스/소유권/설정 상태를 먼저 read-only 확인하는 단계와, 필요한 경우 별도 승인된 복원 또는 안정화 단계의 조건부 분기를 하나의 원샷으로 묶는다. 현재 Running이라고 가정하지 않으며 이전 PID만으로 소유권을 단정하지 않는다. 안전 경계에서 HOLD하고 원본 증거를 자동 보존한다. 추가 resync는 새로운 명시 승인 없이는 실행하지 않는다.
4. Windows 지속 동기화(내부 정상+외부 오차), WSL2 idle/load 각600초 전체 구간을 독립 검수. 300ms freshness, timeout, latch, timestamp, no cherry-pick 유지.
5. 환경 안정화 이후에만 R11 F06/R12 F01 순차 검수. 기존 성공 기능 반복 금지. 최종 Owner acceptance 및 별도 main merge approval.

## 출고 기준
state_transition_release_gate.py --receipt Ch15/evidence/g09/r10_state_transition_release_receipt.json --require-release 명령은 하나라도 non-PASS이면 exit1. Green candidate CI와 release readiness를 분리한다. 실제 Windows10 Client 검수와 사용자 PC에 대한 원래 상태 확인이 미완료이므로 현 단계에서 사용자용 원샷 명령을 제공하지 않는다. 기존 source/receipt 및 private original archive를 보존한다. 실제 PC 원본은 공개 repo에 커밋하지 않는다.

## I02/I03 검수 전용 실행기 (정식 출고 아님)
Qualification PIN ab5789602bd3417288ccf89af36047e8e850821a; Raw SHA256 48604fd8c7c923edae06ec0b65f7aa584e9b08e672d2b6f49503d09a1bf1c022; [CI46218317882](https://github.com/silverbjin/Pysical_AI_ROS2/actions/runs/46218317882) both shells PASS. 이전 승인 소진 상태에서 새로운 64MiB/all-component UDP123 128-byte capture, 일반 시작/재동기화 최대1회, 최소60s, 소유 서비스 및 Pktmon 원복에 대해 사용자 명시 승인 후만 -QualificationApproved 사용. 사용자 Windows 실제 출고 조건 확인을 위한 시험이며 제품 배포가 아니다. 기존 owner ZIP `2440ed073a254d2c9267d6112ec64fb3.zip` 기본 위치 $HOME/ch15-windows-ntp-trace-evidence, 또는 -PriorArchive로 실제 경로 전달. Raw ZIP hash/102 manifest/old source, matching 19045/ko-KR/pwsh7.7.0/Pktmon10.0.19041.4522, existing Stopped/unchanged static, unmanaged, idle/empty Pktmon and safe references required. If Running or drift/unknown, no stop/start/resync, archive HOLD. Return only wrapper ZIP + SHA; nested candidate evidence verified and bundled. Do not repeat even on HOLD. No configuration mutation, no clock rewind, no safety contract change. Actual clock correction possible from approved resync. Actual matching Client execution NOT_RUN; formal release still HOLD. See report for limitations and CI receipts.

## 최신 Owner 결과 — 기존 명령 반복 금지
Actual qualification COMPLETE/HOLD, no production invocation. Corrected version suffix and all-blocker reporting CI46218934280, candidate qualification PIN 53ae610265ca5c29c03dcfe1c41792d1793899d7, SHA df2cb0086140e56f02a7653a6469ee55d31a924b9f98ffe2f6f02916d984bf9d. Current last observed Running, references unsafe, external offsets ~370ms, internal error2. Do not repeat previous qualification; consider separately approved single-peer experiment (preserve 0x9 and existing service lifecycle) based on 19/25 vs25/25 recent reference responses. Actual full Client E2E remains blocked. No formal release.

## 승인된 NTP 공급원 비교 실험
PIN 461d7798e8fae901d64a8d40d6f6874070b33b94, SHA256 796b101ea511c23236f10cc73e78a2c2cb0a1264e45bdfe55e85888052876f2f, [CI46219693873](https://github.com/silverbjin/Pysical_AI_ROS2/actions/runs/46219693873). Run elevated PS7.7.0 -PeerExperimentApproved -SourcePin <PIN> -SourceSha256 <SHA>. Exact current Running profile and safe refs required. Changes only manualpeerlist time.windows.com,0x9→time.cloudflare.com,0x9 and /update, no service start/stop/restart, one explicit resync, all-component UDP123 cap128B/64MiB, 180s QPC and two external accuracy windows, always restore original peer. Save private ZIP+SHA under $HOME/ch15-windows-peer-experiment-evidence, no repeated run even HOLD. Experiment only; full formal release remains HOLD. Permanent peer retention requires separate authorization, long recurrent synchronization and WSL2 whole-run qualification still pending.
