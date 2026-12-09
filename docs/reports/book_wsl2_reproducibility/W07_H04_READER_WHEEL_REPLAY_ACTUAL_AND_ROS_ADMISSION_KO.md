# W07 H04 실제 Wheel·Replay JOIN 및 12.8 정상 독자 ROS 검수 준비

기준 d617870f690c0240ff6cc013a3f82c2f7fa54ffe, 실제 source PIN f114714ec66b3bfdb3676512e39b8f849207eba7. 사용자 실행 완료. W07 수동 독자 검수, SentinelX 원격 실행 HOLD 보존.

- 2026-12-09 03:14:18Z 종료 rc0, raw folder w07-reader-wheel-replay.WfLaWVSo. 12/12 원본 digest와 manifest SHA256 재검증. 첫 읽기 전용 명령 prefix 불일치로 command_not_allowed, 기존 명시 allowlist의 nonroot sha256sum 사용하여 확인; 권한 변경 없음. 실제 wheel/manifest/두 ZIP도 별도 hash 일치. 
- Wheel 34945 bytes SHA256 b769789a28f9c2644f6bb60401ff8a18b77d0c02307b6bf9f193c8674f568bb2. 5 XML byte identity, 5 installed classes reset/step, observation 30/31/48/48/64, action12. 과거 wheel binary 동일성 및 GUI 반복 주장하지 않음.
- Locomotion 200/200 steps, 1 episode, reward 5.170422408829569, collision0, success0. CSV 전체 독립 재계산: finite core 200, sim .02~4.00s, z .37923876076032703~.4978178749421081m. 정상 추론 scope PASS, 학습 보행 성능 미주장. Goal load/정확한 NumPy provenance와 배포 권리는 HOLD.
- 12.8 정상 독자 guide 기존 checker를 그대로 사용. 기본 monitor-only MuJoCo의 48 obs, 12 정확한 관절명 set, published0 및 실제 수신 target0 관측 후 active MuJoCo/Gazebo 직렬 실행. 동일 trusted bundle과 reader workspace, ROS domain89 localhost, 실패 rc/graph/log 보존, 후속 중단. 정상 사용자 로컬 명령으로만 안내, 다운로드 대신 대화 inline block. SHA256 426ba4d12d9ef02c3fa625911fa557fcf5f794de8efc649cb55e7fbe5a40725b, bytes6091, Bash/AST PASS, monitor mock 5/5 (normal/target/wrong names/published/startup exit). 실제 ROS NOT_RUN. 기존 verifier Gazebo stop service timeout 예외 시 cleanup 누락 가능성 및 Gazebo pause/active wire exact mapping/fault/recovery gap 보존. 다음 실제 결과 JOIN 후 최소 부족분 판정; 광범위 신규 원격 runner 없음.
- 110행 Matrix 및 A01~A08 그대로, 기존 FAIL/HOLD/RED/NOT_RUN 보존. H05 HOLD, W08 미전이, main/reader 미변경, 신규 CI/학습/유료/원격 runtime0.

Receipt: W07_H04_READER_WHEEL_REPLAY_ACTUAL_RECEIPT.json.
