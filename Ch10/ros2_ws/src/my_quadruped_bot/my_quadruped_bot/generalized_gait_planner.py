"""Gait phase scheduler; a phase switch is not by itself a physical transition."""
import math
import numpy as np

class GaitConfig:
    def __init__(self, name, duty_factor, offsets, frequency):
        self.name=name
        self.duty_factor=duty_factor
        self.offsets=np.array(offsets,dtype=float)
        self.frequency=frequency

    def copy(self):
        return GaitConfig(self.name,self.duty_factor,self.offsets.copy(),self.frequency)

# [FL, FR, RL, RR]
GAIT_LIBRARY={
    'trot':GaitConfig('trot',0.5,[0.,0.5,0.5,0.],2.0),
    'pace':GaitConfig('pace',0.5,[0.,0.5,0.,0.5],2.0),
    'bound':GaitConfig('bound',0.5,[0.,0.,0.5,0.5],2.5),
    'crawl':GaitConfig('crawl',0.75,[0.,0.5,0.25,0.75],1.0),
}

class GeneralizedGaitPlanner:
    def __init__(self,initial_gait='trot'):
        self.current_gait=GAIT_LIBRARY[initial_gait].copy()
        self.next_gait=None
        self.current_time=0.
        self.cycle_completed=False

    def set_gait(self,gait_name):
        """Schedule at a cycle boundary. Caller must ensure physical continuity."""
        if gait_name not in GAIT_LIBRARY:
            return False
        self.next_gait=None if gait_name==self.current_gait.name else GAIT_LIBRARY[gait_name].copy()
        return True

    def activate_at_neutral(self,gait_name):
        """For controller use only after foot targets reach a neutral stance."""
        if gait_name not in GAIT_LIBRARY:
            raise ValueError(f'Unknown gait {gait_name}')
        self.current_gait=GAIT_LIBRARY[gait_name].copy()
        self.next_gait=None
        self.current_time=0.
        self.cycle_completed=False

    def update(self,dt):
        if not math.isfinite(dt) or dt<0:
            raise ValueError('dt must be finite and nonnegative')
        f=self.current_gait.frequency
        if not math.isfinite(f) or f<=0:
            raise ValueError('frequency must be positive and finite')
        period=1./f
        elapsed=self.current_time+dt
        self.cycle_completed=elapsed>=period
        if self.cycle_completed and self.next_gait is not None:
            # Preserve the overshoot in the new gait, not the old period.
            elapsed-=period
            self.current_gait=self.next_gait
            self.next_gait=None
            period=1./self.current_gait.frequency
        self.current_time=elapsed%period

    def is_cycle_completed(self):
        return self.cycle_completed

    def get_leg_states(self):
        gait=self.current_gait
        phi_global=(self.current_time*gait.frequency)%1.
        result={}
        for name,offset in zip(('FL','FR','RL','RR'),gait.offsets):
            phi=(phi_global+offset)%1.
            if phi<gait.duty_factor:
                result[name]=(phi/gait.duty_factor,False)
            else:
                result[name]=((phi-gait.duty_factor)/(1.-gait.duty_factor),True)
        return result
