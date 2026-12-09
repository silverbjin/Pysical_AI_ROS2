#!/usr/bin/env python3
"""Real deterministic controller-core test, no mocks/Gazebo/GUI."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent/"src/my_quadruped_bot"))
from my_quadruped_bot.controller_core import TrotController,RobotState,LEGS,valid_frame
from my_quadruped_bot.inverse_kinematics import STAND_REFERENCE

def test_fsm():
    c=TrotController()
    assert c.run_step(.01)=={}
    assert not c.initialize({leg:[float('nan'),0,0] for leg in LEGS})
    assert c.initialize({leg:[0,0,0] for leg in LEGS})
    for _ in range(601):
        q=c.run_step(.01);assert valid_frame(q)
    assert c.state==RobotState.STAND
    assert all(np.linalg.norm(q[leg]-STAND_REFERENCE)<1e-9 for leg in LEGS)
    for vel in [(0.15,0,0),(0,0,.2)]:
        assert c.set_velocity(vel)
        for _ in range(200):assert valid_frame(c.run_step(.01))
        assert c.state==RobotState.LOCOMOTION and c.amplitude>.99
        c.request_stop()
        for _ in range(70):assert valid_frame(c.run_step(.01))
        assert c.state==RobotState.STAND and c.amplitude==0.
    assert c.set_velocity([.1,0,0])
    for _ in range(100):assert valid_frame(c.run_step(.01))
    assert c.configure('pace',2.,.05)
    for _ in range(150):assert valid_frame(c.run_step(.01))
    assert c.applied[0]=='pace' and c.state==RobotState.LOCOMOTION
    assert c.run_step(float('nan'))=={}
    for _ in range(70):assert valid_frame(c.run_step(.01))
    assert c.state==RobotState.STAND
    assert not c.set_velocity([float('nan'),0,0])
    assert not c.configure('invalid',2.,.05)
    c.set_velocity([.1,0,0])
    c.ik_solver.solve=lambda *a,**k:None
    q=c.run_step(.01)
    assert c.state==RobotState.FAULT and valid_frame(q)
    print('G04_CORE_FSM_PASS')

def test_crouch_candidate():
    # Same measured stand and corrected IK; only the dynamic height is adjusted.
    c=TrotController()
    assert c.initialize({leg:[0,0,0] for leg in LEGS})
    assert c.configure('trot',1.25,.07,.06)
    for _ in range(601):q=c.run_step(.01);assert valid_frame(q)
    assert c.state==RobotState.STAND
    assert all(np.linalg.norm(q[leg]-STAND_REFERENCE)<1e-9 for leg in LEGS)
    for vel in ([0,0,0],[.15,0,0],[0,0,.2]):
        assert c.set_velocity(vel,active=True)
        for _ in range(250):assert valid_frame(c.run_step(.01))
        assert c.amplitude==1. and c.applied[3]==.06
        c.request_stop()
        for _ in range(70):q=c.run_step(.01);assert valid_frame(q)
        assert c.state==RobotState.STAND
        assert all(np.linalg.norm(q[leg]-STAND_REFERENCE)<1e-9 for leg in LEGS)
    assert not c.configure('trot',1.25,.07,.09)
    print('G06_CROUCH_CORE_CONTRACT_PASS')
def test_sagittal_feedforward():
    c=TrotController()
    assert c.initialize({leg:[0,0,0] for leg in LEGS})
    assert c.configure('trot',1.25,.07,.06,.15)
    for _ in range(601):assert valid_frame(c.run_step(.01))
    for vel in ([0,0,0],[.15,0,0],[0,0,.2],[-.15,0,0]):
        assert c.set_velocity(vel,active=True)
        for _ in range(250):assert valid_frame(c.run_step(.01))
        assert np.allclose(c.effective_velocity(),vel)
        c.request_stop()
        for _ in range(70):q=c.run_step(.01);assert valid_frame(q)
        assert c.state==RobotState.STAND
        assert np.allclose(c.effective_velocity(),[0,0,0])
        assert all(np.linalg.norm(q[leg]-STAND_REFERENCE)<1e-9 for leg in LEGS)
    assert not c.configure('trot',1.25,.07,.06,.151)
    print('G06_X_FEEDFORWARD_CORE_CONTRACT_PASS')

if __name__=='__main__':
    test_fsm()
    test_crouch_candidate()
    test_sagittal_feedforward()
