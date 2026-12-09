# R03 재개 — N04 재확인 및 W07~W09 소스 영향 감사 (2026-12-09)

기준 392ac80c47f53397a73d3cefccc127729881db6a. R03 인계문서 및 권위 원장/110행 Matrix/Registry/Native QA 계약 원본 조회. 상위 W07과 세부 N04는 유지한다. 이번 결과는 실제 실행이나 사용자 인수가 아니다.

## N04 — 지원되는 원격 경로 HOLD

DESKTOP-4B51LPI online/operational, Agent 0.23.60, Free 1/1 slot, allowlist32, 기본60초/최대600초, script_run disabled, trusted fetch hosts0. notifications running/orphaned/answered reports 0. 전체 프로세스 부재는 증명하지 못한다. 기존 안전 검사 차단 원인 UNKNOWN, 지원 경로 및 해당 범위의 승인 reference 없음. 과거 지원 문의 답변/Case ID 독립 확인 불가. 차단 요청 재전송, 우회, 권한 확대, 수동 wheel/replay PAUSED 해제 없음. N05/N06 전이 금지. 지원 경로와 정확한 scope 확인이 최소 선행 조건이다.

## W07 — 기존 증거 및 실제 잔여 검수

기존 install 16 raw, GUI 30 raw, function 7 raw(33/33 cases, 31 unique function IDs), config4/4, 모델 4 ZIP+2 manifest 동일성 보존. 이번에는 receipt blob을 조회했으며 원본 PC 파일을 다시 읽거나 재해시하지 않았다.

- Wheel: pyproject.toml package-data models/*.xml 및 실제 Git XML 5개 확인. wheel의 격리 설치, bytes, import/실제 step은 NOT_RUN. 기존 admission fixture 재실행 불필요.
- Replay: ppo.py 180~212는 task/schema/normalization 및 기록된 NumPy major를 검사한다. NumPy 값이 없으면 비교하지 않으며 PPO.load 이후 embedded schema/env 일치 확인. 함수 자체가 외부 ZIP digest/신뢰성 admission을 강제하지 않는다. 기존 trusted locomotion 원본의 정확한 digest와 버전/metadata 검수 후에만 실제 replay. goal provenance HOLD, 신규 학습 없음.
- ROS 12.8: verify_ros_integration.py 45~47은 enabled=true부터 시작한다. 기본 dry_run 실제 target0 증거 없음. 26/91은 이름 수만 저장, 66~76은 status 기반 48/12·rate·expiry·height 검사. 77~86은 MuJoCo pause 전용. transport fault/foreign publisher/20ms discard, 독립 target/feedback, Gazebo pause, residual 및 다음 실행 검수는 별도 필요. 98~119 stop subprocess 예외에서 후속 cleanup 보장이 없으며 clean predicate가 launch_exit를 검사하지 않는다. ROS domain은 caller 상속이므로 별도 격리 필수. 기존 core PASS를 transport PASS로 승격하지 않는다. 최소 검수 범위만 확정하고 새 원격 실행기나 제품 로직을 변경하지 않았다.
- 12.3: Matrix nonfoot contact termination과 guide line30 몸통 접촉 termination/비발 접촉 기록, locomotion_env.py 105~130의 base contact/height/tilt termination 및 비발 contact penalty가 다르다. test_locomotion_env.py 186~197은 base와 calf를 동시에 포함. 원고 전문과 의도 확인 전 criterion이나 동작 변경 금지. A02 HOLD 유지.
- H05: 실제 wheel/replay/ROS 및 독립 증거/원고/종료 회복 증거가 없어 HOLD.

## W08 — Ch13 기존 실행 증거의 소스 영향 범위 축소

과거 e16e688...과 현재의 Ch13 전체 recursive Git tree(둘 다 truncated=false)에서 현 v53 source manifest의 407개 경로를 모두 대응시켰다. 407/407 Git blob 동일, 변경0/누락0. Compare API 300파일 제한에 의존하지 않았다. v52=402개에서 v53=407개(5개 추가, 3개 digest 갱신), v53 파일 자체는 과거 PIN 이후 추가되었지만 그 안의 407 경로는 과거 PIN에도 존재하고 현재와 동일하다. v53 asset records와 기존 13.5 lock records의 path/bytes/sha256 94/94 일치. 실제 설치된 94개 upstream 파일과 407개 raw SHA256, raw/source archive, reader environment, 권리 재검수는 아직 수행하지 않았다. Level2/3 basic historical scoped PASS만 재사용하며 full mission false 보존. W08 전이 아님.

## W09 — Ch14 chapter-local 및 vendored Ch12 영향 감사

과거 6c458e3... 대비 Ch14 top-level 15개 중 12개 동일(.dockerignore, dependencies, docker, fixtures, models, pytest.ini, python, requirements, ros2_ws, scripts, tests, vendor); README/docs/evidence만 변경. vendor/ch12/REUSE_MANIFEST.json의 19개 Git blob 전부 현 vendor와 현 Ch12 원본에 일치(19/19 각각). g07_env.sh는 vendored source를 설치하며 checkpoint 포함 없음. 기존 headless CPU Owner receipt blob 일치. 타 shared external inputs와 raw archive 재해시는 미완료, Gazebo 마지막 feedback 누락, pause NOT_RUN, GUI NOT_RUN, locomotion NOT_ACCEPTED, 모델 권리 HOLD 보존. 기존 실행 전체 반복 대신 미해결 범위만 검수.

## 종료 및 후속

N04 HOLD 유지. 원격 지원 경로 및 해당 정확한 실행 범위의 적격성 확인 후 W07 Wheel → trusted locomotion replay → ROS → H05. W08/W09의 이번 Git identity 결과는 후속 source impact 증거로 재사용한다. 원고 전문/실제 원본 및 승인된 fresh OS가 필요한 기존 A01~A08 변경 없음. 110행 Matrix와 원래 pending, FAIL/HOLD/RED/NOT_RUN 이력, Ch10 범위 한정 인수/출판 보존. 이번에는 코드/검수기 신규 실행, CI dispatch, 학습, 과금, main/reader 변경 없음. 새 runtime PASS 0. 실제 지원/권한 확인 전에는 정적 검수와 실제 검수를 혼동하지 않는다.

기계 판독 receipt: BOOK_WSL2_R03_N04_RECHECK_AND_STATIC_IMPACT_RECEIPT.json.
