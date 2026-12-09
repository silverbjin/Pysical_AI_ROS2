#!/usr/bin/env python3
"""Ch10 100Hz entrypoint; shares the validated simulation FSM/ROS contract."""
from .trot_controllerFSM import TrotControllerNode, run_node

class QuadrupedController(TrotControllerNode):
    def __init__(self):
        super().__init__(node_name='quadruped_controller',rate=100.0)

def main(args=None):run_node(QuadrupedController,args)
if __name__=='__main__':main()
