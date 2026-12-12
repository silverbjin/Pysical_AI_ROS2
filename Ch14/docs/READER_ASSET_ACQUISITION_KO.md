# 독자 필수 자산 취득 경로

## 공식 고정 원본 직접 취득

- Ch13: [13.8 기본 실습](../../Ch13/docs/START_HERE_13_8_KO.md)의 준비 안내에서 upstream 고정 자산 94개를 취득하고 `prepare_locked_upstream.py`의 verify-only 경로로 검증합니다.
- Ch14 YOLO: `models/model_manifest.json`의 publisher revision/hash와 이용 조건을 확인합니다. Ch14에서 기존 `fetch_models.py yolov8n --cache /절대경로/cache --fetch --acknowledge-agpl` 경로를 사용합니다. s 모델도 manifest를 따릅니다. 다운로드 동의는 재배포 허가가 아닙니다.
- COCO 및 scene: `fixtures/g01_eval.lock.json`, `fixtures/g03_scene.lock.json`, [14.7 실습](LAB_14_7_GUIDE_KO.md)의 정확한 원본 경로를 사용합니다. 개별 이미지·scene·texture의 라이선스 및 attribution을 확인합니다.

## 독자 로컬 생성

- Ch12: [12.8](../../Ch12/docs/LAB_12_8_GUIDE_KO.md)의 CPU smoke 학습 경로를 사용합니다. 기존 best_model 배포 없이 두 물리 엔진 기능이 제한적으로 검수되었으며 안정 보행 성능을 의미하지 않습니다.
- Ch14: 원본 YOLO PT의 조건 확인 후 Ch14에서 `python python/export_yolo.py --manifest models/model_manifest.json --cache /절대경로/cache --model yolov8n --output /절대경로/new_output --threads 1`로 생성하고 실제 해시를 기록합니다. G07 정책과 혼동하지 않습니다.

## G07 고정 정책 원본

- ZIP 크기: 2,272,024 bytes.
- SHA256: `c8defc1a154c3d0ec92ddd3a7fbd70f8d3b012dc21d375acde9f5c5f9be9641d`.
- 원본 23개 항목 및 11개 payload 계약을 기존 검수 범위에서 확인했습니다.
- 승인된 공개 Release URL은 아직 발행되지 않았습니다. 영구 다운로드 경로와 개별 공개 권리 확인 전에는 해당 실습을 진행하지 않습니다. 원본이 없거나 불일치하면 임의 재학습·대체를 금지합니다.

정확한 파일을 확보한 경우 Linux에서 실제 파일 경로를 지정하고 아래처럼 검증합니다.

```bash
G07_ZIP=/absolute/ch14-g07.zip
test "$(stat -c %s "$G07_ZIP")" = 2272024 && \
printf '%s  %s\n' 'c8defc1a154c3d0ec92ddd3a7fbd70f8d3b012dc21d375acde9f5c5f9be9641d' "$G07_ZIP" | sha256sum -c -
```

불일치하면 압축을 풀거나 로드하지 않습니다. [14.8 실습](LAB_14_8_GUIDE_KO.md)의 기존 내부 payload 검증을 계속 적용합니다. 신뢰되지 않은 PPO ZIP은 pickle 역직렬화 위험 때문에 로드하지 않습니다.

[라이선스 정책](../../LICENSE_POLICY_KO.md) 및 `models/reader_asset_routes.json`의 경로를 따릅니다. 권리 불확실한 파일은 사용·공개하지 않습니다.
