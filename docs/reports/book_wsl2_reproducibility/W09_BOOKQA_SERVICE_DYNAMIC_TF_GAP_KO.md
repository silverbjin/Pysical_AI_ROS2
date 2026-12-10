# W09 BookQA Ch02 서비스 / Ch04 동적 TF 필수 공백 검수

고정 소스 280f456112674f3dedb5b331a3ccd5aa31d7486e; 기존 성공 core/topic/action/static TF 재실행 없음.

## Ch02 실제 서비스
R01: 이전 빌드 install/setup.bash 부재로 실행 전 admission FAIL. 제품 기능 실패 아님. R02 별도 격리 빌드 두 패키지 25.7초, 실제 설치 모듈과 원본 바이트 일치 확인. Spawn robot_turtle 성공, 중복 요청 거절, /kill 후 재생성 성공, AddTwoInts 5+10=15 및 -4+2=-2 실제 응답 확인. 서비스 종료 후 기존 client는 5초 서버 탐색 제한으로 오류 로그를 출력했으나 process RC0이다. 전체 경과 7.16초(프로세스 시작/종료 포함). 로그 오류와 RC의 의미를 구분하고 성공이라고 오인하지 말 것. 원본 코드 변경 없음. 소유 그룹 정리 및 graph 복구. GUI 수동 시각 관찰, Ch02/2.5 별도 계산 서버는 미검수/미구현 범위.

## Ch04 실제 동적 TF
기존 CI observer 그대로 재사용, 설치 모듈과 소스 바이트 일치 확인. world→turtle_frame 실제 63개 및 고유 stamp 63개, 반경 2.0m, x/y span 3.307/3.458m, 최대 quaternion norm 오차 1.11e-16, 접선 yaw 오차 0.0007963rad. 원래 가이드의 35개 이상 및 오차 기준 충족. broadcaster/probe RC0, 그룹 및 graph 복구. RViz 수동 시각 확인/별도 listener 기준은 NOT_RUN.

## 이후
Ch09–14는 현재 110행 원장 기준으로 기존 성공 우선 재사용 범위를 검토했으나 신규 기능 실행은 하지 않음. Ch06/07의 43개 신규 apt 의존성은 로컬 인증 필요. 기존 raw 공식 읽기 권한 HOLD, 원고 23/110, W08 D07/D09 및 W10 gate 변경 없음. 사용자 승인 전 main/reader 변경 금지.

재개: W09_BOOKQA_CH06_CH07_LOCAL_ADMIN_INSTALL_AND_CH09_CH12_REQUIRED_GAP_SOURCE_REUSE_REVIEW
