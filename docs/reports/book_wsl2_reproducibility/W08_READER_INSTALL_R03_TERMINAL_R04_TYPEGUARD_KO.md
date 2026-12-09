# W08 R03 종료 및 R04 Python 의존성 보완

R03 run 48232787122 / job 148060481991 / PIN 703d498c0f69a9cbba4a37765fd82d68c1cd4a53. 202초, failure. artifact 16250589218, ZIP 84,853 bytes, SHA256 1610da9a8f694372b8470e46e6fa542082b351bbfa651cc3de59fc84a9e337d0, 독립 CRC 및 26/26 내부 해시, PIN 일치.

- BT 5개 exact deb 다운로드 및 SHA256 성공, 외부 94개 최초 준비/재확인 성공, 8개 package build 및 설치 audit 성공(44/24/6/75). 기존 venv inference freeze 그대로.
- 최초 실패: pip check에서 generate-parameter-library-py 0.7.6의 typeguard 미설치. 초기 PyYAML 경고는 기존 freeze 설치로 해소. prefix/rosdep/BT 회귀는 실행 전 중단됨.
- R04: 일반 독자 13.5 준비4에 typeguard==4.4.4 고정 및 pip check 추가. 역사 pip-freeze/BT lock/동결 manifest/제품 소스 수정 없음. rosdep failure가 BT 독립 회귀의 증거 수집을 막지 않도록 하되 최종 exit는 rosdep 실패 유지. 정확한 현재 guide 재검수 필요. 신규 WSL2/mission 실행 없음.
- CI R03 범위 성공 재사용 근거 보존; R04는 신규 독자 설치 명령의 정확한 순서 검수로 필요한 재실행. 실제 Owner/신규 OS/권리 HOLD 유지. 사용자 추가 요청 없음. main/reader 변경 없음.
