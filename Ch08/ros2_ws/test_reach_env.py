"""Optional GUI demonstration; observation and distance reporting only."""
import time

from rl_env import ReachEnv


def main():
    env = ReachEnv(render_mode="human")
    try:
        for episode in range(5):
            obs, _ = env.reset()
            # Observation = qpos, qvel, EE xyz, target xyz.
            print(f"=== Episode {episode + 1} Start. Target Pos: {obs[-3:]} ===")
            step = 0
            while True:
                action = env.action_space.sample()
                obs, reward, terminated, truncated, info = env.step(action)
                # Viewer pacing only, not the physics/control interval.
                time.sleep(0.05)
                step += 1
                if step % 50 == 0:
                    print(f"  [Step {step}] Reward: {reward:.4f}, "
                          f"Dist to Target: {info['distance']:.4f}m")
                if step >= 300:
                    truncated = True
                if terminated or truncated:
                    reason = "Success" if terminated else "Timeout"
                    print(f"Episode {episode + 1} Finished at Step {step}. Reason: {reason}")
                    break
        print("시연 종료: 무작위 행동의 성공률이나 학습 성능을 보장하지 않습니다.")
    finally:
        env.close()


if __name__ == "__main__":
    main()
