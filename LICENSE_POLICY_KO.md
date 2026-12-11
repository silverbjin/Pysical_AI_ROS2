# 도서 실습 소프트웨어 — 라이선스 적용 정책 (W10 R26)

저자 승인: 2026-12-12. 기준 승인 원장 커밋 `43393e5a92d48cc3ba5958305aec20334af11e7d`.

## 적용 정책

- 저자가 독립 개발하여 실제 저작권 및 출판계약상 공개 권리를 보유한 교육 소스는 **BSD-3-Clause**로 제공한다. 이는 저자 보유분에 대한 선택이며, 저장소 전체에 대한 포괄적인 라이선스 선언이 아니다.
- 기존 소스의 저작권·라이선스·NOTICE를 보존한다. 파일별 권리자 및 배포 목록이 확인되면 해당 파일/패키지에 BSD-3-Clause 표시와 원문을 함께 제공한다. TODO나 미선언을 권리 확인으로 해석하지 않는다. 출판 원고·사진·영상·가중치에는 이 정책을 자동 적용하지 않는다.
- Ultralytics 관련 결합·파생 소프트웨어는 적용되는 **AGPL-3.0** 조건을 준수한다. 배포/네트워크 제공 방식에 따라 필요한 Corresponding Source, 수정 표시, 라이선스 및 notices를 제공할 수 있는지를 확인한다. 직접 취득·로컬 ONNX 생성만으로 의무를 면제하지 않는다. 유료 라이선스 도입 금지.
- Ch13 integrated_robot_controller의 JTC 파생 원본 Apache-2.0 및 realtime_tools BSD-3-Clause, 기존 헤더/원본 명세와 라이선스 파일을 그대로 보존한다. 현재 vision package.xml의 Apache-2.0 선언은 원래 구성요소의 적용 조건과 함께 검토하며 BSD로 임의 대체하지 않는다.
- Ch13 upstream 94개, YOLO PT/시험 이미지, COCO 이미지, Gazebo 모델/texture 및 Docker 외부 자산은 공식 고정 원본 직접 취득 또는 로컬 생성한다. 제3자 자산은 독자 저장소에 복제하지 않는다. 필요한 notices는 기존 manifest 및 원본 라이선스에 따라 작성한다.
- Ch11/Ch12 재사용 9/19개 및 G08 파생 명세 4개 항목은 저자 권리 확인과 기존 원본 조건 유지 후 포함한다. G08 4개는 파생/동일/감사 참조 항목이며 28개에 단순 합산하지 않는다.
- Ch14 G07 고정 ZIP은 저자 공개 배포 의향 승인, 실제 계약/23개 member 권리 검토 및 A08 이후 정확한 SHA256의 Release asset으로 배포한다. 현재 public upload 금지.

## 원문 및 적용 근거
- BSD-3-Clause: https://opensource.org/license/bsd-3-clause (표준 라이선스 원문과 조건, 저작권자 식별 후 배포 시 포함)
- Ultralytics: https://www.ultralytics.com/license 및 https://www.ultralytics.com/legal/terms-of-service
- Ch14/docs/G09_ASSET_RELEASE_REGISTER_KO.md
- Ch14/models/reader_asset_routes.json
- Ch13/ros2_ws/src/integrated_robot_controller/REUSE_MANIFEST.md 및 UPSTREAM_SOURCES_R25.json

## 출고 기준
정확한 파일별 권리자/원본/적용 라이선스/notice 및 독자 배포 allowlist가 확정되지 않은 파일은 HOLD. 적용 정책 승인과 법률상 권리 확인은 분리한다. 전체 저장소 root LICENSE 및 package.xml의 일괄 변경 금지. A08 전 main 병합, 독자 저장소 반영, 공개 Release 발행 금지.
