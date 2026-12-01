# 최종 도서 코드 배포 범위 — 사용자 기술 인수 완료
기준 main adce72ae049598324c49b94bbb8327b1895226c8. Ch01~Ch15 15/15 tree 보호. Ch14 Owner 4/4, Ch15 Owner 9/9 scoped historical; Ch01~Ch13의 상세 검수는 각 기존 챕터 기록을 참조하며 일괄 신규 PASS로 바꾸지 않는다. Ch16 G00~G08 scoped PASS, G09 Linux CI L0~L2 신규 wrapper PASS ([receipt](../evidence/g09_v4_receipt.json)); Owner O01~O07 7/7 PASS ([최종 승인](reports/G09_FINAL_OWNER_CLOSEOUT_KO.md)).

## 학습 및 설치
[Ch16 README](../README.md) · [Owner 실행](OWNER_ACCEPTANCE_GUIDE_KO.md) · [16.1](LAB_16_1_GUIDE_KO.md) · [16.2](LAB_16_2_GUIDE_KO.md) · [16.3](LAB_16_3_GUIDE_KO.md) · [16.4](LAB_16_4_GUIDE_KO.md) · [16.5](LAB_16_5_GUIDE_KO.md) · [16.6](LAB_16_6_GUIDE_KO.md) · [16.7](LAB_16_7_GUIDE_KO.md) · [16.8](LAB_16_8_GUIDE_KO.md).
기능 PIN 20683938537bcc6c2a5bfb2a5bcdae5c1e4d8b8d, bootstrap SHA256 407a4ec37729cf73616a7f12e11647370402e9a0d71184b1988dfcf0eb2619fd. 보고서·가이드 commit은 기능 PIN과 별개; runtime diff 금지. [정오표](MANUSCRIPT_ERRATA_KO.md), [권리 원장](ASSET_RELEASE_REGISTER_KO.md), [추적성](../evidence/release_traceability.json).

## 배포 결정
- 로컬 검수 완료 범위: Ch16 신규 4 packages, source/test/scripts, guides, 정제 evidence 및 신규 primitive SDF. 공개 출판 권리 미확정; final tag 없음.
- 제한/제외: Ch13 native 94 assets, Ch14 제한 모델/COCO 원본, raw MCAP/RGB/IMU 원본 및 private Owner 로그·개인정보. 기존 자료의 원본 재배포 금지.
- 전체 물리 pick/return/place, physical F01, native 전체 TF, 실물 로봇, 실제 VLA, 다양성/일반화 성능은 신규 검수 범위 아님.
- 사용자 O01~O07 승인 완료, PR #211 main 병합 승인. 실제 병합 상태는 [PR](https://github.com/silverbjin/Pysical_AI_ROS2/pull/211) 참조. 기술 인수와 출판 승인 분리. PUBLICATION_HOLD. 기존 155-file manifest는 역사적 문서 PIN의 스냅샷이며 현재 HEAD 전체 manifest 아님.
