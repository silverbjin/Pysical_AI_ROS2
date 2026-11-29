# G09-R10 G02 — 일반 서비스 시작 단일 변수 실험
사용자 승인: task_started 없이 W32Time 한 번 시작, 180초 관측, 원래 Stopped 복원. 이전 G00/G01 실제 Local Network-On/Off, Manual/Stopped, NTP0x9, 7/7 stopped/no UDP123; historical Event257→265→258 16.063/16.188s. 일반 시작이 서비스 수명을 달리하는지 확인하는 가설이며 종료 주체 미확정.
독립 실행기: 기존 검증된 read-only SCM API와 backup/offset/parser 재사용. 기존 registry/task XML/typed trigger/service qc 저장. 관리 상태 및 Network+Stopped+0x9, 외부 참조 안전 범위 재확인; operational log RecordId 기준점. 일반 시작 단 한 번, resync 없음. QPC 180초 관측(자연 종료 후에도 관측), 상태/PID/UDP123, 15초 간격 sync 후보, 신규 이벤트 XML, 외부 offset before/after. 최대 샘플 간격 12초는 진단 coverage 기준이지 ROS 안전 기준 아님. Event265만으로 동기화 성공 판정 금지. 원래 Stopped 복원 후 ZIP; concurrent config drift 시 자동 stop 거부, 복원 미확정. 강제 종료/전원차단은 수동 복원 필요, UTC 되돌리지 않음. 실제 사용자 실행 NOT_RUN; F06 FAIL/F01 NOT_RUN/main HOLD.

- Race protection: sc start 1056 means no ownership, no automatic stop; observed external restart or config drift blocks automatic stop and requires review. Restore before packing, archive failure persists INCOMPLETE. CI tests 15 fixture processes per shell, real ZIP/manifest and native read/backup; no actual W32Time mutation.

## 1차 CI RED
Run 46209202339 두 shell 실제 Raw 해시 및 native read/backup PASS. healthy fixture PASS, short fixture의 실제 ZIP 생성이 실패했다. 원인은 dot-source LibraryOnly의 OutputRoot 기본값이 fixture 호출자의 동명 매개변수를 덮어쓴 PowerShell 스코프 문제였다. 첫 ZIP과 두 번째 ZIP 경로가 같아 충돌한 것; 덮어쓰기 허용으로 우회하지 않고 fixtureRoot를 보존 및 명시 전달, 디렉터리 충돌 차단. 실제 owner 배포 전 수정. Native event channel read 및 가능하면 RecordId XPath를 추가 검수.
