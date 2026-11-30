import unittest
import numpy as np
from ch15_interfaces.msg import MissionStatus
from ch16_visualization.debug_visualizer import Freshness,render,image_digest
from cv_bridge import CvBridge
import copy
class Overlay(unittest.TestCase):
    def test_identity(self):
        m=MissionStatus(mission_id='fixture',epoch=7,profile='mock',source='MOCK',state='IDLE')
        self.assertFalse(Freshness().receive(m,1))
        f=Freshness('fixture',7)
        self.assertEqual(f.label(1)[0],'UNKNOWN')
        for field,value in [('mission_id','old'),('epoch',8),('profile','physical'),('source','OTHER'),('state','bad\ntext')]:
            old=getattr(m,field);setattr(m,field,value)
            self.assertFalse(f.receive(m,1));setattr(m,field,old)
        self.assertEqual(f.label(1)[0],'UNKNOWN')
        self.assertTrue(f.receive(m,10))
        self.assertEqual(f.label(10),('FRESH','LAST RX: IDLE',0))
        self.assertEqual(f.label(1_000_000_010)[0],'FRESH')
        self.assertEqual(f.label(1_000_000_011)[0],'STALE')
        self.assertEqual(f.label(9)[0],'UNKNOWN')
    def test_copy(self):
        x=np.arange(60*240*3,dtype=np.uint8).reshape(60,240,3);before=x.copy()
        y=render(x,'UNKNOWN')
        self.assertTrue(np.array_equal(x,before));self.assertTrue(np.array_equal(x[40:],y[40:]))
        self.assertFalse(np.array_equal(x[:40],y[:40]))
        self.assertFalse(np.shares_memory(x,y))
    def test_typed_payload_digest(self):
        cv=CvBridge()
        m=cv.cv2_to_imgmsg(np.full((60,240,3),127,np.uint8),encoding='rgb8')
        m.header.frame_id='camera_optical';m.header.stamp.sec=4
        before=image_digest(m)
        out=render(cv.imgmsg_to_cv2(copy.deepcopy(m),'bgr8'),'UNKNOWN')
        self.assertEqual(image_digest(m),before)
        self.assertEqual(out.shape,(60,240,3))
        changed=copy.deepcopy(m);changed.header.stamp.sec=5
        self.assertNotEqual(image_digest(changed),before)
        changed=copy.deepcopy(m);changed.data[0]=0
        self.assertNotEqual(image_digest(changed),before)
    def test_bad_shape(self):
        for shape in [(39,240,3),(60,239,3),(60,240),(60,240,4)]:
            with self.assertRaises(ValueError):render(np.zeros(shape,np.uint8),'UNKNOWN')
if __name__=='__main__':unittest.main()
