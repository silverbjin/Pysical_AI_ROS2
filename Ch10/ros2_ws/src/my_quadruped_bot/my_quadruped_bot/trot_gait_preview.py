#!/usr/bin/env python3
"""Ch10 100Hz entrypoint; shares the validated simulation FSM/ROS contract."""
from .trot_controllerFSM import TrotControllerNode, run_node

class TrotGaitPreview(TrotControllerNode):
    def __init__(self):
        super().__init__(node_name='trot_gait_preview',rate=100.0,preview_seconds=3.)

def main(args=None):run_node(TrotGaitPreview,args)
if __name__=='__main__':main()
