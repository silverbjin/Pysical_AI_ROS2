# R28 CLOSE02 — 최종 교정본 참조 및 독자 가이드 변경분 검수 (2026-12-23 KST)

## 결론
**BLOCKED_BY_REQUIRED_READER_LAB / CLOSE02 부분 완료.** 기존 R27 A08 범위 한정 인수 및 R28 CLOSE01 권위를 계승한다. 기존 코드 동결, 원고 교정 적용 기준, 범위 한정 증거 재사용. 최종 배포·main 병합·G07 Release 생성·Private 전환 미승인 상태 유지. 최종 수정 조판 PDF 미확보. 새 전체 책 실행 검수 또는 성능 개선을 수행하지 않았다.

## 기준 형상 및 자료
- 개발 main: `34df56bfec11897bdf667d519347f88450c2994b`
- 개발 검수 브랜치 인계 HEAD: `32a2031523e134032a81560a861e064964816e5e`
- 독자 main: `084c967bffa01f4690fc0c78b39ff39f116a0441`
- 기존 local working candidate: `39c627ae7e49dde3f90d88f14b73e83eaff3f676`, tree `1071ca515ab05d2a8269828b95b1346b24fb1038`, 2105 paths, clean.
- 기존 manifest SHA256 `92980ab8443ca8f3a5d3cdaaf4579f50e56ea5469386cb9a677dd7490ea0d67b`, local reconstruction equal; existing bundle SHA256 `71fc59550e5f662342e1b5af4e1cf068a3519f73b855f246becf1fd47d5ebd2f`.
- 3교 PDF 552쪽, 첨부/프로젝트 복사본 동일 SHA256 `9a50af6f02aea5f08950b7e30f3c523a941d120c189d3c96fa430fd74ce0514c`.
- 최종 전체 교정 TXT SHA256 `0546847c0630bbbd7f62887496c5b335ef2c1cdaa846e9916f2c6166cde624fa`; 001~347 및 A01~A25, 총 372 번호(340~342 통합). 최종 전체본을 권위로 적용. 차이 교정본 헤더는 기존 347 적용 기준 173 변경+25 추가라고 명시; 파일 본문 전체/hash 미검증, 중복 적용 금지.
- 기존 최소교정 DOCX 54건 SHA256 `2f17683b0e82668656af697fceb992e3e979379a757f92e9e1990f698b73d128`; R26 62건 DOCX SHA256 `edcc054c8182366222209772bc743d6245892cd13a8204854a122015beb2b5be`; 이전 버전으로 보존, 최신 전체본과 합산하지 않음.

## 실제 readback 및 변경분
- SentinelX 연결 / Ubuntu-24.04-BookQA 읽기 전용 명령 실행 성공. 초기 shell quoting 때문에 git repo false error가 있었으나 git -C로 확인 회복. 기존 r08 후보 및 bundle 보존.
- CLOSE01 123개 audited path delta(66 수정/6 추가/51 제외) 현재 Git blob 및 제외 상태 123/123 일치. 대상 독자 가이드·README에서 제외된 51개 파일 basename 직접 참조 0건 (간접 의존성 또는 전체 문서 의미 검증과 동일하지 않음).
- 권위 가이드 인덱스 110/110(107 번호 절+3 지원), 7/7 alias 경로 존재, 14/14 챕터 README. 과거 모든 자료의 실행 증거 재사용은 기존 원장 기준이며 이번 신규 실행 PASS가 아님.
- 별도 로컬 문서 전용 후보 commit `0e1cacdf361a1b79dc6a0264bb77fa357bec645a`, tree `49861a9d4a0a712c109308411d6810fe7905ec99`, 2105 paths, clean. 기존 candidate clean 유지. 5개 Markdown, +9/-5행, 변경 코드펜스 0, non-doc delta 0, git diff --check PASS. 신규 candidate에 대한 전체 실행 재검수는 NOT_RUN.
- GitHub 재적용용 변경분: [R28_CLOSE02_EDITORIAL_GUIDE_DELTA_20261223.patch](R28_CLOSE02_EDITORIAL_GUIDE_DELTA_20261223.patch), commit `b33481a69c7e63c246ed62ef4fef75f040d67487`, exact content readback PASS, blob `6c587c507cae96cb36e8c02cc4b1112bd58e1e66`. 아직 독자 main 게시하지 않음.

|파일|수정|
|---|---|
|Ch07/docs/LAB_7_7_GUIDE_KO.md|독자 root README 설치 진입점; 실제 계획 3개 범위 한정 성공의 설명|
|Ch13/docs/LAB_13_8_GUIDE_KO.md, START_HERE_13_8_KO.md|이전 10/10 성공과 R08 5/10 및 안전 종료 증거 미충족 구분; 동일 문서 바이트 확인|
|Ch14/docs/LAB_14_5_GUIDE_KO.md|교체 서비스 성공과 stale-rejected 실제 출력 구분, 기존 300ms 그대로|
|Ch14/docs/LAB_14_9_GUIDE_KO.md|교정 346의 CPU 벤치마크를 14.6의 실제 A/B/C 실행 가이드로 연결|

## 최신 교정본 직접 경로 대조 (상태 STATIC_PASS/REMOVED)
아래는 최종 TXT에 명시된 챕터 정규 경로 또는 explicitly named 14.9 guide만 대조한 결과이며 전체 원고의 모든 실행 계약, 그림, 앵커 및 실제 조판은 미검수이다.

|교정 ID|인쇄면|최종 경로|결과|
|---|---:|---|---|
|011|34|Ch02/ros2_ws|STATIC_PASS|
|022|58|Ch02/ros2_ws/src/my_robot_system/my_robot_system/count_until_server.py|STATIC_PASS|
|024|60|Ch02/ros2_ws/src/my_robot_system/my_robot_system/count_until_client.py|STATIC_PASS|
|051|127|Ch03/ros2_ws|STATIC_PASS|
|074|183|Ch06/scripts/audit_solver_config.py|REMOVED: 교체 전 코드에만 존재. 새 문안에서 삭제, 복구 불필요|
|159|243|Ch07/docs/LAB_7_7_GUIDE_KO.md|STATIC_PASS; 새로운 7.7 범위와 일치|
|336|507|Ch14/python/export_rl_policy.py, Ch14/docs/LAB_14_8_GUIDE_KO.md|STATIC_PASS|
|343|510~512|Ch14/docs/LAB_14_8_GUIDE_KO.md|STATIC_PASS|
|346|514|Ch14/docs/LAB_14_9_GUIDE_KO.md|STATIC_PASS; 14.6 벤치마크 링크 보강|
|A01|xxv|https://github.com/silverbjin/physical_ai_ros2|저장소 접근 확인; 최종 후보의 public 반영은 NOT_RUN|

직접 고유 로컬 최종 파일/폴더 8/8 존재. 교정 074의 삭제된 경로를 누락 오류로 집계하지 않음. 모든 원고 참조 0건 오류 또는 A03 완전 충족이라고 선언하지 않음. 나머지 독립 참조 및 실제 조판은 별도 확인 필요.

## 남아 있는 필수 독자 실습 문제(기존 원장 재사용)
- Ch13 Basic: D08 제한된 기존 성공 10/10, R08 현 후보 actual checks 5/10, terminal FAILURE, FUTURE_SOURCE:base/NAV_INPUT_TIMEOUT, 마지막 zero 관측·소유 프로세스 회수와 lock 해제 성공에도 정상 safe stop 완전 증거 미충족. R09 no-motion 진단은 대체 PASS가 아니다. 추가 최적화 및 blind rerun 금지. 기존 성공 profile/reader route의 정확한 재사용 가능성 확인 또는 저자 명시 scope 결정 필요.
- Ch14 14.5: model-swap service SUCCEEDED 기존 근거, Gazebo n 3/3 등 scoped prior evidence; s fresh R08 0/6, 고정 영상 R09 0/12 under 300ms, fastest 321.817104ms. 최신 tested host post-swap fresh output 미충족. 모든 CPU에서 실패한다고 일반화하지 않는다. 기존 freshness·timestamp·FP32 계약 보존. 성공이 확인된 지원 환경 또는 저자 명시 scope 결정 필요.
- G07: 승인된 기존 exact asset 권리 및 backup 재사용. 실제 독자 Release 공개와 익명 다운로드는 최종 별도 승인 단계, 현재 NOT_RUN. 이전 HTTP404 기록 보존. 권리 재심의 및 재학습 없음.
- 신규 실제 로봇/시뮬레이터 실행 0; 신규 CI 0; 새 학습 0; 코드/모델/안전 설정 0 변경. 독자 main 및 개발 main 미변경.
- CLOSE03 최종 release freeze/allowlist와 공개 전 A01-A08 인수는 보류. 신규 실제 성공 분모 없음. 기존 총 110 authority guide count는 전체 필수 실습 수 또는 신규 PASS count가 아니다.

## 재개 조건
기존 승인된 성공 경로를 실제로 확보할 수 있는지 좁은 범위에서 확인, 또는 두 실습의 교육 목표 변경에 대한 명시적 저자 결정을 받는다. 안전 기준을 낮추지 않는다. 기존 검수 결과는 유지하고 해당 두 필수 계약을 해결하기 전 최종 합격 및 배포하지 않는다. 수정 조판이 없는 경우 교정 지시 적용 기준으로만 판정한다. 추가 검수 프로젝트·성능 개선·전체 재실행을 시작하지 않는다.
