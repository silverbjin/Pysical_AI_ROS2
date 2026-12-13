# R28-R07 — 실제 필수 실습의 공통 실행 병목 해소 및 배포 Gate 재판정

## 1. 권위 기준과 작업 범위
- 최신 브랜치 HEAD의 BOOK_WSL2_STAGE_STATE.json 및 R28_R06_CONTINUATION_RECEIPT.json을 먼저 readback한다.
- R06 후보 commit 409e2939c58cf05421ed2e44be84608cfcb7c2a9, tree 0a7305ce8aae2ff3277adfe553382650d49aa7ef, 2103 files, canonical manifest SHA256 c7be7cf12bb9a9891b4361c9e1981a5db7b06ea3cf7a1c950f4549cdd998c18e. Manifest BOOK_READER_R28_R06_WORKING_CANDIDATE_MANIFEST.json. Bundle SHA256 e18fb939889fa428a0e1f8ecba6ce92016e47a815e3edcde9afa767790de3d30. Exact Owner clone /home/jinho/book-r28-r03-reader-delta-a66d40a/r06-reader-exact.0olk7Y/repo.
- A08 승인 범위, 기존 RED/FAIL/HOLD/NOT_RUN, 라이선스 및 권리 조건을 유지한다. 제품 패치 R28_R06_TF_BATCH_DELTA.patch와 진단 전용 코드를 구분한다.
- 새 공개 승인, main 병합, Private 전환, 학습, 유료 자원, 무단 OS/WSL 설정 변경 및 기존 환경 삭제 금지. 기술 Gate 충족 전 공개 승인을 요청하지 않는다. 이미 승인한 자산 권리 재질의 금지.

## 2. G09 기존 작업 terminal join 우선
- R06에서 시작한 job_7cfcfdac8a61은 exact R06 후보의 실제 독자 verify_ch14.sh --profile cpu --headless --check build 경로이다. 최신 receipt의 terminal 상태부터 확인한다. 아직 진행 중이면 동일 실행의 terminal과 archive SHA256/manifest를 확보한다. 중복 실행하지 않는다.
- /home/jinho/ch14-owner/run_20261213T041003Z_YzUEB3 및 /home/jinho/book-r28-r03-reader-delta-a66d40a/r06-reader-exact.0olk7Y/g09-wrapper.log. Host preflight 및 source structure PASS만으로 build PASS 선언 금지. 실패 시 네트워크, apt, build, smoke, cleanup 각각 분리.

## 3. 공통 실행 지연의 인과 확인
- Ch13 R06 TF arithmetic 22.46x, 2184 edge parity, 29/29 targeted regression 및 R05 Clock fanout 35 tests 재사용. Basic 5/10 FAIL, ready_for_arm true, stationary_ready true, Gateway .660s, engine .684sim/9.71283525wall, required Clock >2s 미달, 11/11 exits, residual0, lock free. 원시 증거를 재실행 없이 우선 분석.
- R06 state publish median 18.040ms vs R05 46.131ms, renderer ready 7.226s vs W08 2.027s, first sampler to first state 23.379s vs 4.966s; capture outlier wall447.228ms/thread CPU6.278ms. 동일 model/policies/asset manifest. 정확한 공통 원인은 미확정.
- Windows/WSL 읽기 전용 CPU clock/power/thermal/resource/scheduling/virtualization 진단과 bounded deterministic CPU benchmark를 실시하고 idle/busy, CPU-time/wall-time 및 sampling interval을 분리한다. 외부 활동 또는 사용자 데이터 수집은 필요한 범위만. 사용자 승인 없이 설정 변경 또는 강제 재부팅하지 않는다.
- 실제 startup budget의 asset verify/import/model construction/renderer spawn/first Clock 구간을 분리하고, 확인된 병목에 대해서만 기존 기능의 최소 개선을 검토한다. 단순 deadline 연장, freshness 완화, 안전 보호 해제, 강제 arm, simulated success 금지.

## 4. 필수 DDS 경계
- G02 n 및 s actual relative parity 20/20, fixed assets, registry, 5 packages build 재사용. 기존 G01 absolute semantic FAIL 보존.
- R06 G04 결함 주입형 replay 2 입력 중 1 stale, 기본 replay는 1 송신/0 수신, G03 RGB-D 4 송신/1 matched/1 stale/0 출력, monitor 600 heartbeats 및 diagnostics, worker 정상 종료. DDS payload transport 및 freshness를 분리한다.
- 기존 subscriber match/QoS, actual publication, source stamp, receipt/observer timestamps, large payload fragmentation, callback queue, processing CPU/wall을 bounded targeted diagnostics로 확인한다. 기존 지원되는 reliable 옵션 등은 원인이 확인된 경우에 한하여 통제 비교한다. 실패를 반복해서 성공 사례만 채택하지 않는다.
- 기존 G05 및 G06/G09 동등 소스·범위 증거 재사용. 실제 Gazebo 경로는 정확한 후보의 owner native 또는 승인된 digest container를 활용하고, 자산 및 runtime 범위 변경 시 필요한 최소 검수만 한다. 모니터 heartbeat 단독 성공은 RGB-D/3D/통합 PASS가 아니다.

## 5. Gate 및 최종 인수
- 확인된 원인과 변경의 독립 증거가 확보된 후 필요한 Basic/required DDS 실제 검수를 1회 수행한다. 실제 실행, terminal, 안전 종료, residual, source/asset binding을 함께 확인한다.
- 필수 P01~P08을 기존 증거와 신규 증거로 독립 판정한다. 최종 Allowlist는 동적 의존성, 승인 권리, GHCR 접근 및 설정을 확인한 뒤 동결한다. G07 원본/권리 기존 승인 재사용, 공개 Release tag는 실제 승인 뒤 처리한다.
- 기술 HOLD가 존재하면 구체적인 미충족 계약과 필요한 최소 조치를 기록한다. 모든 필수 기술 Gate 충족 때에만 별도의 최종 공개 배포 승인 단계로 전환한다.
- 최신 authority state/receipt/manifest/continuation을 GitHub에 기록하고 readback한다. 사용자 반복 개입을 최소화하되, 승인 경계를 준수한다.
