# G01/G02 구현 후보 — 해석적 IK의 URDF 관절각 계약
- 실제 URDF 불변. 기존 해석적 접근을 유지하고 lateral signed offset, +Y 회전축 부호, joint origin pitch, 두 hip-depth 분기, 두 knee 분기 및 2pi 등가각을 검토한다. 각 URDF 관절 범위 안 후보 중 reference에 가까운 해를 반환. 비유한 입력/실제 도달 불가/관절 제한 초과는 None. 정확한 folded singular에서는 자유로운 thigh angle을 reference 기준 선택. numerical roundoff 처리 외 workspace projection 금지.
- 고정 제원은 독립 expanded XML 검사에서 값·축·원점·limits를 대조; URDF와 어긋나면 CI fail. Body-to-hip helper 제공(실제 FSM 적용은 G04).
- 기존 API solve(x,y,z,is_right_leg) 유지, optional reference 추가. 기존 leg_config는 무시하던 인자여서 non-None 입력 명시적 오류. 교육용 l1/l2/l3 viewer 조절은 유지하되 FK 시각화와 caller 변환은 G07 및 G04에서 별도 수정해야 함. 현재 물리 실행 금지.
- 독립 G02: G00의 XML chain FK를 재사용, solver 내부 공식을 복사하지 않음. 1000 random + 8 corners + 4 singular/representative + 4 valid target = 1016 per leg, 총 4064; 6 negative per leg; symmetry, geometry constants equality. Fixture 및 회수한 실제 expanded XML 기반 후보 예비 검수 4048점 0 실패, max 2.5542388917920064e-14m. 공식 GitHub CI는 아직 pending.
- 검수 gate는 1mm, valid failure/limit/nonfinite/false success 0. 기존 G00 원본 재현 결과 및 FAIL/HOLD 그대로. G02 CI 성공 및 원본 검수 전 PASS 주장 금지.
