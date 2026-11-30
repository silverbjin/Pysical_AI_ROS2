# G00 기준선 감사 — 2026-11-30
판정: G00_L0_PASS_SCOPED_SOURCE_AUDIT / G01_READY. 실제 GitHub 조회와 첨부 파일 직접 검사, 새 runtime 검수 없음.

## 기준선
- main adce72ae049598324c49b94bbb8327b1895226c8, root tree 21787ebad8356f6a5b0ab5cbedb291af50b5c9f0, 보호 Ch01~15 tree 15/15 일치.
- PR #208 closed/merged, #209·#210 open/draft/unmerged. Ch16 기존 branch/PR 검색 결과 없음. 독립 branch 생성. main 변경 금지.
- 첨부 원고 SHA256 일치, 코드 16-1~13 13/13, 절 8/8, Q1~12 12/12 직접 DOCX 추출. 명세의 경로 매핑은 lock에 기록; 구현 완료가 아님.
- 재사용 경로 49/49, 누락 []. Git blob/tree 잠금. 원고/원시 데이터/모델 미게시.
- Ch14 4/4 scoped PASS, Ch15 9/9 scoped PASS 최신 main closeout/ledger 직접 조회. F06 historical RED 및 F01 CANCELED 보존. 원고 16.1 및 코드 16-13의 F06/F01 상태는 최신 원장으로 정오표 예정. 기존 검수 반복 안 함.
- F01 실제 owner guard .342960934 s, block→zero .000202106 s, exact UUID terminal6, 7 clean exits; raw evidence 미재배포. F06 3 pick/2 retry/ABORTED, 7 clean exits. 원본 native FAIL, full physical/physical F01 BLOCKED, GUI/native positive NOT_RUN, publication HOLD.

## 실행 PIN 및 재사용 계약
bootstrap 원본 base64 bytes를 디코딩하여 SHA256 직접 계산 4/4. SHA256 구현 abc 표준 벡터 일치 확인. PIN별 chapter tree와 main 간 전체 파일 경로 차이를 lock에 보존. Ch14 owner 및 Ch15 최신 F01은 runtime 경로 변경 0; F06/initial runner 일부 변경으로 historical evidence는 해당 PIN에 귀속. 새 runtime은 최신 main closure 사용. 실제 CLI help 실행 전이며 고정 source 파서와 실행기 인자만 감사.
- mission.launch.py: profile mock, auto_start false, evidence_dir, OpaqueFunction. 기존 Mock server/watchdog/arbiter/readiness/executor 사용.
- IDL 5종 실제 필드 일치. G01 fresh READY/IDLE/same epoch/Trigger 및 independent UUID/END/zero/cleanup 필요.
- G05 relay: MockServers /scan 직접 publisher 및 /cmd_vel, safety, ready subscriber. publisher 경계만 remap하는 새 opt-in launch 필요. 전역 remap 금지; 실제 graph 검수 전 주입 BLOCKED.
- GZ_CUBE fetch_carry.sdf: sun 1개, 5Hz RGB-D, primitive world. run_cube_lab.sh NEW_EVIDENCE_DIR 인자, 실제 bridge remap /camera/image_raw 등. 원본 수정 금지, 사용권 불명확한 복제 대신 독립 primitive 파생 설정 후보. G04 실제 검수 전 물리 PASS 금지.
- owner_runtime.sh CycloneDDS/localhost; 새 CI 동일 경계 후보. 직접 git DNS 실패한 환경에서 ROS 실행 안 함. CI의 git 객체 감사에서 실제 PIN/asset tamper negative 2/2 PASS.

## 권리와 학습
root LICENSE 파일 없음. Ch14 asset register와 Ch15 native local approval 직접 조회: 94 assets local verification only, redistribution false; model/COCO/외부 assets 및 raw MCAP 공개 금지. 출판 HOLD. 공개용 신규 합성 fixture/primitive world 우선; 권리 승인 없이 기존 assets 복제하지 않음. Ch16 code release와 출판 분리.
## 다음 단계
G00 L0 actual CI 완료: G01 착수 가능. 실패 시 원인 경계를 보고서로 보존하고 targeted 수정. 기존 CI나 host 시간/네트워크 수정 없음.

## L0 실제 CI 최종 인수
- functional PIN f409e29bd2b1aeee371250183a2401dc550c5a1c; CI run 46436321390 / job 141909162811, success. 직접 job 로그 확인.
- `G00_L0_GIT_OBJECT_AUDIT_PASS protected=15/15 bootstrap=4/4 negatives=2/2 code=13/13 guides=8/8 questions=12/12`.
- PIN/asset 변조 negative 2/2, 원본 tree 및 Git 객체 불변성 확인. 보호 tree commit 후 재조회 15/15, diff 신규 6개 파일만.
- 실제 ROS CLI 도움말 및 런타임은 G01 이후 설치 환경에서 확인. L0는 source audit만 PASS, L1~L3 NOT_RUN. publication HOLD 유지. No upstream rerun.
- [CI](https://github.com/silverbjin/Pysical_AI_ROS2/actions/runs/46436321390)
