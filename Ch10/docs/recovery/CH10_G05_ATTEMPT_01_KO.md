# G05 CI 첫 실행 실패 분석

- Run 48190595190 / artifact 16231556747 / source c14204ccf644628fff1484a5af3de71d885f3943
- ZIP SHA256 `9764de0b920d41b2c695e3f5cf89ace552b092d2a7f7f269643b0ccd5ef22ad5` 원본 대조.
- 실제 Gazebo spawn 성공 메시지가 콘솔에는 있지만 spawn.log는 0 bytes. stderr 미수집으로 grep 실패. 수명주기 receipt: SPAWN, rc=1, 잔류 그룹 없음, shutdown RED 없음.
- 단일 다리/기립 물리 판정 NOT_RUN. 실패를 보존하고 stderr 병합만 수정하여 기존 게이트 그대로 재검수.
