#!/usr/bin/env python3
"""Ch10 50Hz entrypoint; shares the validated simulation FSM/ROS contract."""
from .trot_controllerFSM import TrotControllerNode, run_node

class StandUpNode(TrotControllerNode):
    def __init__(self):
        super().__init__(node_name='stand_up_node',rate=50.0,motion_enabled=False,publish_odom=False)

def main(args=None):run_node(StandUpNode,args)
if __name__=='__main__':main()
