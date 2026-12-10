# W09 BookQA Ch06·Ch07 실제 검수 및 후반부 공백 연결

- 기준 HEAD: 032c696ec0a7ffd2f22335b20fea49d57ce9bcf2
- 실행 source: 280f456112674f3dedb5b331a3ccd5aa31d7486e; BookQA non-root, 기존 개발 배포판 변경 없음.
- Ch06: named FakeSystem 실행, 최대 관절 오차 0.005453 rad (기준 0.06), 5관절. 원본 RC1/종료 2초 시점 graph 5개 유지. 별도 관찰 6초/6회 graph empty. 정상 destructor, pose IK, Gazebo 물리는 미검수.
- Ch07: 3/3 패키지 build, G00 정적, 7.3 합성 ROS 이미지 3개 exact, G01 invalid 7종 거부. G02 실제 headless RGBD 40/40/40, pixel 4, 3D target 2, ready 1. R01 Windows 길이 실패와 R02 outer RC32 보존; inner RC0 및 31/31 host rehash, owned 7그룹 제거, late graph 5회 empty. G03/G04, GUI, transport 별도 검수 없음.
- Ch09: 1/1 build, URDF 12 joint/18 link, SDF 12 joint/4 friction. 신규 stance 미실행. Ch11 rosdep apt simulation 62 new/0 upgrade/0 remove, 실제 설치에는 로컬 관리자 인증 필요.
- Ch12: job_114b202f0dfc TIMEOUT 181.05초. 후속 범위 확인 로그/파일 없음, 해당 경로 프로세스 없음. 원인 미확정, 새 runtime PASS 없음. 기존 200 step replay 범위 보존.
- Ch13 docs only delta, 기존 Basic10/10 재사용; Ch14 runtime 하위 tree 동일, 원본/권리 HOLD. Ch10 기존 인수 범위 보존, 직접 old tree 조회 실패를 숨기지 않음.
- 출판사 3교: 6행 추가, 29/110 집중 검토, 81행 미완료. 원문/전체 PDF 커밋 없음. 상세 페이지/수정 권고는 receipt 참조.
- A01~A08 및 D07/D09 승격 없음. 원본 호스트 재해시는 offhost export와 다름. 신규 유료 리소스·CI 실행·제품 수정·main 병합·독자용 반영 없음.

다음: W09_BOOKQA_CH11_LOCAL_AUTH_INSTALL_CH12_ENV_TIMEOUT_CAUSAL_REVIEW_AND_REMAINING_REQUIRED_SCOPE

상세 증거: W09_BOOKQA_CH06_CH07_ACTUAL_CH09_CH12_GAP_PROOF_RECEIPT.json
