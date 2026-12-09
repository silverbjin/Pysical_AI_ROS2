#!/usr/bin/env python3
"""Interactive 10.4 viewer: actual URDF default; hypothetical sliders labeled."""
import argparse
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import Slider,RadioButtons,Button
from test_ik import load_model,skeleton,hypothetical_chain
from my_quadruped_bot.inverse_kinematics import InverseKinematics
from verify_urdf_kinematics import within_limits

def launch_interactive_ik(urdf=None,save=None,show=True,self_test=False):
    chains=load_model(urdf)
    solver=InverseKinematics()
    fig=plt.figure(figsize=(11,8))
    ax=fig.add_axes([.06,.32,.65,.64],projection='3d')
    status=fig.text(.72,.65,'',fontsize=10,va='top')
    radio=RadioButtons(fig.add_axes([.76,.79,.16,.13]),('FL','FR','RL','RR'))
    sliders={}
    for label,y,bounds,initial in [('X',.24,(-.5,.5),0.),('Y',.18,(-.4,.4),.05),('Z',.12,(-.55,.2),-.45),
                                  ('l1',.26,(.02,.10),.05),('l2',.19,(.1,.35),.25),('l3',.12,(.1,.35),.25)]:
        left,width=(.16,.49) if label in ('X','Y','Z') else (.78,.17)
        sliders[label]=Slider(fig.add_axes([left,y,width,.026]),label,*bounds,valinit=initial,valstep=.005)
    reset=Button(fig.add_axes([.8,.035,.14,.047]),'URDF lengths')
    current={}
    def update(_=None):
        leg=radio.value_selected.lower()
        l1,l2,l3=[sliders[k].val for k in ('l1','l2','l3')]
        target=np.array([sliders[k].val for k in ('X','Y','Z')])
        solver.l1,solver.l2,solver.l3=l1,l2,l3
        chain=hypothetical_chain(chains[leg],l1,l2,l3)
        q=solver.solve(*target,is_right_leg=leg.endswith('r'))
        ax.clear()
        ax.scatter(*target,c='red',marker='x',s=70,label='Requested target')
        actual=np.allclose([l1,l2,l3],[.05,.25,.25],rtol=0,atol=1e-12)
        model='ACTUAL URDF' if actual else 'HYPOTHETICAL lengths only'
        if within_limits(chain,q):
            points=skeleton(chain,q)
            error=float(np.linalg.norm(points[-1]-target))
            if error<=.001:
                ax.plot(*points.T,marker='o',linewidth=3,label='Independent FK')
                text=f'Valid IK\n{leg.upper()}\nq (rad)\n'+ '\n'.join(f'{x:+.4f}' for x in q)+f'\nError {error:.3e} m'
                current.update(valid=True,error=error,model=model)
            else:
                text=f'FAIL: FK error {error:.3e} m';current.update(valid=False,error=error,model=model)
        else:
            text='No solution within joint limits';current.update(valid=False,error=None,model=model)
        status.set_text(model+'\n\n'+text)
        ax.set(xlim=(-.6,.6),ylim=(-.6,.6),zlim=(-.6,.6),xlabel='X (m)',ylabel='Y (m)',zlabel='Z (m)',title='Hip-local target and URDF joint angles')
        ax.set_box_aspect((1,1,1));ax.legend(loc='upper left')
        fig.canvas.draw_idle()
    for s in sliders.values():s.on_changed(update)
    def leg_change(label):
        sliders['Y'].set_val(abs(sliders['Y'].val) if label.endswith('L') else -abs(sliders['Y'].val))
        update()
    radio.on_clicked(leg_change)
    reset.on_clicked(lambda _: [sliders[k].reset() for k in ('l1','l2','l3')])
    update()
    if self_test:
        assert current['valid'] and current['model']=='ACTUAL URDF'
        radio.set_active(1)
        assert current['valid'] and current['error']<=.001
        sliders['X'].set_val(.5);sliders['Z'].set_val(-.55)
        assert not current['valid']
        sliders['X'].set_val(0.);sliders['Z'].set_val(-.45)
        sliders['l2'].set_val(.3)
        assert current['model'].startswith('HYPOTHETICAL')
        for k in ('l1','l2','l3'):sliders[k].reset()
        assert current['valid'] and current['model']=='ACTUAL URDF'
        print('IK_INTERACTIVE_CALLBACKS_PASS')
    if save is not None:fig.savefig(save,dpi=120)
    if show:plt.show()
    else:plt.close(fig)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--urdf',type=Path);p.add_argument('--save',type=Path);p.add_argument('--no-show',action='store_true');p.add_argument('--self-test',action='store_true')
    a=p.parse_args();launch_interactive_ik(a.urdf,a.save,not a.no_show,a.self_test)
