#!/usr/bin/env python3
"""Analytic IK returning URDF joint commands, not geometric pitch angles."""
import itertools
import math
import numpy as np

HIP_X, HIP_Y, HIP_Z = .25, .10, 0.
LATERAL_OFFSET = .05
THIGH_LENGTH = CALF_LENGTH = .25
THIGH_ORIGIN_PITCH, CALF_ORIGIN_PITCH = 1.2, -2.4
JOINT_LIMITS = ((-.8,.8),(-1.,4.),(-2.8,2.8))
STAND_REFERENCE = (0.,-.6,1.2)


def hip_origin(leg):
    if leg not in ('FL','FR','RL','RR'):
        raise ValueError(f'unknown leg {leg}')
    return np.array([HIP_X if leg[0]=='F' else -HIP_X,
                     HIP_Y if leg[1]=='L' else -HIP_Y, HIP_Z])


def equivalents(angle, bounds):
    lo,hi=bounds
    # The URDF limits are bounded. Enumerate every equivalent angle in range.
    for n in range(math.ceil((lo-angle-1e-10)/math.tau),math.floor((hi-angle+1e-10)/math.tau)+1):
        yield min(hi,max(lo,angle+math.tau*n))


class InverseKinematics:
    """Hip-frame input in metres; URDF command radians or None on failure.

    Explicit geometry constants are checked against expanded Xacro in CI.
    Adjustable l1/l2/l3 remain available only to the educational viewer;
    runtime callers use default geometry. No unreachable-target projection.
    """
    def __init__(self, leg_config=None):
        if leg_config is not None:
            raise ValueError('leg_config is not supported; use the actual URDF geometry')
        self.l1=LATERAL_OFFSET
        self.l2=THIGH_LENGTH
        self.l3=CALF_LENGTH

    def solve(self,x,y,z,is_right_leg=False,reference=None):
        qref=np.asarray(STAND_REFERENCE if reference is None else reference,dtype=float)
        if qref.shape!=(3,) or not np.all(np.isfinite(qref)):
            return None
        if not all(math.isfinite(v) for v in (x,y,z,self.l1,self.l2,self.l3)):
            return None
        if min(self.l1,self.l2,self.l3)<=0:
            return None
        d=-self.l1 if is_right_leg else self.l1
        # Early bounds avoid overflow for very large finite input.
        if abs(x)>self.l2+self.l3+1e-10 or math.hypot(y,z)>math.hypot(d,self.l2+self.l3)+1e-10:
            return None
        radial2=y*y+z*z-d*d
        if radial2 < -1e-12:
            return None
        depth=math.sqrt(max(0.,radial2))
        candidates=[]
        for zp in (-depth,depth):
            qhip=math.atan2(z,y)-math.atan2(zp,d)
            reach2=x*x+zp*zp
            ck=(reach2-self.l2**2-self.l3**2)/(2*self.l2*self.l3)
            if not -1.-1e-10<=ck<=1.+1e-10:
                continue
            knee=math.acos(min(1.,max(-1.,ck)))
            for k in (-knee,knee):
                # At exact folded singularity, thigh pitch is free; preserve reference.
                if reach2<=1e-20 and abs(self.l2-self.l3)<=1e-10:
                    t=min(JOINT_LIMITS[1][1],max(JOINT_LIMITS[1][0],qref[1]))+THIGH_ORIGIN_PITCH
                else:
                    t=math.atan2(-x,-zp)-math.atan2(self.l3*math.sin(k), self.l2+self.l3*math.cos(k))
                for q in itertools.product(equivalents(qhip,JOINT_LIMITS[0]),
                      equivalents(t-THIGH_ORIGIN_PITCH,JOINT_LIMITS[1]),
                      equivalents(k-CALF_ORIGIN_PITCH,JOINT_LIMITS[2])):
                    candidates.append(np.asarray(q))
        if not candidates:
            return None
        return min(candidates,key=lambda q:float(np.dot(q-qref,q-qref)))
