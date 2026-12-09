"""Simulation-only, deterministic FSM shared by the existing Ch10 entrypoints."""
from enum import Enum
import math
import numpy as np
from .generalized_gait_planner import GeneralizedGaitPlanner, GAIT_LIBRARY
from .trajectory_generator import TrajectoryGenerator
from .inverse_kinematics import (InverseKinematics, hip_origin, JOINT_LIMITS,
    STAND_REFERENCE, LATERAL_OFFSET, THIGH_LENGTH, CALF_LENGTH,
    THIGH_ORIGIN_PITCH, CALF_ORIGIN_PITCH)

LEGS=('FL','FR','RL','RR')
KINDS=('hip','thigh','calf')
JOINT_NAMES=tuple(f'{leg.lower()}_{kind}_joint' for leg in LEGS for kind in KINDS)
MAX_LINEAR=.30
MAX_YAW=.60
RAMP_SECONDS=6.
GAIT_BLEND_SECONDS=.6
MAX_DT=.1

class RobotState(Enum):
    IDLE=1
    STAND_UP=2
    STAND=3
    LOCOMOTION=4
    RECOVERY=5
    FAULT=6

def valid_velocity(v):
    a=np.asarray(v,dtype=float)
    return (a.shape==(3,) and np.all(np.isfinite(a)) and
            math.hypot(a[0],a[1])<=MAX_LINEAR and abs(a[2])<=MAX_YAW)

def valid_frame(frame,tolerance=0.):
    if set(frame)!=set(LEGS):
        return False
    for q in frame.values():
        a=np.asarray(q,dtype=float)
        if a.shape!=(3,) or not np.all(np.isfinite(a)):
            return False
        if any(not lo-tolerance<=v<=hi+tolerance for v,(lo,hi) in zip(a,JOINT_LIMITS)):
            return False
    return True

def clone(frame):
    return {leg:np.array(q,dtype=float,copy=True) for leg,q in frame.items()}

class TrotController:
    def __init__(self):
        self.gait_planner=GeneralizedGaitPlanner('trot')
        self.traj_gen=TrajectoryGenerator()
        self.ik_solver=InverseKinematics()
        # Reuse the actual Ch09 standing joint target; its neutral foot target
        # is derived from URDF geometry, rather than the old inconsistent height.
        a=THIGH_ORIGIN_PITCH+STAND_REFERENCE[1]
        c=a+CALF_ORIGIN_PITCH+STAND_REFERENCE[2]
        self.neutral_x=-THIGH_LENGTH*math.sin(a)-CALF_LENGTH*math.sin(c)
        self.target_height=THIGH_LENGTH*math.cos(a)+CALF_LENGTH*math.cos(c)
        self.base_foot_pos=self.get_nominal_foot_positions(self.target_height)
        self.requested=('trot',2.,.05,0.,0.)
        self.applied=self.requested
        self.reset()

    def get_nominal_foot_positions(self,height):
        out={}
        for leg in LEGS:
            p=hip_origin(leg)
            p += np.array([self.neutral_x,(1 if leg.endswith('L') else -1)*LATERAL_OFFSET,-height])
            out[leg]=p
        return out

    def reset(self):
        self.state=RobotState.IDLE
        self.state_time=0.
        self.initial=None
        self.last_valid={}
        self.amplitude=0.
        self.velocity=np.zeros(3)
        self.last_velocity=np.zeros(3)
        self.motion_active=False
        self.fault_reason=''
        self.last_foot_targets={}

    def initialize(self,measured):
        if self.state!=RobotState.IDLE or not valid_frame(measured,tolerance=.01):
            return False
        lo,hi=np.array(JOINT_LIMITS).T
        # Tiny sensor overshoot may be clipped to strict command limits.
        self.initial={leg:np.clip(q,lo,hi) for leg,q in measured.items()}
        self.last_valid=clone(self.initial)
        self._transition_to(RobotState.STAND_UP)
        return True

    def configure(self,gait,frequency,height,crouch=0.,x_bias=0.):
        if (gait not in GAIT_LIBRARY or not math.isfinite(frequency) or not .5<=frequency<=3.
            or not math.isfinite(height) or not .0<=height<=.08
            or not math.isfinite(crouch) or not .0<=crouch<=.08
            or not math.isfinite(x_bias) or not 0.<=x_bias<=.15):
            return False
        self.requested=(gait,float(frequency),float(height),float(crouch),float(x_bias))
        return True

    def _apply_at_neutral(self):
        gait,freq,height,crouch,x_bias=self.requested
        self.gait_planner.activate_at_neutral(gait)
        self.gait_planner.current_gait.frequency=freq
        self.traj_gen.step_height=height
        self.applied=self.requested

    def set_velocity(self,velocity,active=True):
        if not valid_velocity(velocity):
            self.request_stop()
            return False
        self.velocity=np.asarray(velocity,dtype=float).copy()
        self.motion_active=bool(active)
        return True

    def update_command(self,msg):
        v=(msg.linear.x,msg.linear.y,msg.angular.z)
        return self.set_velocity(v,active=valid_velocity(v) and
                                 (math.hypot(v[0],v[1])>.01 or abs(v[2])>.01))

    def request_stop(self):
        self.motion_active=False
        self.velocity=np.zeros(3)

    def _transition_to(self,state):
        self.state=state
        self.state_time=0.

    def _solve_leg_ik(self,name,target):
        local=np.asarray(target)-hip_origin(name)
        return self.ik_solver.solve(*local,is_right_leg=name.endswith('R'),
                                    reference=self.last_valid.get(name,STAND_REFERENCE))

    def _accept(self,frame):
        if not valid_frame(frame):
            self.request_stop()
            self.fault_reason='invalid complete IK frame; holding last validated frame'
            self._transition_to(RobotState.FAULT)
            return clone(self.last_valid) if self.last_valid else {}
        self.last_valid=clone(frame)
        return clone(frame)

    def run_step(self,dt):
        if not math.isfinite(dt) or not 0<dt<=MAX_DT:
            self.request_stop()
            return {}
        self.state_time+=dt
        if self.state==RobotState.IDLE:
            return {}
        if self.state==RobotState.FAULT:
            return clone(self.last_valid) if self.last_valid else {}
        if self.state==RobotState.STAND_UP:
            s=min(1.,self.state_time/RAMP_SECONDS)
            w=s*s*(3.-2.*s)
            frame={leg:self.initial[leg]+w*(np.asarray(STAND_REFERENCE)-self.initial[leg]) for leg in LEGS}
            result=self._accept(frame)
            if s>=1. and self.state!=RobotState.FAULT:
                self._apply_at_neutral()
                self._transition_to(RobotState.STAND)
            return result
        if self.state==RobotState.STAND:
            if self.requested!=self.applied:
                self._apply_at_neutral()
            frame={leg:self._solve_leg_ik(leg,self.base_foot_pos[leg]) for leg in LEGS}
            result=self._accept(frame)
            if self.motion_active and self.state!=RobotState.FAULT:
                self.gait_planner.current_time=0.
                self.amplitude=0.
                self._transition_to(RobotState.LOCOMOTION)
            return result
        if self.state==RobotState.LOCOMOTION and (not self.motion_active or self.requested!=self.applied):
            self._transition_to(RobotState.RECOVERY)
        if self.state==RobotState.LOCOMOTION:
            self.amplitude=min(1.,self.amplitude+dt/GAIT_BLEND_SECONDS)
            self.last_velocity=self.velocity.copy()
        else:
            self.amplitude=max(0.,self.amplitude-dt/GAIT_BLEND_SECONDS)
        self.gait_planner.update(dt)
        cfg=self.gait_planner.current_gait
        states=self.gait_planner.get_leg_states()
        # Calibrated simulator-only sagittal stride feedforward. This is NOT an
        # extra /cmd_vel or an odometry velocity. It vanishes at neutral recovery.
        gait_velocity=self.last_velocity.copy()
        gait_velocity[0]+=self.applied[4]
        speed=math.hypot(*gait_velocity[:2])
        if speed>MAX_LINEAR:gait_velocity[:2]*=MAX_LINEAR/speed
        self.last_foot_targets={leg:self.traj_gen.generate(leg,*states[leg],gait_velocity,
            T_cycle=1./cfg.frequency,duty_factor=cfg.duty_factor,
            nominal_pos=self.base_foot_pos[leg],amplitude=self.amplitude) for leg in LEGS}
        # Continuous common-body height adjustment: no change to standing goal.
        # Blend with the same locomotion amplitude; exact neutral recovery at zero.
        crouch=self.applied[3]*self.amplitude
        for target in self.last_foot_targets.values():target[2]+=crouch
        frame={leg:self._solve_leg_ik(leg,target) for leg,target in self.last_foot_targets.items()}
        result=self._accept(frame)
        if self.state==RobotState.RECOVERY and self.amplitude<=0.:
            self.last_velocity=np.zeros(3)
            self._apply_at_neutral()
            self._transition_to(RobotState.STAND)
        return result

    def effective_velocity(self):
        if self.state in (RobotState.LOCOMOTION,RobotState.RECOVERY):
            return self.last_velocity*self.amplitude
        return np.zeros(3)
