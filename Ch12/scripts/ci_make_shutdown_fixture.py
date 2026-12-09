"""CI-only deterministic zero-action policy; no training and no owner checkpoint."""
import json
import sys
from pathlib import Path
import numpy as np
import torch
from stable_baselines3 import PPO
from quadruped_rl.ppo import make_env, SCHEMAS

root = Path(sys.argv[1])
(root/'best_model').mkdir(parents=True, exist_ok=False)
kwargs = {'max_episode_steps': 1000}
torch.set_num_threads(1)
env = make_env('locomotion', kwargs)
try:
    model = PPO('MlpPolicy', env, n_steps=8, batch_size=8, seed=42, device='cpu')
    with torch.no_grad():
        for parameter in model.policy.parameters():
            parameter.zero_()
    obs, _ = env.reset(seed=42)
    action, _ = model.predict(obs, deterministic=True)
    assert np.array_equal(action, np.zeros(12))
    model.chapter12_schema = SCHEMAS['locomotion']
    model.chapter12_env_kwargs = kwargs
    assert model.num_timesteps == 0
    model.save(root/'best_model/best_model.zip')
    (root/'manifest.json').write_text(json.dumps(dict(
        format_version=1, task='locomotion', observation_schema=SCHEMAS['locomotion'],
        normalization='none', env_kwargs=kwargs, observation_size=48,
        action_size=12, versions={'numpy':np.__version__},
        ci_fixture='zero_action_untrained', training_transitions=0), indent=2)+'\n')
finally:
    env.close()
