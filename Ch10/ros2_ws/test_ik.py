#!/usr/bin/env python3
"""10.4: actual expanded URDF FK/IK verification and an educational plot."""
import argparse
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np
import matplotlib.pyplot as plt

WS=Path(__file__).resolve().parent
sys.path.insert(0,str(WS/'src/my_quadruped_bot'))
sys.path.insert(0,str(WS.parent/'qa/recovery'))
from my_quadruped_bot.inverse_kinematics import InverseKinematics
from verify_urdf_kinematics import read_model, rot, transform, within_limits

def load_model(urdf=None):
    if urdf is not None:return read_model(Path(urdf))
    with tempfile.TemporaryDirectory(prefix='ch10-ik-') as d:
        dest=Path(d)/'robot.urdf'
        with dest.open('wb') as f:
            subprocess.run(['xacro',str(WS/'src/my_quadruped_bot/urdf/robot.urdf.xacro')],
                           stdout=f,check=True,timeout=30)
        return read_model(dest)

def skeleton(chain,q):
    """Generic URDF joint transforms, hip-local origin, no analytic IK formula."""
    T=np.eye(4)
    points=[T[:3,3].copy()]
    for i,j in enumerate(chain):
        r,p,y=j['rpy']
        R=rot([0,0,1],y)@rot([0,1,0],p)@rot([1,0,0],r)
        T=T@transform(R,j['xyz'] if i else [0,0,0])
        if i:points.append(T[:3,3].copy())
        if j['kind']=='revolute':T=T@transform(rot(j['axis'],q[i]),[0,0,0])
    return np.asarray(points)

def hypothetical_chain(chain,l1,l2,l3):
    """Only for teaching length sliders; never modifies actual model/URDF."""
    c=deepcopy(chain)
    c[1]['xyz'][1]=np.copysign(l1,c[1]['xyz'][1])
    c[2]['xyz'][2]=-l2
    c[3]['xyz'][2]=-l3
    return c

def forward_kinematics(q,l1=.05,l2=.25,l3=.25,is_right_leg=False,chain=None):
    if chain is None:chain=load_model()['fr' if is_right_leg else 'fl']
    return skeleton(hypothetical_chain(chain,l1,l2,l3),q)

def run_ik_verification(urdf=None,save=None,show=True):
    chains=load_model(urdf)
    solver=InverseKinematics()
    rng=np.random.default_rng(20261209)
    errors=[];targets=[];demo=None
    for leg,chain in chains.items():
        lo,hi=np.asarray([j['limit'] for j in chain[:3]]).T
        for i,q in enumerate(rng.uniform(lo,hi,(100,3))):
            target=skeleton(chain,q)[-1]
            result=solver.solve(*target,is_right_leg=leg.endswith('r'))
            if not within_limits(chain,result):
                raise AssertionError(f'{leg} sample {i}: no valid IK')
            demo=skeleton(chain,result)
            error=float(np.linalg.norm(demo[-1]-target))
            if not np.isfinite(error) or error>.001:
                raise AssertionError(f'{leg} sample {i}: error={error} m')
            errors.append(error);targets.append(target)
    assert len(errors)==400
    print(f'IK_EDUCATIONAL_PASS samples={len(errors)} max_error_m={max(errors):.12g}')
    fig=plt.figure(figsize=(9,7));ax=fig.add_subplot(111,projection='3d')
    points=np.asarray(targets)
    ax.scatter(*points.T,s=8,alpha=.25,label='Actual URDF reachable targets (hip frame)')
    ax.plot(*demo.T,marker='o',linewidth=3,label='URDF FK skeleton')
    ax.set(xlabel='X (m)',ylabel='Y (m)',zlabel='Z (m)',title='Actual URDF: 400 FK–IK–FK targets')
    ax.set_box_aspect((1,1,1));ax.legend(loc='best')
    if save is not None:fig.savefig(save,dpi=120)
    if show:plt.show()
    else:plt.close(fig)
    return max(errors)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--urdf',type=Path);p.add_argument('--save',type=Path);p.add_argument('--no-show',action='store_true')
    a=p.parse_args();run_ik_verification(a.urdf,a.save,not a.no_show)
