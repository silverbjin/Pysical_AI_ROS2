# W09 교정본 접수 및 공식 접근 준비

원본 PDF 552페이지, 9,574,688 bytes, SHA256 `9a50af6f02aea5f08950b7e30f3c523a941d120c189d3c96fa430fd74ce0514c`. 원본 PDF 및 전문 추출은 GitHub에 올리지 않는다. 페이지 번호는 인쇄쪽/PDF 물리 페이지 구분. 105개 본문 절 대 107 numbered guides + 3 support; Ch14 추가 실습 14.8/14.9는 인쇄 절과 별도 표시.

|행|인쇄쪽|PDF|판정|근거|
|---|---|---|---|---|
|Ch01/1.2|6-9|32-35|SCOPED_SEMANTIC_MATCH_INSTALL_CORE_FRESH_OS_PENDING|Ubuntu24.04/Jazzy/desktop/dev-tools/talker-listener same; guide handles API JSON and curl failure; book WSL2 all simulation assurance not supported by current acceptance.|
|Ch01/1.4|16-19|42-45|SCOPED_SEMANTIC_MATCH_GUIDE_ISOLATED_SNAPSHOT|Book upstream examples and robot_ws; guide repository snapshot one package and isolated workspace, rosdep init/update recovery; same publisher and workspace concept.|
|Ch10/10.4|339-342|365-368|MATERIAL_MANUSCRIPT_CORRECTION_REQUIRED|Proof l2/l3=.20m, clamp outside reach and assumed joint origin; current guide actual URDF .25/.25m, +1.2/-2.4rad and None failure, independent FK 4064 valid/24 negatives. Book numerical example should not be run unchanged; existing accepted code retained.|
|Ch13/13.8|473-475|499-501|FULL_MISSION_SCOPE_MISMATCH_ERRATA_REQUIRED|Proof full pick/return/place and 10-run 90%, 120s benchmark; current guide Basic navigate/find/finish without arm command, one actual R02 pass, 163.836s wall; cannot certify full mission or rate.|
|Ch14/14.7|506-514|532-540|NUMBERING_AND_RUNTIME_SCOPE_MISMATCH|Proof 14.7 RL deployment/TensorRT and hardware discussion; guide 14.7 CPU Docker T14-T16; 14.8 corresponds to proof RL portion and 14.9 supplemental acceptance.|
|Ch14/14.8|508-513|534-539|SUPPLEMENTARY_GUIDE_MAP_AND_OBSERVATION_CONTRACT_MISMATCH|Proof illustrative obs list 41 dimensions plus omitted fields, suggests zero fill; guide exact 48/12 named semantics, no arbitrary zero fill, SMOKE_ONLY Shadow and later G08.|
|Ch14/14.9|none (supplemental)|20 TOC|SUPPLEMENTAL_NOT_PRINTED_SECTION|Proof TOC ends 14.7; 14.9 CPU headless owner supplemental evidence, no native/GUI/GPU/HW promotion.|

7행 표적 검토에 한정. 원고 전체 의미 대조 및 출판 수정 승인 미완료. Ch10 기존 L4, Ch13 Basic R02, Ch14 smoke 범위를 유지한다. 원고가 요구한 full mission을 Basic PASS로 승격하지 않는다.

## 접근 경로
실제 agent allowlist에는 신규 distro 생성/실행과 별도 원본 read root가 없다. 무료 host 1/1, playbook 없음. 기존 Windows Agent 사용. Owner가 원본 4개 manifest 및 payload를 검증한 복사본만 별도 Windows directory에 제공하고 exact read-only file_ops 등록; Ch14 exact archive size+SHA 확인. 신규 Ubuntu-24.04-BookQA는 공식 --name 설치, 일반 bookqa 사용자만 제한 실행 허용. 기존 config 백업 및 사용자 적용, agent만 재시작, 기존 정책 유지. 최초 OS/ROS install witness는 새 distro에서 별도 실제 검수. 원본 회수 및 새 distro 설치는 아직 NOT_RUN. 로컬 export helper synthetic test only. 다음 W09_OWNER_READONLY_EXPORT_AND_NAMED_WSL2_ADMISSION_JOIN.
