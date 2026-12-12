# LAB 1.1 — 로봇 개발의 패러다임 변화

## 실습 목표
DDS discovery와 Topic 통신을 관찰하고 QoS를 해석합니다.


**환경:** Ubuntu 24.04 / ROS 2 Jazzy / Python 3.12. 

## 준비
1.2절의 Ubuntu 24.04/ROS 2 Jazzy 설치가 선행되어야 한다. 새 셸에서 아래 명령을 실행한다.

### 터미널 A — Publisher
```bash
source /opt/ros/jazzy/setup.bash
ros2 run demo_nodes_cpp talker
```

### 터미널 B — Subscriber
```bash
source /opt/ros/jazzy/setup.bash
ros2 run demo_nodes_py listener
```

### 터미널 C — 분산 그래프·QoS 확인
```bash
source /opt/ros/jazzy/setup.bash
ros2 node list
ros2 topic list -t
ros2 topic info -v /chatter
ros2 interface show std_msgs/msg/String
ros2 topic echo /chatter
```

## 관찰 포인트
- C++ talker와 Python listener의 번호가 3회 이상 일치하는가? 표준적으로 `roscore` 없이 DDS discovery가 작동하는가?
- `ros2 topic info -v`에서 publish/subscribe endpoint 수와 reliability·durability·history/depth를 읽는다.
- ROS 2 CLI 데몬은 ROS 1 마스터와 동일한 중앙 데이터 중개자가 아니다.
- Quality-of-Service는 호환성 정책이기도 하다. RELIABLE 요청 subscriber는 BEST_EFFORT 제공 publisher와 연결되지 않을 수 있다. 이 실습은 packet-loss 성능 검증이 아니다.

## 교육용 응용·합격
원고의 서빙 로봇에서 LiDAR, 모터 명령에 각기 다른 QoS 정책이 필요한 이유를 작성한다. **완료 조건:** Jazzy 확인·talker/listener 3회 통신·노드 2개·`/chatter` 타입 및 QoS 출력 확인. **NOT_RUN:** ROS 1 마스터 장애 실험, SROS2 암호화, Zero-copy 성능, 실물 하드웨어.

## 결과 기록

실습 환경, Git SHA, 실행 출력, 오류와 복구 결과를 기록합니다. 초기 문서의 미실행 표시는 기존 개발 검수 기록에 보존되며, 독자의 실측 결과는 직접 확인합니다.

## 종료 및 복구

실행 중인 해당 실습 노드와 관찰 명령은 각 터미널에서 Ctrl+C로 종료하고 셸 프롬프트 복귀를 확인합니다. 다른 장 overlay와 혼용했다면 새 터미널에서 해당 실습의 source 순서를 다시 적용합니다.

[다음 실습](LAB_1_2_GUIDE_KO.md) · [1장 목차](../README.md)
