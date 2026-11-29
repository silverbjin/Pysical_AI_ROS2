# G09-R10 G02-B — NTP 실제 통신 경계 진단

승인 범위: 일반 시작 1회, UDP123 제한 캡처, resync/rediscover 1회, 기존 설정 보존 및 Stopped 복원. 이전 G02 실제 180초 Running/동기화 실패 증거 재사용. Pktmon 전역 세션/필터는 idle+empty를 명시적으로 확인할 때만 시작하며 unknown은 HOLD. NIC capture 128B, 16MiB circular (손실/회전 가능성은 별도 검토), ETL 및 PCAPNG 보존; stripchart는 캡처 밖에서 실행. 필터 전체 삭제는 정확히 소유한 단일 필터 readback 일치할 때만 수행. 시스템 전역 자원은 다른 도구의 동시 사용과 원자적으로 격리되지 않으므로 강제 종료/외부 변경 시 수동 검토 필요. 실제 최초 경계는 Owner 패킷 증거 전 미확정. 현재 CI probe 및 분석기/fixture 미완료, 배포 금지. Microsoft https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/pktmon-start ; https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/pktmon-filter-add ; https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/pktmon-etl2pcap .

## 1차 실제 CI RED
Run 46211226444: raw SHA 및 parser PASS. Windows Server2022의 실제 빈 필터 출력은 `Packet Filters:\r\n    None`으로 기존 문서 사례의 문구와 달라 preflight 차단. 기존 설정 무변경, capture NOT_RUN. 실제 출력 fixture를 추가해 정확한 빈 필터 문구만 허용; 알 수 없는 출력은 여전히 HOLD.

## 오프라인 분석기
PCAPNG EPB/IPv4/IPv6/VLAN, UDP123 양방향 포트, Local 주소와 DNS peer 정황, NTP mode3/4 및 요청 Transmit↔응답 Originate 정확한 대응, LI/stratum/zero timestamp/version 확인, duplicate header 억제. packet header 후보이지 NTP 인증이나 서비스 수용 증명 아님. 미지원 링크/단편/절단 및 무패킷은 별도 기록; 캡처 손실/회전/관측 위치 때문에 부재로 단정 금지. ZIP/manifest/source 독립 검수 후 오프라인 분석. 사용자 PC에 Python 설치 요구 없음.

## 실제 API 검수 및 안전 경계 강화
Run 46211293866 실제 Server2022 capture/filter/convert/cleanup roundtrip PASS. Run 46211394341 actual probe + offline parser 9/9 PASS. Native 출력에서 # Name Protocol Port 단일 행을 확인하여 exact 4-line filter readback 적용, partial mutation 복원 및 capture owner/filter drift 점검 강화. Owner의 실제 한국어 pktmon 출력은 아직 확보되지 않았으며 지원하지 않는 출력은 fail-closed. 18 lifecycle fixtures per shell, 실제 native capture/convert two shells, 1 read-only CI stripchart, no live W32Time mutation. Capture status path 및 sole filter 동시 확인은 best-effort ownership; atomic isolation 아님. 재동기화 이후 60초 추가 관측, 이전 180초 실험 반복 아님. Restore 전에 신규 start event 확인, 최종 외부 측정 이후 상태도 재확인. 패킷은 offline analyzer로 별도 검수.

## 종료 안전성 추가 보강
Run 46211599746 pwsh 18/18 fixture 및 실제 capture roundtrip 성공 확인. 기존 filter-drift fixture는 소유 세션 정지를 보류하는 설계였으나 이는 capture 잔류 위험이 있으므로 변경: 정확한 ETL 경로의 소유 세션은 정지하고, 외부/미확인 filter는 보존한다. 다른 ETL 경로의 세션은 절대 중지하지 않는다. 상태 판별은 whole path value, native locale/version 기록. 실제 CI raw hash guard, real no-mutation entrypoint archive, 실제 native PCAP 구조 파싱 및 19개 isolated fixture per shell을 검수한다. PCAPNG 빈 파일은 invalid, 유효 empty section만 허용. 원본에 개인 IP 등이 있어 공개하지 않는다.

## 실제 출력 CRLF 회귀 수정
Run 46211765607 pwsh job141186842949 RED: native active status includes CRLF and full exact ETL path; multiline regex end anchor did not consume CR, ownership falsely unconfirmed, cleanup refused (CI ephemeral runner only, no W32Time mutation). Split native output into lines before whole path match; add CRLF exact-path, suffix and foreign-path fixtures. No release from RED candidate.

## 실제 entrypoint 및 fixture RED 수정
Run 46211869791: both Windows shells native capture/cleanup/PCAP parse and actual no-mutation entrypoint HOLD/ZIP PASS, parser PASS. Both healthy fixtures stopped before mutation: runtime fingerprint path was incorrectly assembled as System32pktmon.exe by generated JS string escaping. Use nested Join-Path; no global path changes. Native PCAP had zero packet blocks, not a network result. No owner release from RED candidate.
