# W08 D07/D08 현행 소스 동일성 및 실행 승인 준비

## 완료한 읽기 전용 작업
- 기준 9b5a218141ad6a893365e3cc7deb6d9797ccf9d4; CI e32391299dac032120ddf31e45ae29d2cbdc9e65, 48297834537. Git recursive tree truncation false. Ch13 CI sparse 하위 트리 8/8 일치. CI 독립 검수 결과 재사용 가능(외부 환경 동일성은 아직 미증명).
- 가이드 110/110 존재, ID 110 unique, matrix/index R0~R4 불일치 0. 직전 guide blob 대조 109/110 동일, Ch14.9만 기존 bootstrap SHA256 선검증 수정본으로 달라짐. 해당 metadata 갱신, 기존 원본/판정 유지. R0 inventory-only 70, R1 NOT_RUN 61, R2 NOT_RUN 24, R3 NOT_RUN 27, R4 NOT_RUN 107(지원 가이드 3 UNSET 별도). 전체 의미 검수나 필수 공백 완료로 간주하지 않는다. Ch06/07 shared tree 2/2 및 Ch10 runtime/QA tree 2/2 현재 일치.
- SentinelX ONLINE, agent 0.23.60, allowlist 32, script_run disabled, fetch trusted hosts 0, regular exec 600초. 기존 allowlist의 WSL 목록/uid/OS 조회 성공, Ubuntu 24.04.5 LTS WSL2 nonroot UID1000. GUI interactive session, run claim/owned process isolation 및 exact task admission 미확보. 다른 WSL distro 존재는 fresh OS 증거 아님.

## 실행 승인 준비 (아직 실행하지 않음)
W08 독자용 Ch13.8 guide 및 이미 CI 통과한 verify_w08_reader_basic.sh 재사용. 실제 설치는 일반 독자 명령을 사용하고 CI root /work 전용 harness를 Owner에 그대로 사용하지 않는다. 먼저 별도 W08 scope 승인, 공식 지원 실행 경로, 고정 PIN/asset digest, unique isolated workspace, nonroot, 실제 의존성·lock·process·GUI/환경을 검증. 필요한 OS package 설치만 별도 명시적 승인, root 런타임/전역 kill/보안 정책 우회/기존 설치 덮어쓰기 금지. 현재 600초 regular exec 및 기존 계약 최대 1200초 내 실제 지원 제한에 따라 단계 분리. 정확한 native 경로 및 runner 실행 적격성 확인 이전 dispatch 금지. Basic 1회만 수행하고 10개 gate 및 safety/stop/cleanup, 원본 SHA manifest 독립 JOIN. 이전 W07 거절 요청을 우회하지 않으며 기존 Ch10 승인을 자동 승계하지 않음.

## W09 필수 공백
Ch10 4개 기존 evidence directory는 현재 허용 file read roots 밖; 해당 원본에만 한정된 공식 읽기/export 또는 사용자의 원본 제공 필요. Ch14.9 Owner evidence.tar.gz (3,155,152 bytes, SHA256 ff05c8c7c83808ecd24709d6c766c2abbff48ba0fd70f43d33243a40bd342568) 재회수 필요. 출판사 3교 PDF 연결 Drive exact-name query 결과 없음; 원본 첨부 또는 승인된 접근 필요. 공개 저장소에 private 자료 미반영. R04 후보 Ch03.4 실제 Gazebo GUI/clock→정상 종료→Ch03.5 RViz collision GUI, 동일 host 순차, 독립 PID/start-time, transport/window/ROS graph 및 다음 실습 결과; observer/경계 적격성 미확보로 아직 미실행. A07 fresh/approved isolated WSL2 OS 실제 검수 별도 필요. W10 A01~A08 기준 보존. 신규 제품 변경/CI/actual/유료 자원 없음. 

다음: W08_D08_EXACT_NATIVE_ADMISSION_AND_W09_REQUIRED_RAW_EVIDENCE_JOIN
