# G09 자산 출처·권리·장기 보존 원장
기준: 검수 원본 main 9431fb535ce7a51416c19c4395fb2ba3fabdad40 / G09 QA 2d6e3c180fb5959597ccb4e5a6060f996c0596a3. 권리 확정은 사용자/출판사 책임자 승인 전 HOLD. 기술적 무결성과 권리를 분리한다.

| 자산 | 검증된 출처 및 기술 증거 | 최종 배포 |
|---|---|---|
| YOLOv8n/s 원본 PT | publisher revision a335eb8d58ded1464e0ff09b3994fc8ae0e6f8fe; expected SHA models/model_manifest.json; 실제 bytes G01 receipt 45744146299 hash verified | AGPL-3.0 publisher declaration; 모델/변환 바이너리 및 관련 소스의 배포 조건 검토 HOLD |
| YOLO ONNX | actual T02 seed parity, G01 45745101023 n e8950e7e6edc29ee614a027ee7a07aa492afbda7f24faad049972be5b7c96546 / s 6b213b04c58fc0df0039d59f00b665b727943ebed2a6a393727a2423a95e50e9; other export SHA distinct | 실제 로컬 생성만; 새 export bytes를 old SHA라고 주장하지 않음 |
| COCO evaluation | fixtures/g01_eval.lock.json, 20 exact images, manifest ffc6cf6fafc0c3c9477060596a838e303115f060d66011a75849a77c86a6086d; per-image license IDs 4/5 | image-level attribution/license 확인, 원본 이미지 재배포 HOLD |
| Gazebo person_standing | osrf/gazebo_models 8163eb4b5e7e21985c6591d1c0bfb56468c0093f; 14 file Git blob + LICENSE, fixtures/g03_scene.lock.json | declared CC BY 3.0 source-level, author and MakeHuman asset notices 확인, 배포 HOLD |
| Ch11/Ch12 | 28 exact vendor files verified; Ch12 controller/bridge reference separately G08 manifest; original Ch01~13 31,894 entries unchanged | owner rights/license review pending; TODO/undeclared not treated as permission |
| G07 smoke PPO/ONNX | original run45763347165 artifact15090667475 ZIP c8defc1a154c3d0ec92ddd3a7fbd70f8d3b012dc21d375acde9f5c5f9be9641d, 2,272,024 bytes, 23/23 internal reverified in G09; ONNX c6bc846346ea156f39b31a84da3e2051e17d377b39b825eb08ba3ef77f51e546, contract 1209b04f0d6f31d12249b7fd355ba4ed7d45789cfee8d94486d869608c48d168 | owner evaluation only, not original trained checkpoint or product; no public release/new training/export |
| CPU/RL/OV | hash locked wheel manifests; CPU/RL actual reinstall; OV separately actual CPU G02; apt and rosdep live resolution not a frozen offline OS snapshot | third-party dependency notices and license review pending, image digest recorded |
| GPU/TensorRT | T05 NOT_IMPLEMENTED/NOT_RUN, FP16/INT8 not actual | optional, don't present as CPU required |

Historic model_manifest status REMOTE_HASH_CONFIRMED_NOT_DOWNLOADED and original reuse.lock rows NOT_COPIED describe earlier audit snapshots. Current actual source receipts/REUSE_MANIFESTs above are authoritative for *technical* availability, not permission. Preserve prior exact manifests and workflows for provenance; do not silently rewrite success receipts.

## Owner evidence retention
G07 original archive downloaded and ZIP + 23 internal hashes checked. Keep exact bytes in authorized local/private backup before retention expires. GitHub Actions artifact links expire; do not assume perpetual retrieval. No model ZIP committed or new public artifact. If missing/expired/corrupt, stop with BLOCKED (no automatic retraining). Store original archive alongside SHA256 separately from reproducibility logs. G09 owner wrapper extracts only after exact ZIP SHA, verifies original 11 payload hashes with existing g07_verify_reuse.py. A new ZIP packaging the same files is not the original accepted ZIP.

2026-11-26 owner actual intake: 11 required G07 payloads verified, original ZIP excluded from owner tar. No release-rights approval follows from successful owner execution or asset terms acknowledgment. Retain original owner tar and sidecar privately; only redacted summary and hash in Git. Asset register remains HOLD.

## 출판 권리 재확인 (2026-11-26; 검토 자료, 법률 승인 아님)
- Ultralytics 공식 https://www.ultralytics.com/license 및 https://www.ultralytics.com/legal/terms-of-service : AGPL-3.0/Enterprise 조건 구분. 다운로드 시점 동의나 원본 바이너리 미포함만으로 통합 코드의 배포 조건이 자동 충족되지 않는다. 출판사와 코드 라이선스/소스 제공/notice 및 필요한 별도 계약을 검토한다.
- COCO 공식 https://cocodataset.org/dataset/termsofuse.htm : annotation CC BY 4.0, 이미지 권리는 별도. fixed 20 이미지 license IDs 4/5 유지; 원본별 Flickr attribution, license version, 수정 여부 확인 전 원본 이미지/렌더 표본을 출판물에 복제하지 않는다.
- MakeHuman 공식 https://www.makehumancommunity.org/about/license.html : core assets CC0 안내. 실제 person_standing은 고정 osrf/gazebo_models revision 및 CC BY 3.0 source-level 표시; author Marina Kollmitz, 모델과 각 texture의 권리/attribution 확인 필요. CC0 안내만으로 특정 옛 자산의 모든 권리를 확정하지 않는다.
- root/Ch11/Ch12/Ch14 최상위 목록에서 독립 LICENSE/COPYING/NOTICE 파일명을 확인하지 못함(하위 및 외부 원본 전체 권리 감사 아님). vendor manifests OWNER_RELEASE_REVIEW_PENDING 유지. 저자/출판사 권리와 third-party notices 확인 필요.
- 원본 G07 모델 ZIP의 장기 private 보존 여부는 사용자 확인 필요. 배포/재학습 금지 유지.

## R14 G07 실제 원본 재회수 (2026-12-10)

[Run 45763347165 / artifact 15090667475](https://github.com/silverbjin/Pysical_AI_ROS2/actions/runs/45763347165/artifacts/15090667475)에서 실제 ZIP 2,272,024 bytes를 다운로드. SHA256 `c8defc1a154c3d0ec92ddd3a7fbd70f8d3b012dc21d375acde9f5c5f9be9641d`, ZIP CRC 정상, 내부 23/23 재검증. source 21d4281f825ed23938a399377b29bad5252fde25. smoke receipt는 새 local training 2048 transitions, SMOKE_ONLY, checkpoint 45b2450e95d68d258c5d437b3a59d04c37a7d84f5b9ac9cb119c6c2d2002f2ce, manifest f019c67de3aad30e4b020538546fc10154aabf5fb3d5bbb0d453a7512cbbe7a9. ZIP 내 모델은 역직렬화/실행하지 않았다. API상 만료 예정 2026-12-26T05:44:14Z. 이 원본은 G07 모델 번들이며 별도 G09 Owner evidence.tar.gz (3,155,152 bytes)와 다르다. 독자 영구 취득 가능성 및 공개 배포 권리 HOLD; 권리 승인 전 public release/모델 재업로드 금지. 허용된 private 보존이 필요한 대상, 권리 확인 후 공식 독자 취득 경로 지정. 원본 없어도 권리 확인 없이 대체 모델을 배포하지 않는다.

## R16 독자 취득 경로의 분리 판정 (2026-12-11)

YOLO PT는 기존 publisher pin+hash의 직접 취득, ONNX는 독자 로컬 변환, COCO/scene은 각각 기존 fixture 및 source/notice 직접 취득을 사용한다. 다운로드 동의와 배포 조건 검토를 분리한다. G07은 같은 경로로 해결되지 않는다: owner-generated smoke artifact, exact 23/23 원본 및 11 payload 재사용 계약이며 2026-12-26T05:44:14Z 만료 예정인 Actions link는 영구 배포가 아니다. Ch12 vendor 19-file REUSE_MANIFEST.json license=OWNER_RELEASE_REVIEW_PENDING. 권리 승인 없이 public Release/재업로드/대체 checkpoint 생성·모델 역직렬화 금지.

권리 승인 후보 범위: (1) 저자/출판사 권리자 확인 및 해당 원본 smoke ZIP의 독자 배포 허락/notice, (2) 승인된 원본만 지속 가능한 고정 asset ID/URL과 기존 SHA256으로 발행, (3) 권한 없는 일반 독자 입장에서 다운로드하고 ZIP 전체 및 11개 payload 재검증, (4) 출고본 guide와 기존 G09 bootstrap의 권리·hash 계약 연결. Ch12 기존 best_model bundle과 Ch14 final_model.zip은 서로 대체하지 않는다. A06 HOLD 유지. 현재 private 원본 보존 여부, 일반 독자 영구 취득 및 공개 권리는 확인되지 않았음. 신규 업로드/Release 없음.

## R18 G07 원본 보존 기한 재확인 (2026-12-11)
Run 45763347165 artifact list API: 15090667475 expired=false, size 2272024, digest sha256:c8defc1a154c3d0ec92ddd3a7fbd70f8d3b012dc21d375acde9f5c5f9be9641d, expires_at 2026-12-26T05:44:14Z. R14 검증값과 일치. 이는 신규 ZIP 다운로드·독자 anonymous 접근·장기 private 백업 또는 배포권 승인이 아니다. 승인된 기존 private 저장 경로 원본 확인 및 권리자 release 범위 확정 필요; 새 public 업로드 없음. A06 HOLD 유지.


## R20 확인 (2026-12-11)

기존 G07 원본 artifact 15090667475 (run 45763347165)의 API 메타데이터: expired=false, 2,272,024 bytes, SHA256 c8defc1a154c3d0ec92ddd3a7fbd70f8d3b012dc21d375acde9f5c5f9be9641d, 만료 2026-12-26T05:44:14Z. R14 원본 검증 재사용이며 이번 새 ZIP 다운로드/독립 재해시/내구 보존은 아니다. 저작권자/라이선스/모델 재배포 허용 조건을 확인한 뒤 승인된 지속 가능한 독자 취득 경로를 고정해야 한다. 현재 공개 업로드·배포 금지 및 A06 HOLD 유지. Ch12 원본 best_model과 Ch14 G07 artifact는 서로 대체하지 않는다.


## W10 R21 — 독자 취득 3분류
[독자 자산 취득 가이드](READER_ASSET_ACQUISITION_KO.md) 및 [취득 명세](../models/reader_asset_routes.json) 참조. G07 artifact 실제 원본 재다운로드, 2,272,024 bytes, SHA256 c8defc1a154c3d0ec92ddd3a7fbd70f8d3b012dc21d375acde9f5c5f9be9641d, ZIP CRC 및 내부23/23 검증. 저자 PC 전송은 fetch_blocked; 비공개 보존용 파일 제공, 장기 보존 확인 HOLD. 공개 배포 금지 유지. Ch12 신규 reader smoke 경로는 G07 대체가 아니다.

## W10 R22 — 저자 PC 원본 확인 (2026-12-11)
저자 제공 PowerShell Get-FileHash 실제 출력에서 Downloads 내 `ch14-g07-evidence.zip`, `CH14_G07_ORIGINAL_SMOKE_EVIDENCE.zip` 각각 2,272,024 bytes 및 기존 SHA256 완전 일치(2/2). `G07_ORIGINAL_RETENTION_PASS`. 저자 로컬 보유 범위의 PASS이며 SentinelX 독립 재해시/별도 장치 백업은 미검증. 원본 23/23 및 11 payload 기존 검수 재사용. 기간제 Actions 원본 만료가 로컬 보유를 없애지는 않음. 독자 영구 취득/공개 배포 권리 HOLD 유지. 이전 HOLD 기록은 역사로 보존. [Receipt](../../docs/reports/book_wsl2_reproducibility/W10_R22_G07_OWNER_RETENTION_RECEIPT.json).
