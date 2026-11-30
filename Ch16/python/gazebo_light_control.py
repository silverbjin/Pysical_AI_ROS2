"""Code 16-5. Derive a new primitive SDF; never mutate source or live world."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

def sha(data):return hashlib.sha256(data).hexdigest()
def require(ok,reason):
    if not ok:raise ValueError(reason)

def derive(source,output,scale):
    source,output=Path(source),Path(output)
    require(math.isfinite(scale) and 0<=scale<=2,'invalid light scale')
    require(source.resolve()!=output.resolve(),'source must remain unchanged')
    original=source.read_bytes()
    root=ET.fromstring(original)
    # This MVP accepts the self-contained Ch15 primitive world only; a generic
    # include/mesh relocation requires a separate resource audit.
    require(not root.findall('.//include') and not root.findall('.//uri'),'external resource not qualified')
    lights=root.findall("./world/light[@name='sun']")
    require(len(lights)==1,'expected exactly one sun')
    light=lights[0];v=light.find('intensity')
    if v is None:v=ET.SubElement(light,'intensity');base=1.
    else:base=float(v.text)
    require(math.isfinite(base) and base>=0,'invalid baseline')
    v.text=format(base*scale,'.17g')
    with output.open('xb') as f:ET.ElementTree(root).write(f,encoding='utf-8',xml_declaration=True)
    require(source.read_bytes()==original,'source changed')
    return dict(source_sha256=sha(original),derived_sha256=sha(output.read_bytes()),scale=scale,
                baseline_intensity=base,applied_intensity=float(v.text),unit='relative power, not lux')

def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--scale',type=float,required=True);a=p.parse_args()
    print(json.dumps(derive(a.source,a.output,a.scale),allow_nan=False))
if __name__=='__main__':main()
