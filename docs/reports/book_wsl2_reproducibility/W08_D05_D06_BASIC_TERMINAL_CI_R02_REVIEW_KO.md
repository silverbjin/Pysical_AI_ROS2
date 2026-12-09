# W08 D05/D06 R02 종료 독립 검수 및 D07/D08 전이

## 판정
Linux CI Level2 Basic 범위 PASS. Run 48297834537, job 148281839300, PIN e32391299dac032120ddf31e45ae29d2cbdc9e65. 745초. Artifact 16281882711 (14,909,801 bytes), ZIP SHA256 b3cb23debe1a332a34444a62a438da344750b6da8970d3f221e275079b88c673; API digest 일치, CRC PASS, 내부 86/86, 추가/누락 0. 이전 실패 원장 보존. 재실행 0, 신규 제품 변경 0.

## 독립 원본 검수
- source_sha.txt 및 basic/source_sha.txt PIN 일치, freeze manifest SHA256 및 scenario SHA256 일치. runtime stage 408 source/94 assets, 설치 감사 basic 75/reuse 24/navigation 45/BT 6 rows PASS, asset recheck PASS. affected parser/Basic pytest 41 passed. 실제 가이드 4개 block 비교: 증거 경로 치환과 case path 기록 외 차이 없음, Basic 1회, SE2=0. guide SHA 일치.
- controller GetParameters의 11개 expected/actual 값 일치, 고정 PIN 코드에서 BOOL/DOUBLE 타입 assert 및 최종 motion enable 이전 readback 확인. fixed curvature .25, ordinary .45, interpolate false, xy .015/yaw .06, collision true, forward only, stateless. full/legacy/SE2 변경 없음은 기존 D04 범위; full physical NOT_RUN.
- basic_result 기존 10개 key 전부 true, BT navigate/find/finish 순서 SUCCESS, worker joined. full_mission_success=false; pick/return/place 수행 주장 없음. 실제 final find 및 ramp crossing/contact PASS. goal error 10.804mm, yaw 0.021387rad, tilt 0.071266rad, CPU 47.566%, sim 68.02s, wall 89.471s. 이전 실패 최종 위치 368.646mm와 비교하되 단일 성공 실행이며 반복 통계 아님. 초기 gait-clock 병진 변위 해결 주장 금지.
- engine observations 3506행 및 stop 1061행 fault 없음, forbidden contact 예외 미관측; engine COMPLETED, normal shutdown true. terminal_to_settled 1.359s. 마지막 391개 stop 샘플(0.997 wall s, 0.78 sim s) vx/wz zero, max measured xy speed .010787m/s, yaw rate .115243rad/s, arm speed .003611rad/s, xy drift 2.962mm. 기존 stationary_ready source 확인; 완전한 매 physics step contact-pair 또는 독립 footprint clearance 재구성은 아님. native joint violation .000521636rad 유지. pick_physics의 INVALID_OR_INCOMPLETE_PHYSICS_EVIDENCE FAIL 보존: Basic에서 grasp/hold 미수행, Full 성공 승격 금지.
- launch exit 0, 11 clean children, camera/RX/upstream join, bag closed (MCAP header/footer 확인, full bag message decode 미수행), telemetry write error 0, before/after/final residual PASS, 동일 boot, owned stack 0, lock free, guide/residual exit 0.

## W09 / D08
기존 Ch10 scoped L4 유지, 원본은 허용 읽기 경로 밖; Ch14 Owner 원본과 private proof 미회수; Ch06/07 tree JOIN 14행 공유 근거 유지. Ch13/13.8 한 행만 R2 scoped PASS 갱신. R3/R4 NOT_RUN, 110행 전체 의미 대조/증거 JOIN 미완료. 현재 SentinelX DESKTOP-4B51LPI ONLINE (0.23.60), allowlist 32, script_run disabled, trusted fetch hosts 0, regular exec max 600초, 기존 W08 별도 task-specific admission 미확보. 기존 admission contract의 지원 경로·승인 reference 없이 실행/우회하지 않는다. 현행 대표 GUI→종료→다음 실습 및 fresh/approved isolated WSL2 OS 미실행. A01~A08 원계약 유지, W10 HOLD. main/reader 신규 변경 없음, 신규 유료 자원 없음.

다음: W08_D07_REQUIRED_GAP_JOIN_AND_D08_NATIVE_EXECUTION_ADMISSION
