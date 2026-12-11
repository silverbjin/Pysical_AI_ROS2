# W10 R25-P — 권리 결정 및 출판사 교정 전달 패키지 (송부 전)

2026-12-11 KST. 기준 add23190b8fce1acd1e941f8e2a7573c66283c86. 저자 승인 R24~R28 실행 절차에 따른 준비 자료. 본 문서는 배포 권리 승인서가 아니며 출판사에 송부하지 않았다. 권리 승인, 수정 교정본 확인, A08 최종 인수 및 실제 release는 별도.

## 1. 저자/출판사 결정표

| 대상 | 출처/근거 | 최소 결정 및 증거 | 현 상태 |
|---|---|---|---|
| G07 exact ZIP (2,272,024 bytes) | CI 45763347165 artifact 15090667475, source 21d4281f825ed23938a399377b29bad5252fde25; 신규 저자 소스 유래 PPO smoke | ZIP 내 23개 파일별 권리 및 Ch12 원저작권, 제3자 모델/코드/자료 포함 여부, dependency notice, 배포 범위 및 적용 라이선스 승인; 기존 11 payload 유지 | 저자 제공 SHA 2/2 일치, 별도 백업 미확인; 공개 배포 HOLD |
| Ch11 재사용 9개 / Ch12 재사용 19개 | Ch14/vendor/ch11_g08/REUSE_MANIFEST.json 및 Ch14/vendor/ch12/REUSE_MANIFEST.json, 기존 고정 source 9431fb535ce7a51416c19c4395fb2ba3fabdad40 | 저자가 보유한 권리 및 출판 계약 범위 확인; 코드 사용/수정/재배포 조건, 저작권 및 의존성 notices 명시 | OWNER_RELEASE_REVIEW_PENDING |
| Ch12 G08 파생 manifest 4개 항목 | Ch14/vendor/ch12/G08_REUSE_MANIFEST.json (9+19에 단순 합산 금지) | 파생 코드 원저작권 및 라이선스 검토 | HOLD |
| Ch13 upstream 94개 | iit-DLSLab/locomanipulation-teleop-isaaclab d010212c3f5c9e6e5542ada61cfdacc19b00f775; lock root BSD-3-Clause, 별도 자산 notices 미확보 | 공식 원본 직접 취득, 라이선스 조건 준수, root와 모델/weights 권리 구분, 재배포하지 않음 | 원본 직접 취득만 계획; 제3자 자산 provenance open |
| YOLOv8n/s 및 로컬 ONNX | pinned publisher PT, source declaration AGPL-3.0 | upstream 조건 준수, 관련 통합 소스와 파생 모델 배포 조건 확인; direct download/로컬 변환이 AGPL 의무를 자동 제거하지 않음 | 별도 계약 필요 여부 판단, 바이너리 재업로드 금지 |
| COCO 20개 | fixture lock license IDs 4/5; annotation CC BY 4.0, 이미지 별도 | 이미지별 원본 URL/저자/라이선스 버전/변경 및 attribution 확인; 원본 또는 렌더 재배포 승인 전 복제 금지 | 직접 취득, notice HOLD |
| scene person_standing | osrf/gazebo_models 8163eb4b5e7e21985c6591d1c0bfb56468c0093f; repository CC BY 3.0, Marina Kollmitz, MakeHuman | 각 모델/texture 및 원저작권 표시, 라이선스 링크, 변경 사항 기록, upstream 직접 취득 | 별도 texture 검토 HOLD |
| 의존성 및 Docker | 기존 lock/hash, CPU image digest | 제3자 패키지 notice 및 배포형태에 따른 조건 확인; 이미지 재배포 승인 없음 | 직접 취득 또는 로컬 build |

외부 정책 근거 (2026-12-11 확인): https://www.ultralytics.com/license ; https://cocodataset.org/dataset/termsofuse.htm ; https://github.com/osrf/gazebo_models/blob/master/LICENSE ; https://creativecommons.org/licenses/by/3.0/ ; https://creativecommons.org/licenses/by-sa/3.0/ . 기존 Ch14/G09 원장 및 pinned manifest를 우선한다. 법률 확정은 권리자/출판사 책임자 확인이 필요하다.

## 2. G07 승인 범위 및 배포 계약

승인 대상은 정확한 원본 ZIP SHA256 c8defc1a154c3d0ec92ddd3a7fbd70f8d3b012dc21d375acde9f5c5f9be9641d. 소유 원본과 공개 권리 분리. 사용자 확인 전 공개 release 생성·업로드 금지. 권리 확인 시 저자/출판사 승인 기록, 라이선스 및 notices, 고정 release asset URL/ID, 원본 ZIP 및 23/23 member 검증과 g07_verify_reuse.py 11 payload 검증, 일반 독자 권한으로 실제 취득 검수. 기존 bootstrap은 다른 모델 자동 대체 금지. 현재 GitHub Actions artifact는 만료 예정이며 영구 URL 아님. 독립 저장장치 백업 권고; 별도 저장 증명은 아직 없음. GitHub Release 업로드 기능/권한은 별도 공식 경로 확인 후 진행.

## 3. 출판사 교정 전달 초안 (발송하지 않음)

제목: 《ROS 2로 구현하는 피지컬 AI》 Ch01~Ch14 필수 실습 기술 교정 및 코드 출고 범위 확인

안녕하세요. WSL2 Ubuntu 24.04/ROS 2 Jazzy 기준 필수 실습과 기존 3교 원고를 집중 대조한 결과를 전달드립니다. 아래 정오표의 E1 및 필수 E2, 핵심 E3를 우선 반영 부탁드립니다. 특히 237~244쪽 7.7은 계획 전용 기본 실습 및 별도 그리퍼 기능과 심화 전체 자동 집기를 구분하고, 11장은 LiDAR 경고와 물리 비상 정지를 구분하며, 12장은 짧은 학습 smoke와 보행 성능을 구분해 주십시오. 13장은 Basic 이동·관측·종료 범위로, 14장은 공식 원본 취득·로컬 생성·승인 배포 및 G07 원본의 권리/영구 취득을 분리해 주십시오. 첨부 정오표의 정확한 본문 변경과 적용 페이지를 표시한 교정본 또는 반영 확인표를 회신해 주시면 기술 대조를 완료하겠습니다. 미검수 성능·실물·자동 집기 성공을 주장하지 않습니다. 코드 라이선스/제3자 notices와 배포 권한은 별도 협의가 필요합니다.

전달용 자료: [정오표](../../../BOOK_ERRATA_KO.md) (blob 4aa822a3f818dfbadd481a9de63ce184b6ee718f), [110행 집중 대조 인덱스](W10_R22_REQUIRED_SCOPE_AND_PUBLISHER_AUDIT_KO.md), [R23 소스·권리 검토](W10_R23_SOURCE_RIGHTS_DEPLOY_PREFLIGHT_RECEIPT.json). 원고 본문 복제 없이 차이와 수정 방향만 전달. 수정본 또는 출판사 확인 미확보. 승인된 수신 주소 없음; 실제 메일 미발송. 출판사 회신 대기 중 기술 검수 계속 가능하나 A02 HOLD 유지.

## 4. 사용자 결정 최소화

저자에게 필요한 결정은 (a) G07 및 직접 보유한 원저작 코드의 배포 허용 범위, (b) 해당 출판계약의 코드/모델 권한 및 적용 라이선스/notice, (c) 수정 교정본 또는 반영 확인 자료, (d) 나중의 A08 최종 승인이다. 이 자료는 사용자의 로드맵 승인으로 권리 자체가 승인됐다고 해석하지 않는다. 추가 유료 자원, 공개 release, 메일 발송, main/reader 변경 없음.
