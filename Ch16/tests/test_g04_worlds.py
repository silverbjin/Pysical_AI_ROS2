import tempfile
import unittest
from pathlib import Path
from g04_worlds import prepare,LIGHT,IMU
from gazebo_light_control import derive,sha
import xml.etree.ElementTree as ET

class WorldTests(unittest.TestCase):
    def test_six_derived_configs(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);originals=[sha(x.read_bytes()) for x in (LIGHT,IMU)]
            for kind,scales in [('light',(1,.5,.1)),('imu',(1,10,100))]:
                for i,v in enumerate(scales):
                    out=p/f'{kind}-{i}.sdf';rec=prepare(kind,v,out)
                    self.assertEqual(rec['derived_sha256'],sha(out.read_bytes()))
                    tree=ET.parse(out)
                    if kind=='light':self.assertAlmostEqual(float(tree.findtext("./world/light[@name='sun']/intensity")),v)
                    else:self.assertAlmostEqual(rec['expected']['angular_velocity_x_stddev'],.0002*v)
            self.assertEqual(originals,[sha(x.read_bytes()) for x in (LIGHT,IMU)])
    def test_invalid_light(self):
        with tempfile.TemporaryDirectory() as t:
            for value in (-1,3,float('nan'),float('inf')):
                with self.subTest(value=value),self.assertRaises(ValueError):
                    derive(LIGHT,Path(t)/'x.sdf',value)
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'x';p.write_text('original')
            with self.assertRaises(FileExistsError):derive(LIGHT,p,1)
            self.assertEqual(p.read_text(),'original')
            with self.assertRaises(ValueError):derive(LIGHT,LIGHT,1)
    def test_sun_or_resource_missing(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'src.sdf'
            for x in ('<sdf><world/></sdf>','<sdf><world><light name="sun"/><light name="sun"/></world></sdf>',
                      '<sdf><world><include><uri>model://unknown</uri></include><light name="sun"/></world></sdf>'):
                p.write_text(x)
                with self.assertRaises(ValueError):derive(p,Path(t)/'out',1)
    def test_invalid_imu(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(ValueError):prepare('imu',2,Path(t)/'out')

if __name__=='__main__':unittest.main()
