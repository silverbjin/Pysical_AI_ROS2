#!/usr/bin/env python3
"""Ch10 50Hz entrypoint; shares the validated simulation FSM/ROS contract."""
from .trot_controllerFSM import TrotControllerNode, run_node

class QuadrupedControllerROS2(TrotControllerNode):
    def __init__(self):
        super().__init__(node_name='quadruped_controller',rate=50.0,parameter_style='ros2')

def main(args=None):run_node(QuadrupedControllerROS2,args)
if __name__=='__main__':main()
