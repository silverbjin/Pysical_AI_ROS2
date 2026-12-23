# R28 CLOSE04–CLOSE05 — 최종 공개 배포 및 종료 Receipt (2026-12-23 KST)

## 결론
**R28_COMPLETE_SCOPED_PUBLICATION_VERIFIED**. 저자가 직전 CLOSE03 보고의 Q1(최종 후보 742c8e8 독자 main 반영, G07 공개 Release 생성, 실제 공개 경로 확인 후 R28 종료)을 선택하여 정확한 후보의 별도 공개 승인을 부여했다. [CLOSE03 최종 범위 인수 보고](R28_CLOSE03_FINAL_SCOPE_ACCEPTANCE_REPORT_20261223_KO.md) 및 기존 R27 저자 범위 한정 인수, R28 실패/제한 사항을 계승한다. 새 기능·성능 개선·전체 실습 재실행 없음.

## 승인 범위 및 실제 공개 형상
- 동결 local candidate `742c8e870f1179d3d23940d8a24efe6ed557dc2c`, exact tree `2d265ff2c6eaafb9e8d0a7250b02a2bab79ddfe3`, clean; path count 2105; raw git ls-tree -r -z SHA256 `7917fb1c41e89a2617a5c2dd827f0cab2a05f81d3f6713776f6c8c52ba3946db` readback.
- 기존 독자 main `084c967bffa01f4690fc0c78b39ff39f116a0441`. 후보의 비공개 구성/검수 이력을 실수로 공개하지 않도록 기존 공개 main만 부모로 하고 동결 tree를 그대로 사용하는 새 publication commit을 만들었다. 공개 commit `c3ff0563184a0db6eaf9aa4baca827449ce3c742`, parent는 기존 독자 main 단독, tree와 2105 paths 및 raw manifest SHA256 완전 일치. 후보 commit 자체를 공개하지 않았으며 source/model/config delta 0. force push 없음.
- 공개 main 및 lightweight tag `book-ch01-ch14-v1.0.0` atomic non-force push 성공, 두 ref의 SHA 동일. GitHub connector 독립 readback reader main 일치 및 visibility=public 확인.
- 개발 main `34df56bfec11897bdf667d519347f88450c2994b` 변동 없음. 개발/독자 저장소 visibility 설정 변경 없음(현재 두 repo public; 개발용 Private 전환 미승인/NOT_RUN). 실습 자료의 새 공개는 독자용 repo의 승인된 2105-path tree로 한정.
- https://github.com/silverbjin/physical_ai_ros2/tree/c3ff0563184a0db6eaf9aa4baca827449ce3c742
- https://github.com/silverbjin/physical_ai_ros2/releases/tag/book-ch01-ch14-v1.0.0

## G07 공개 자산 및 실제 독자 취득 검수
- 기존 저자 승인된 원본 2,272,024 bytes, SHA256 `c8defc1a154c3d0ec92ddd3a7fbd70f8d3b012dc21d375acde9f5c5f9be9641d` 그대로. 새 모델/학습·재포장 없음. 소유자 보존 파일에서 SHA256 재확인 후 draft Release 단일 asset 업로드, authenticated draft download exact hash 확인, draft=false 공개.
- Release asset ID 927506692, name `ch14-g07-original.zip`, 최종 isDraft=false, isPrerelease=false. 공개 URL https://github.com/silverbjin/physical_ai_ros2/releases/download/book-ch01-ch14-v1.0.0/ch14-g07-original.zip
- 새 independent anonymous 환경, Git global/system config와 credential.helper, prompt, GH/GITHUB token 비활성; curl -q 사용, 인증 헤더 없이 HTTPS actual download. HTTP 200, exact 2,272,024 bytes, exact SHA256 일치, ZIP 24 entries, CRC test PASS. 이전 23/23 member hash 증거 계승; 새 학습 또는 전체 G07 실행 NOT_RUN. 기존 HTTP404 및 이전 HOLD 기록은 역사로 보존. 실제 공개 route 확인으로 기존 G07 공개 취득 공백 해소.
- anonymous git fetch main/tag exact publication commit; git tree 및 raw manifest hash 완전 일치. 110/110 authority guide paths, 7/7 alias blob identity, 14/14 chapter README paths. 공개 raw content 다운로드 및 Git blob 대조 14/14: README.md, BOOK_ERRATA_KO.md, BOOK_READER_GUIDE_INDEX.json, Ch13 13.2/13.3/13.4/13.7/13.8/START_HERE, Ch14 14.4/14.5/14.8/14.9/asset acquisition. 전체 110개 본문 anonymous HTTP 다운로드를 수행한 것으로 집계하지 않는다. 공개 저장소 진입점과 수정 범위의 실제 공개 readback 확인.

## 종료 판정 및 제한
- CLOSE04 explicit owner publication approval recorded; CLOSE05 reader main/tag/asset published, public independent readback PASS; P09 scoped publication complete. P10 개발 저장소 Private 전환 별도 미승인, scope 밖 NOT_RUN.
- Ch01~Ch12 기존 범위 한정 증거 계승; Ch13 구성 요소 기반 기본/통합 Level2 선택 심화, Ch14 n 검출·parameter·swap terminal 기본/교체 후 s fresh DDS 선택 심화. CLOSE03 Ch14 단독 CLI 검수 기능 PASS와 cleanup caveat, Ch13 이전 10/10 및 R08 5/10 FAIL, Ch14 G04 post-swap timeout 및 기존 300ms freshness/안전 기준 그대로. 기존 FAIL/HOLD/RED/NOT_RUN 삭제·전환 금지.
- 출판사 [추가 교정 지시](R28_CLOSE03_PUBLISHER_SCOPE_DELTA_20261223_KO.md) 보존(10개 위치), 실제 발송/수정 조판 PDF 반영 확인 NOT_RUN. 원고의 전체 필수 참조 신규 전수 0오류 선언이나 전체 독자 환경 재설치/새로운 종단 실행 인증이 아님. 기존 저자 승인 범위로 출판용 개발/검수·공개 업무 종료. 출판사 실제 교정 반영은 이전 결정대로 별도 작업.
- R28 최종 배포 결과를 성공으로 기록하고 추가 신규 개발, 반복 전체 검수, 자동 추가 Gate, 개발 main 병합을 시작하지 않는다.
