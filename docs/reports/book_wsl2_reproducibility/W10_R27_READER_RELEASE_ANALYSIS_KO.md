# R27 독자용 Release 문서·의존성 감사 및 개편 설계
기준일: 2026-12-12 KST. 개발 기준 a91f72e64ed9028a2b70c9718b20ec4046f5aa6b; 독자 main 084c967bffa01f4690fc0c78b39ff39f116a0441. 권위 검수본 110행과 기존 기술 성과를 계승한다. 저자 86건 문안 승인 유지, 출판사 실제 반영은 별도 확인. 이번 단계는 분석/설계이며 제품 코드 변경, 독자 main 변경, Release 발행, A08 인수 없음.

## 1. 실측
- 개발/독자 각 110/110 권위 가이드 전문 확보. 개발 110/110 reserve Blob 일치. 독자 34 동일, 76 상이. 별도 Ch06 E2E 지원 문서를 포함하는 파일명 패턴은 111개.
- 루트 및 14개 장 README, 2개 별도 지원 문서 포함 총 개발 127/127, 독자 126/127 읽기 성공. Ch14/docs/READER_ASSET_ACQUISITION_KO.md 독자 main 404.
- 독자 현재 29,547 blobs. 개발 URL 포함 가이드 독자 38개/72행, 개발 34개/51행. README 및 별도 지원 문서 포함 독자 41개, 개발 37개. 내부 검수 관련 키워드 독자 67/110, 개발 95/110. 기계적 키워드 검사이며 전부 삭제 대상이 아니다.
- 독자 가이드 분량 8~666행, 개발 12~652행. 독자 Ch14 README 228행, Ch05 16행. 두 저장소의 단순 코드 fence parity 검사 이상 없음(문법/실행 전수 PASS 아님).
- 개발 2,995/2,995 보존 후보 전체 비절단 Git Tree Blob 대조. 2,944개 비바이너리 suffix 후보 실제 raw 바이트 재해시 일치(첫 924선정 중 UTF8 914, 후속 803 및 1227로 10개 재검사 포함). CP949 12개 원본 동일. 51개 바이너리 suffix 후보는 Tree Blob 확인만, 전수 바이트/권리 검사 아님.
- 924개 초기 그래프 대상 중 914 UTF8 본문 기반, 이후 CP949 10개 원본 복구. 64 package.xml 파싱, 57 unique local package names. 110/110 가이드 정적 연결, 직접 합집합 2,421, 전이 도달 2,517, 연결 38,581, ci 49/123, 준비 기록 27/27. 직접 outside 후보 28, transitive outside 후보 103(섹션 ID/생성 파일/과거 기록 포함). 추가 2,030 텍스트 조회/경로 검사(재검사 포함), 본문 전부를 동일 전이 그래프로 통합하지 않았음. 완전한 동적 의존성/권리/최종 Allowlist PASS 주장 금지.
- 개발 110개 가이드의 reserve 밖 Markdown 링크 4건, README/별도 지원 포함 8건. 독자 가이드 2건, 추가 문서 포함 5건. 이는 보존 후보 대비 누락이지 실제 GitHub 404 개수 아님.
- 감사 자료: BOOK_READER_RELEASE_ALLOWLIST_DISPOSITION_R27.json (2,995 exact paths, 110 guide mapping, 7 proposed rename mappings, disposition definitions). 이전 원장/실행 증거 보존.

## 2. 챕터별 현황
| 장 | 권위 가이드 | 독자와 개발 Blob 상이 | 독자 개발 URL 문서 | 독자 검수 용어 문서 |
|---|---:|---:|---:|---:|
| Ch01 | 7 | 2 | 3 | 7 |
| Ch02 | 8 | 5 | 1 | 0 |
| Ch03 | 9 | 6 | 0 | 3 |
| Ch04 | 7 | 3 | 0 | 2 |
| Ch05 | 6 | 4 | 1 | 1 |
| Ch06 | 7 | 7 | 5 | 4 |
| Ch07 | 7 | 7 | 3 | 6 |
| Ch08 | 8 | 4 | 1 | 3 |
| Ch09 | 8 | 8 | 7 | 7 |
| Ch10 | 8 | 8 | 8 | 5 |
| Ch11 | 7 | 3 | 1 | 1 |
| Ch12 | 8 | 1 | 1 | 8 |
| Ch13 | 11 | 10 | 4 | 11 |
| Ch14 | 9 | 8 | 3 | 9 |
| 합계 | 110 | 76 | 38 | 67 |

## 3. 실제 독자 문서 문제와 수정 기준
- 루트 README는 장별 링크 제공이나 최초 clone/build/실행 진입 경로와 정오표/라이선스/모델 취득/문의의 일관된 안내가 부족. 독자 root tree에는 BOOK_ERRATA_KO.md 및 LICENSE_POLICY_KO.md가 없음. 전체 권리를 root BSD로 덮지 말 것.
- Ch02/README.md 30~39행: 작성자 PR 개설/병합 순서, 과거 미검수 문구가 독자 안내에 남음. 현재 검증 범위로 바꾸고 PR 기록은 개발 원장에 보존.
- Ch13/README.md 1/35행 두 H1, 3~5행 수정 교재/과거 시연, 15~25행 변경·검수/용량 보고, 45~46행 과거 evidence 링크. 독자용 기본/심화 분리 및 통합된 장별 목차. 전체 자동 운반 성공 주장 금지.
- Ch14/README.md 228행, G01~G09 상세 개발 보고/인수 링크 혼재. CPU 기본·정책 연동 선택/실제 하드웨어 미검수와 모델 취득 경로를 전면 배치; 내부 보고는 공개용 한계 요약.
- Ch08/8.7 원본 PPO 0/10 성능 FAIL, 10회 평균 최종 거리 0.432753m 보존. 기존 CI/Artifact 번호를 독자에게 필수 실행으로 제시하지 말 것. 평가 파이프라인 실습과 실패 분석 분리. RGB 녹화 미지원 유지.
- 최신 Ch06/6.2 50행의 존재하지 않는 audit_solver_config.py는 이미 명시적으로 대체된 경로; 배포 실습 명령으로 부활시키지 않는다. Ch13/13.8 지원 문서 220~221행 ch13_my_freeze.json은 앞 명령에서 생성하는 파일. install/setup.bash, .venv, my_*.json/PNG 등 생성 산출물은 소스 누락 아님.
- Ch13 기본 시작 가이드 개발 저장소 clone URL 및 내부 W08 보고 링크: 독자 main clone, 공개 범위 요약으로 변경. 27개 실제 준비 기록 보존/공개 적격성 확인. Ch14 G07 취득 가이드 내부 R22 Receipt 링크: 공개 URL/크기/hash/검증 범위만 제공. 실제 URL은 승인 후 R28 검증, 가짜 URL 금지.
- ci/ 일괄 제외 금지. Ch06 MoveIt overlay와 두 patch 및 stage script, Ch07 계획 실습 실행기 및 참조 fixture 등 필요한 전이 경로 유지. 49/123 초기 정적 도달 파일 외 74개는 비도달만으로 삭제 금지.
- Ch13 test_moveit_time_adapter.py, tests/test_section_13_4_verifier.py의 과거/fixture 경로 후보, 추가 파일에서 식별된 이전 ci 스크립트 명칭 등은 reader 필수 실행인지 테스트/설명/생성 경로인지 구분해 adjudicate.
- CP949 소스는 원본 Blob 유지. Markdown UTF-8 통일. 실행 소스 인코딩 일괄 변경 금지.

## 4. 문서 표준 제안
루트 README: 도서명/이 저장소 용도 → 지원 환경/최초 설치 → 독자 main clone → 장별 목차 → 정오표/모델 취득/라이선스/문의.
장 README: 학습 목표 → 사전 조건 → 장 공통 설치·빌드 → 번호별 실습 표 → 필수/선택 범위 → 공통 종료/문제 해결 → 이전/다음 장. 실제 코드/실습 상세 중복 금지.
번호 가이드: 제목(장·절 번호/책 제목) → 목표와 제공 범위 → 사전 조건/필수 자산 → 작업 디렉터리·환경 → 터미널별 명령과 설명 → 관찰/성공 기준 → 정상 종료/안전/복구 → 문제 해결/선택 심화 → 다음 실습/장 README. 실행 명령은 그대로 또는 영향 검토 후 최소 수정. 일반적인 검수 ID, 내부 host/path, CI run, 원본 로그는 개발 전용; 기능 한계/실패 의미/권리·안전 설명은 유지.
파일명: 기존 다수 형식 LAB_<장>_<절>_GUIDE_KO.md 유지; Ch13 13.6/13.7/13.8의 특수 이름을 canonical로, 3개 지원 문서와 별도 Ch06 E2E를 SUPPORT_*_KO.md로 제안. 일괄 rename 전 전체 incoming 링크·책 QR/기존 링크 참조와 필요시 호환 stub 검토. 110 ID 불변(107 번호+3 지원).
링크 정책: 사용자 실행/clone/코드 링크는 silverbjin/physical_ai_ros2 main 또는 같은 저장소 상대 링크. 개발 Actions run/issue/artifact를 독자 repo로 기계적 치환 금지(존재하지 않는 링크 생성); 필요한 기술 증거는 공개 요약으로 대체. 공식 외부 pinned 소스/권리 링크 유지. G07은 실제 고정 Release URL 확인 후 안내.
공개 제외 원칙: 생성 build/install/.venv/log, 불필요한 역사 개발 보고, 초안 .draft/.gpt/.gem/.ok/.error 등은 의존성 확인 후 독자 현재 tree에서 제외 후보; 원본 이력은 보존. 이미 공개된 과거 commit은 현재 tree 제외만으로 삭제되지 않음. 민감정보 발견 시 별도 권한/절차 없이 history rewrite 금지.

## 5. 이후 작업 계약
R27-RD01: 110 가이드의 문서 표준/명칭과 실제 명령 비교, 변경 명세/개편 시범(Ch01, Ch06, Ch13, Ch14).
R27-RD02: 전체 전이 그래프의 미판독/동적/외부 경로 판정, package resource/glob/entrypoint/relative/import/공식 자산 경로 폐쇄 및 개발 workflow 분리. 2,995 행 disposition을 최종 포함/직접취득/생성/선택/비공개/권리 HOLD로 확정.
R27-RD03: 개발 검수 최신본에 110 가이드/15 README 일괄 개편, 정오표 및 공개 지원 문서, 상대 링크/reader main 링크, Ch10 기존 병합 충돌 보존, source/runtime SHA 비교. 110 guide IDs와 실행 계약 유지.
R27-RD04: 최종 후보 path→blob→권리/취득근거→guide 의존성→검수 증거 매핑. 로컬 참조 및 anchor 0 broken, 개발 repo URL 0 reader-visible, 문서 구조 110/110, 필요한 변경만 설치/실행 검수. 최종 reader tree를 A01~A07과 연결.
A08: 사용자 최종 고정 SHA/범위 인수와 별도 배포 승인. R28: developer main 병합, reader main 선별 반영, G07 실제 Release/readback, 종료 원장.
제한: 기존 기술 증거와 승인된 배포 정책 보존. 실제 계약 및 일부 모델/mesh/결합 코드 권리 미확인. 출판사 반영은 병행하고 내부 문서 작업을 중단하지 않는다. 신규 CI/시뮬레이션/학습 없음. 이번 분석은 최종 allowlist 또는 전체 동적 폐쇄 증명이 아니며 main/reader 변경 없음.
