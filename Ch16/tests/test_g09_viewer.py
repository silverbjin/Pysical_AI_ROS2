import unittest
import numpy as np
from g09_viewer import panel
class Viewer(unittest.TestCase):
    def test_panel_pairs_and_copy(self):
        a=np.zeros((480,640,3),np.uint8);b=np.ones_like(a)*125
        x=panel(a,b,'a'*32,(1,2,'camera_optical'))
        self.assertEqual(x.shape,(552,1280,3))
        self.assertTrue(np.array_equal(x[72:,:640],a))
        self.assertTrue(np.array_equal(x[72:,640:],b))
        self.assertFalse(np.shares_memory(x,a))
        self.assertEqual(int(a.max()),0)
        self.assertEqual(int(b.min()),125)
if __name__=='__main__':unittest.main()
