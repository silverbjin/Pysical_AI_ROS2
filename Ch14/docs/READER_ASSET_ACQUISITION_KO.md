# 독자 필수 자산 취득 경로

## 1. 공식 원본 직접 취득
- Ch13: 기존 [Basic 시작 안내](../../Ch13/docs/START_HERE_13_8_KO.md)에서 upstream 고정 자산 94개 취득 및 hash 검증. prepare_locked_upstream.py의 verify-only를 사용한다.
- Ch14 YOLO: models/model_manifest.json의 publisher revision/hash와 실제 이용 조건을 먼저 확인한다. Ch14 디렉터리에서 기존 fetch_models.py yolov8n --cache /절대경로/cache --fetch --acknowledge-agpl 경로 사용. s도 manifest에 따른다. 다운로드 동의는 공개 배포 허가가 아니다.
- COCO 및 scene: fixtures/g01_eval.lock.json, fixtures/g03_scene.lock.json, LAB_14_7_GUIDE_KO.md 및 G09_ASSET_RELEASE_REGISTER_KO.md의 정확한 원본 경로를 사용한다. 이미지별 라이선스·attribution 및 scene texture notice 확인. 권리 불확실하면 중단한다.

## 2. 독자 자체 생성
- Ch12: [12.8](../../Ch12/docs/LAB_12_8_GUIDE_KO.md)의 신규 CPU smoke 학습. 기존 best_model 배포 없이 실제 MuJoCo/Gazebo 검수 완료.
- Ch14: 원본 YOLO PT의 조건 확인 후 기존 python/export_yolo.py --manifest models/model_manifest.json --cache /절대경로/cache --model yolov8n --output /절대경로/new_output --threads 1. 생성 ONNX의 실제 hash 기록; 기존 G07 PPO 원본과 혼동 금지.

## 3. 승인 자산 배포
G07 원본 ZIP 2,272,024 bytes, SHA256 c8defc1a154c3d0ec92ddd3a7fbd70f8d3b012dc21d375acde9f5c5f9be9641d. 원본 23/23 확인, G09 기존 11 payload 계약 재사용. Actions 만료 2026-12-26 05:44:14 UTC. 저자 PC의 정확한 원본 보유 2/2 확인(저자 제공 PowerShell 해시 출력); 별도 장치 백업 미확인. 승인된 영구 URL 및 배포 권리 문서가 없으므로 독자 공개 취득 상태 HOLD. 원본 유실 또는 권리 불명시 대체 모델 재학습/배포 금지. Ch12 신규 모델은 대체물이 아니다.

권리 검토: AGPL/별도 계약, COCO annotation과 개별 이미지 구분, scene 및 texture, vendor 코드 각각 G09 register를 따른다. 공개 Release와 공개 업로드는 하지 않았다. 기계 판독 명세: ../models/reader_asset_routes.json.

## W10 R22 — 저자 PC 원본 확인 (2026-12-11)
저자 제공 PowerShell Get-FileHash 실제 출력에서 Downloads 내 `ch14-g07-evidence.zip`, `CH14_G07_ORIGINAL_SMOKE_EVIDENCE.zip` 각각 2,272,024 bytes 및 기존 SHA256 완전 일치(2/2). `G07_ORIGINAL_RETENTION_PASS`. 저자 로컬 보유 범위의 PASS이며 SentinelX 독립 재해시/별도 장치 백업은 미검증. 원본 23/23 및 11 payload 기존 검수 재사용. 기간제 Actions 원본 만료가 로컬 보유를 없애지는 않음. 독자 영구 취득/공개 배포 권리 HOLD 유지. 이전 HOLD 기록은 역사로 보존. [Receipt](../../docs/reports/book_wsl2_reproducibility/W10_R22_G07_OWNER_RETENTION_RECEIPT.json).

## W10 R26 — 재개 정책 정정 (2026-12-12)
저자 기존 2개 보관본과 별도 회수 ZIP의 정확한 SHA256, CRC, 내부 23/23 확인 완료. 별도 물리 보관 장치 복사는 권장 사항이며 R26 교정·증거 연결의 중단 조건이 아니다. 기존 저자 보유 권리 자산의 공개 배포 정책 및 고정 GitHub Release 방식은 승인 계승한다. A08 및 배포 승인 이후 R28에서 원본 Release 발행, 실제 독자 URL 접근 및 해시를 확인한다. 승인 전 URL 미발행은 R26의 기술적 차단 사유가 아니다. 실제 계약·제3자 권리 제한이 발견되는 경우에만 구체적 범위를 분리하고 미승인 자산 공개를 금지한다. 현재 Release 없음. 기존 기록의 HOLD 및 검수 한계를 삭제하지 않는다.
