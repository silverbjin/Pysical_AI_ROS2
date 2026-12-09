# Ch10 배포 범위 및 검수 이력 (2026-12-09)

Ch10 G00~G08 기술 검수 및 L4 사용자 범위 한정 인수 완료. 도서 전체 W10 및 최초 독자 OS 설치 검수는 별도 미완료. 원본 이력은 삭제하거나 PASS로 소급 변경하지 않는다.

## 검수 결과
- IK/URDF 링크 길이 0.20m vs 0.25m 불일치: 역사적 FAIL, 원본 목표 오차 268.821mm. 실제 XML 독립 FK/IK 4064 유효·24 음성, 최대 2.55e-14m. 4 gait 수치 workspace 3360 targets.
- 역사적 8개 HOLD: Ch10 필수 기술 범위 해소, 기존 기록 유지.
- G05 spawn 로그 stderr 누락; G06 초기 preview 미활성/대각선 교대 부족/전진 실패; 외란 수집·parser 오류; G08 Owner feedback_loss: 기존 실패 및 NOT_RUN 원장 보존.
- 실제 기립 10.03 sim s, 기울기 0.430°, XY 0.369mm; 전진 177.953mm, 회전 0.454618rad. 정지/만료 최대 0.006107/0.008193m/s.
- 명시적 trot 프로파일: gait_period=0.8s, step_height=0.07m, locomotion_crouch=0.06m, locomotion_x_bias=0.15m/s. 기본값은 동적 성공 근거 아님.
- 10N 0.2sim s: 0.691°, 자세 중단 없음. 50N 0.2sim s: 37.839°, 자세 한계 초과로 중단·재설정 필요; pause 요청~ACK 0.280sim s. 복구·내구성 PASS 아님. 힘 센서 실측 아님.
- RED: Gazebo vendor Ruby ESRCH exit -2; 서버 종료 ACK, 소유 프로세스 및 ROS 그래프 잔류 없음. 종료 오류 자체는 미해결.
- NOT_RUN: 비트롯 동적 보행, 후진, 50Hz 동적 주행, 실물, Viewer 전체 수동 조작. 최초 feedback 순서 역전의 유일 원인은 미확정; 실제 causal fallback 14회 관측.
- Issue #123은 IK/URDF 결함과 승인된 교육용 대표 보행 범위에 한해 해결 대상으로 판정한다. 종료 여부는 [원본 Issue](https://github.com/silverbjin/Pysical_AI_ROS2/issues/123)에서 확인한다.

## 고정 증거
- [기술 보고서](https://github.com/silverbjin/Pysical_AI_ROS2/blob/9a49843f7e9c7c8fbc30fa204972f483d359a405/Ch10/docs/recovery/G08_FINAL_TECHNICAL_ACCEPTANCE_KO.md)
- [L4 Receipt 및 종료 원장](https://github.com/silverbjin/Pysical_AI_ROS2/tree/1e9936d75f6b753cc299dcd256d3e7d625b5bff9/Ch10/docs/recovery)
- [WSL2 통합 PR #212](https://github.com/silverbjin/Pysical_AI_ROS2/pull/212)
- 실제 실행 SHA 68c74e51c61746637b93a4647ec186147fdb4b54, 동일 의존성 재사용 SHA 2a40d1565a40c86abd770d871922201f0c6dba76.
- 배포 변경은 Ch10 한정이며 새 runtime 검수 결과가 아니다. 다른 장 및 도서 전체 W10은 별도.
