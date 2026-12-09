# W08 자산 준비 CI 성공 및 독자 설치 경로 검토

CI 48228656314 성공, 37초. Archive 16249082406, SHA256 5ffda43c0c3573770ce86aa563a3646a77fc975f7e31bae5b08bdddcd20dbfdd, 내부7/7. 고정 94개 자산 97,439,027 bytes: 23 raw exact, 71 LF→기존 CRLF exact, 재조회94/94. 두 receipt의 canonical path/size/SHA256 digest ec9d503d1d2bba0e6e017e166a153d10537d95ad5955d494b184b3b6b4630281, 권위 Git lock 독립 계산과 일치. 7개 단위 및 부정 테스트 PASS. Lock blob 4a5b50dbb7aafa1ec1a1787d5ebcab278b3a6326, runtime v53 source407/407 Git blob 동일, reader helper만 추가. 원본 바이너리/모델/가중치 변환·배포 없음.

추가 정적 발견: 13.5 준비4의 기본 venv와 13.6/13.8 build가 요구하는 경로가 다르며 13.6 sparse에 기존 pip-freeze가 빠져 있었다. 관련 가이드의 export와 경로를 수정, Ch10 #123 최신 범위 한정 종료 반영, 12.8 guide에 사용자 승인 A04 진단 RED 범위를 명시. 실제 fresh 8-package install/audit와 pinned BT deb availability는 미검수이므로 신규 사용자 명령 배포 전 CI 우선.

W07 H05는 기존 실제 evidence + DDS CI2/2(13/13 raw) 범위 JOIN 완료. 12.4 exact512 학습 미실행, 원고 A02·필수 범위 A03·공통 종료 복구 A04·모델 권리 HOLD 그대로. W08 독립 준비는 가능하되 W07 전체/책 전체 승인 또는 W08 실제 실행 전이는 아님. Owner path_not_allowed/별도 SentinelX supported admission HOLD, 우회 없음. 다음: W08_READER_INSTALL_CI_ADMISSION. 사용자 추가 실행 없음.
