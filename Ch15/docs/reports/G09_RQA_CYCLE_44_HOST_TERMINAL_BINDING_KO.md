# G09 RQA Cycle 44 — mandatory systemd terminal receipt in host stage journal

## 판정
RQA_TERMINAL_RECEIPT_HOST_BINDING_NATIVE_PASS. Native Linux/Windows regression PASS. Actual hosted systemd host/guest fixture PASS. Production and Owner WSL2 acceptance remain HOLD.

## 변경
Cycle43의 actual terminal witness가 caller의 별도 proof로만 남으면 host stage done이 exit0/empty group 주장만으로 발행될 수 있다. Cycle44는 service.validate_completion을 통해 exact request/stage/invocation/MainPID-derived ExecMainPID/natural exit0/property set 및 동일 empty retained group을 검증하고, host.finish_stage에 terminal receipt를 필수화하였다. 전체 receipt를 done에 보존하고 후속 stage의 prior-chain revalidation에서도 다시 검증한다. Wrong InvocationID, signal exit, missing terminal, group drift는 실패한다. Docker stage는 Cycle42의 sealed full-ID lifecycle/fresh census도 별도로 요구한다. Native fixtures의 terminal은 synthetic이며 actual hosted systemd witness와 구분한다.

## 증거
- 구현 f815619b3fa902d9c31886a98f3213a6b15f6577, host binding 3695143b88ec46c00fb53f954867c1896e977a61.
- fixture update 77ee42bb87e6dc6827fa163f01ede6de89740229, 3d44214d9569fc455499f100cf2040418b0a2017, 2a7bcc6f86e26ab90934e988fdfc4fe0d3425cc3, 기능 PIN 9eadc385ab38c83118dab77881dd6e41f99d48b9.
- Runner 46332056730 Linux job141563912079 PASS / Windows job141563911816 PASS. Artifact15338441527 Windows host-profile only 1305 bytes, API digest sha256:e256ecc644b5854f32fa9f9cb5dd8e9b4554fca6eb8884b132c751d2b7a46af0; raw ZIP independent hash 미수행.
- Cycle41/42 Installer 46331585975 Linux/Windows PASS; Cycle43 Installer46331733716 Linux/Windows PASS.

## 다음
Cycle45 fixed local guest control/anchor/launch claim/birth/release/consume/terminal integration, protected source manifest. Actual production coordinator/collector, immutable deployment, independent recovery task, QG07~10/F06/F01/Owner/isolated lab still required. No user PC changes; no merge.
