# 독자 필수 자산 취득 경로

## 1. 공식 원본 직접 취득
- Ch13: 기존 [Basic 시작 안내](../../Ch13/docs/START_HERE_13_8_KO.md)에서 upstream 고정 자산 94개 취득 및 hash 검증. prepare_locked_upstream.py의 verify-only를 사용한다.
- Ch14 YOLO: models/model_manifest.json의 publisher revision/hash와 실제 이용 조건을 먼저 확인한다. Ch14 디렉터리에서 기존 fetch_models.py yolov8n --cache /절대경로/cache --fetch --acknowledge-agpl 경로 사용. s도 manifest에 따른다. 다운로드 동의는 공개 배포 허가가 아니다.
- COCO 및 scene: fixtures/g01_eval.lock.json, fixtures/g03_scene.lock.json, LAB_14_7_GUIDE_KO.md 및 G09_ASSET_RELEASE_REGISTER_KO.md의 정확한 원본 경로를 사용한다. 이미지별 라이선스·attribution 및 scene texture notice 확인. 권리 불확실하면 중단한다.

## 2. 독자 자체 생성
- Ch12: [12.8](../../Ch12/docs/LAB_12_8_GUIDE_KO.md)의 신규 CPU smoke 학습. 기존 best_model 배포 없이 실제 MuJoCo/Gazebo 검수 완료.
- Ch14: 원본 YOLO PT의 조건 확인 후 기존 python/export_yolo.py --manifest models/model_manifest.json --cache /절대경로/cache --model yolov8n --output /절대경로/new_output --threads 1. 생성 ONNX의 실제 hash 기록; 기존 G07 PPO 원본과 혼동 금지.

## 3. 승인 자산 배포
G07 원본 ZIP 2,272,024 bytes, SHA256 c8defc1a154c3d0ec92ddd3a7fbd70f8d3b012dc21d375acde9f5c5f9be9641d. 원본 23/23 확인, G09 기존 11 payload 계약 재사용. Actions 만료 2026-12-26 05:44:14 UTC. 저자 비공개 보존용 다운로드 확보, PC 장기 보존 확인 필요. 승인된 영구 URL 및 배포 권리 문서가 없으므로 독자 공개 취득 상태 HOLD. 원본 유실 또는 권리 불명시 대체 모델 재학습/배포 금지. Ch12 신규 모델은 대체물이 아니다.

권리 검토: AGPL/별도 계약, COCO annotation과 개별 이미지 구분, scene 및 texture, vendor 코드 각각 G09 register를 따른다. 공개 Release와 공개 업로드는 하지 않았다. 기계 판독 명세: ../models/reader_asset_routes.json.
