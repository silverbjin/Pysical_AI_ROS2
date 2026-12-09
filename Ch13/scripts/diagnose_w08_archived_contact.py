"""Offline collision reconstruction only; never step physics or load a policy."""
import hashlib
import json
import os
from pathlib import Path
import sys
from collections import defaultdict

import mujoco
import numpy as np
import scipy

root = Path.cwd()
raw = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]).resolve()
case = raw / 'basic/case'
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

assert (raw / 'source_sha.txt').read_text().strip() == 'ad0e75b9830380f19ac06cb76dc0974190cbf7cd'
assert sha(case / 'source_manifest.json') == 'f4199ebc6583ba2ad51072cd8ba1ca49475fc3e380ba18084c6be3fcbf010a7f'
assert sha(case / 'scenario.json') == '46de368012c0baec68c11bc26a8c2a8151a142c59cb3e9fbc719990468b4b2b5'
manifest = json.loads((case / 'source_manifest.json').read_text())
assert len(manifest['source']) == 407
for path, digest in manifest['source'].items():
    assert sha(root / path) == digest, path
assets = root.parent / 'upstream-iit-locomanipulation-d010212'
assert len(manifest['assets']) == 94
for item in manifest['assets']:
    p = assets / item['path']
    assert p.stat().st_size == item['bytes'] and sha(p) == item['sha256'], item['path']
assert (mujoco.__version__, np.__version__, scipy.__version__) == ('3.13.0', '2.5.4', '1.18.1')
os.environ['CH13_VALIDATION_PROFILE'] = 'carry_v1'
os.environ['CH13_VALIDATION_SCENARIO'] = 'level2_obstacles'
os.environ['CH13_EXPERIMENTAL_SE2'] = '0'
for pkg in ('ch13_navigation_reuse', 'ch13_manipulation_reuse', 'ch13_system_validation'):
    sys.path.insert(0, str(root / 'Ch13/ros2_ws/src' / pkg))
from ch13_manipulation_reuse.pick_scene import make_pick_model, contact_allowed
from ch13_system_validation.scenarios import active_scenario
assert json.loads(json.dumps(active_scenario().record())) == json.loads((case / 'scenario.json').read_text())
model = make_pick_model(assets / 'robot_model/scene_rough.xml')
assert (model.nq, model.nv, model.nu) == (34, 32, 19)
data = mujoco.MjData(model)
rows = [json.loads(x) for x in (case / 'last_stop_500hz.jsonl').read_text().splitlines() if x]
assert rows and len(rows) <= 2000
hits = defaultdict(list)
for row in rows:
    mujoco.mj_resetData(model, data)
    data.qpos[:] = row['qpos']
    data.qvel[:] = row['qvel']
    mujoco.mj_forward(model, data)  # no mj_step, no policy or motion commands
    for c in data.contact:
        a, b = int(c.geom1), int(c.geom2)
        ba, bb = [model.body(int(model.geom_bodyid[i])).name for i in (a,b)]
        if {ba, bb} != {'RR_calf', 'world'} or not any(model.geom_group[i] == 5 for i in (a,b)):
            continue
        if ba == 'world':
            a, b = b, a
        name = model.geom(b).name
        assert not contact_allowed('RR_calf', 'world', 'WAITING', False)
        hits[name].append({'sim_s': row['sim_s'], 'distance_m': float(c.dist), 'robot_geom': model.geom(a).name, 'robot_geom_id': a, 'world_geom_id': b})
summary = {k: {'contacts':len(v), 'first':v[0], 'last':v[-1], 'minimum_distance_m':min(x['distance_m'] for x in v)} for k,v in hits.items()}
result = {'diagnostic':'RECONSTRUCTED_CANDIDATE' if hits else 'NO_MATCH_IN_SAVED_SAMPLES', 'scope':'geometry-only reconstruction of archived poses; actuator PD and original collision-step state not reproduced', 'source_manifest_sha256':sha(case / 'source_manifest.json'), 'source_verified':407, 'asset_verified':94,'sample_count':len(rows),'first_sim_s':rows[0]['sim_s'],'last_sim_s':rows[-1]['sim_s'],'candidates':summary,'mission_reexecuted':False,'physical_acceptance':'FAIL_PRESERVED','exact_original_contact':'NOT_PROVEN'}
out.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
