# W08 필수 신규 독자 자산 준비 결함 — LF/CRLF

공식 upstream 고정 commit d010212c3f5c9e6e5542ada61cfdacc19b00f775 tree dcb386cd0e3a47c9be5c4cf9e568c5e7b39f8ba2, truncated=false. Lock 94 경로 모두 존재, Git blob size 일치23/불일치71. 6개 원격 원문 UTF-8 독립 SHA256과 CRLF 복원 해시 비교: deploy/config.py, deploy/console.py, robot_model/go2/go2.xml, robot_model/go2/assets/foot.obj, LICENSE, tested_policies/arm_moving_clock/params/agent.yaml 모두 raw 불일치/복원 일치. 첫 deploy/config.py 856→886 bytes. 기존 가이드의 raw byte 검사로 신규 독자 설치가 첫 파일에서 차단될 수 있음. 전체 94 실제 재확인 전 71개 모두 확정하지 않음.

수정: 기존 lock/hash, frozen runtime 407 소스와 모델 바이너리 변경 없음. Ch13/scripts/prepare_locked_upstream.py 일반 독자 명령. raw 정확 일치 우선; 지정 텍스트 확장자, UTF-8, LF only, 길이 및 SHA256 exact 조건에서만 CRLF 복원. 기존 디렉터리 검증 전용, 부분 결과/기존 파일 보존. CI unit + 실제 공개 pinned94 다운로드 및 재조회, receipt만 upload. 모델 실행/학습/배포 없음. 원격 Owner 자산 read path_not_allowed 유지; 우회 없음. W08 공식 stage transition 없음, W07 최종 gates 보존. CI 결과 전 배포/합격 미확정.
