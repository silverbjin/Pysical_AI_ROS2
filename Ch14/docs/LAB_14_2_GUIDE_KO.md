# 14.2 실습 가이드 — 개발 중인 14-3 독립 경로

> 출고 상태(2026-11-26): [최신 인수 원장](CH14_ACCEPTANCE_LEDGER.md), [출판 QA](reports/G09_RELEASE_CLOSEOUT_QA_20261126_KO.md) 우선. 아래 기존 checkpoint는 역사적 증거이며, G09 WSL2 L3는 14.9의 네 선택 경로에만 해당합니다. 전체 출고 HOLD, 권리 및 범위 승인 필요. 실제 실행 PIN은 G09_WSL2_OWNER_ACCEPTANCE_KO.md를 참조합니다.


목표: PyTorch의 계산 그래프를 ONNX로 변환하고 입력/출력 계약 및 수치 동등성을 이해한다. 이 예제는 미학습 MLP이므로 로봇팔 제어에 사용하지 않는다.

```mermaid
flowchart LR
 A[9차원 입력] --> B[Linear 9→64 / ReLU] --> C[Linear 64→64 / ReLU] --> D[Linear 64→6]
 D --> E[PyTorch reference]
 D --> F[ONNX opset13 / ORT CPU]
 E --> G[100개 입력별 allclose]
 F --> G
```

현재 상태: G00 CPU profile CI 검증 및 T03 실제 ONNX 변환 PASS. Ch14 루트에서 검증된 CPU venv 활성화 및 Ch14 overlay 설치 후 실행한다. WSL2 Owner 인수는 아직 미실행.

```bash
python python/export_custom_model.py --output evidence/t03_run_001
```

새 출력 디렉터리에 robot_arm_controller.onnx, reference_outputs.npz, result.json이 생성되도록 구현했다. 예상 PASS 조건: input_state (1,9), joint_vel_cmd (1,6), FP32, CPUExecutionProvider, 100개 입력별 atol=1e-5/rtol=1e-4 만족. CI 실측: 100개 allclose PASS, max abs 2.384185791015625e-07; 자신의 실행에서도 실제 결과값을 확인하며 수치를 예상으로 대체하지 않는다. 실패 result.json/로그 보존; 누락 의존성은 G00 lock 단계에서 해결. Netron에서 두 Linear/ReLU 구간을 살펴보되 그래프 확인을 parity로 간주하지 않는다. 14-2 YOLO export 및 14-4 실제 탐지 가이드는 후속 구현에서 작성한다.

## 실제 CI 증거
[Run 45742206902](https://github.com/silverbjin/Pysical_AI_ROS2/actions/runs/45742206902) · [원본 ONNX/NPZ/JSON](https://github.com/silverbjin/Pysical_AI_ROS2/actions/runs/45742206902/artifacts/15081503468). source 1228072c5679b608756bfbd578b2c56cbcfe32e8. T03 scope only; 실측 결과 참고, YOLO 코드 14-2/4 미검수. CPU+export exact lock requirements/cpu.lock.txt와 실제 환경은 G00_CPU_ENVIRONMENT_ACCEPTANCE_KO.md 참조.

## 14-2 / 14-4 — YOLO 실습 (검증 후보)
`python python/export_yolo.py --manifest models/model_manifest.json --cache /absolute/models --model yolov8n --output evidence/yolov8n` (yolov8s 동일). export.json의 실제 ONNX SHA256을 사용해 `python python/inference_onnx.py --onnx evidence/yolov8n/yolov8n.onnx --sha256 <actual_sha256> --image /absolute/authorized.jpg --output evidence/detect_1`. Netron에서 images/predictions static shape 확인. detections.json, annotated.jpg 확인. 실제 CI에서 이미지/모델 바이너리는 외부 권리 확인 전 업로드하지 않는다. Fixture manifest는 출처와 해시 보존; T04 raw atol=1e-3/rtol=1e-3, bbox IoU>=.95, score diff<=.02, GT IoU>=.5. 실제 결과 후 판정.

## 실제 T02 검증
Run 45744146299: n/s ONNX actual checker/ORT load and infer PASS, FP32 static 640 batch1, COCO 80 map, NMS 없음. Seed max abs n 0.000701904296875, s 0.0015869140625 (combined atol/rtol allclose PASS). n SHA 7a0036fa3389769f62f48fae0b26e0acec937cee0e3c8d78e0bab31a7dbcfc4e; s SHA 18fb51e7a65dbfba1c011d2d99c30d066324a1164e1c0eddf5fbcd383153f8d3. T04 fixture TLS blocked; do not call image parity PASS. External model/fixture distribution approval pending.

## 실제 T04 결과 및 학생 분석 과제
Run 45745101023: 두 실제 모델 20개씩 raw allclose PASS, paired n30/s41, unmatched 0; semantic target n14/16, s15/16, 전체 T04 FAIL. 동일 모델의 PT/ORT가 동일 오류를 발생시키는 이유와 최적화로 해결할 수 없는 모델 품질 문제를 비교한다. 463199 bus 누락 및 392818 dog→cat(n) 고정 ID를 분석하되 원본 라이선스 및 라벨을 확인하고 threshold/fixture를 임의 변경하지 않는다. P/R n .8667/.40625, s .8780/.5625; 소규모 fixture로 일반화 금지. [실제 증거](https://github.com/silverbjin/Pysical_AI_ROS2/actions/runs/45745101023/artifacts/15082717992). G01 full acceptance 미완료, WSL2 미인수.

## 두 실패 사례 실측 원시 점수 (교육용)
진단 Run 45746373267: Bus n/s GT 영역 최고 .001084/.000669 (<.5); 위치 IoU>=.5 후보 17/31개 존재. Dog n 최고 .211315 (<.5), 최종 cat .528898 vs dog .149248; s dog .785238. Ultralytics NMS와 공통 NMS 동일. 원본과 ORT의 동일 실패를 정상 변환 결과와 구분한다. 모든 64 GT 중 실제 매칭 집합은 n26/26, s36/36, 새 누락 0. 절대 필수 표적 기준 FAIL은 보존. 실습 기술 범위 SCOPED_PASS, 전체 Gate/배포 HOLD. [검수 범위](G01_ACCEPTANCE_SCOPE_KO.md).


## 출판사 3교 정오표 — R18
**필수 정오표(483–486쪽):** 현재 검증 환경은 CPU용 `onnxruntime`이며 원고의 `onnxruntime-gpu`를 추가 설치하지 않는다. 검증된 CPU lock과 해시 확인된 publisher PT 및 현재 export CLI를 사용한다. 현재 YOLO export는 opset13, FP32 [1,3,640,640]→[1,84,8400], COCO80, NMS 미포함, CPUExecutionProvider 명시다. 원고의 opset12/자동 CUDA 우선 provider/단순 resize 예시로 실제 backend를 덮어쓰지 않는다. 미학습 9→64→64→6 MLP는 100개 입력의 allclose 검증용이며 실제 학습 정책/로봇 제어기가 아니다. ONNX 그래프를 열었다는 사실은 수치 동등성이나 의미 정확도 보장이 아니다. T04 절대 표적 FAIL과 원본/변환 수치 동등성을 구분한다. 변환된 모델의 실제 SHA를 receipt에서 읽고 예시 해시를 복사하지 않는다.
