"""Independent audit of six actual SDF/sensor experiments, one profile family at a time."""
import json
import math
from pathlib import Path
import statistics as st
import sys
import xml.etree.ElementTree as ET
from g04_worlds import LIGHT,IMU
from gazebo_light_control import sha,require

def read(p):return json.loads(p.read_text())

def check(kind,root):
    expected=(1.,.5,.1) if kind=='light' else (1.,10.,100.)
    dirs=sorted((root/'runs').iterdir());require(len(dirs)==3,'missing planned runs')
    summary=[]
    source=LIGHT if kind=='light' else IMU
    for d in dirs:
        r=read(d/'result.json');rec=read(d/'derived_receipt.json');rows=read(d/'samples.json')
        manifest=read(d/'run_manifest.json')
        require(r['verdict']=='PASS' and r['clean'] and manifest['evidence_kind']=='ACTUAL_GAZEBO_BRIDGED_SENSOR','run/cleanup')
        require(sha(source.read_bytes())==rec['source_sha256'] and sha((d/'derived.sdf').read_bytes())==rec['derived_sha256'],'SDF hash drift')
        require(all(not any(read(d/f)) and len(read(d/f))==10 for f in ('graph_pre.json','graph_post.json')),'graph residual')
        exits=read(d/'process_result.json')
        require(len(exits)==2 and all(x['exit_code']==0 and not x['forced'] for x in exits),'process cleanup')
        n=10 if kind=='light' else 200
        require(len(rows)==n and len({x['stamp_ns'] for x in rows})==n and
                all(b['stamp_ns']>a['stamp_ns'] for a,b in zip(rows,rows[1:])),'fresh samples')
        require(len({x['frame'] for x in rows})==1,'frame drift')
        scale=rec['scale'];require(scale in expected,'scale drift')
        tree=ET.parse(d/'derived.sdf')
        common=dict(scale=scale,samples=n,source_sha256=rec['source_sha256'],derived_sha256=rec['derived_sha256'],
                    first_stamp_ns=rows[0]['stamp_ns'],last_stamp_ns=rows[-1]['stamp_ns'],
                    observed_hz=(n-1)*1e9/(rows[-1]['stamp_ns']-rows[0]['stamp_ns']),clean_children=2,
                    source_sha=r['source_sha'],sample_sha256=sha((d/'samples.json').read_bytes()),
                    frame=rows[0]['frame'],profile=manifest['profile'])
        if kind=='light':
            require(float(tree.findtext("./world/light[@name='sun']/intensity"))==rec['applied_intensity'],'light field')
            require(all(x['gt_present'] and 0<=x['gray_mean']<=255 and 0<=x['roi_mean']<=255 and
                        (x['iou'] is None if not x['valid'] else 0<=x['iou']<=1) for x in rows),'RGB/GT values')
            v=[x['iou'] for x in rows if x['valid']]
            common.update(intensity=rec['applied_intensity'],gray_mean=st.fmean(x['gray_mean'] for x in rows),
                          roi_mean=st.fmean(x['roi_mean'] for x in rows),valid=sum(x['valid'] for x in rows),
                          gt_present=n,mean_iou=st.fmean(v) if v else None,unique_rgb_hashes=len({x['rgb_sha256'] for x in rows}))
        else:
            av=[x['angular_velocity'][0]-x['reference_angular_x'] for x in rows]
            la=[x['linear_acceleration'][0]-x['reference_acceleration_x'] for x in rows]
            require(all(math.isfinite(x) for x in av+la),'nonfinite IMU residual')
            sa,sl=st.stdev(av),st.stdev(la)
            ea,el=.0002*scale,.017*scale
            sensor=tree.find(".//sensor[@name='ch16_imu']")
            require(float(sensor.findtext('imu/angular_velocity/x/noise/stddev'))==ea and
                    float(sensor.findtext('imu/linear_acceleration/x/noise/stddev'))==el,'noise field')
            require(.5*ea<=sa<=1.5*ea and .5*el<=sl<=1.5*el,'actual noise not consistent with configured scale')
            common.update(angular_x_mean=st.fmean(av),angular_x_stddev=sa,angular_x_config=ea,
                          acceleration_x_mean=st.fmean(la),acceleration_x_stddev=sl,acceleration_x_config=el,
                          acceleration_z_mean=st.fmean(x['linear_acceleration'][2] for x in rows))
        summary.append(common)
    require({r['scale'] for r in summary}==set(expected),'profile matrix')
    summary.sort(key=lambda x:expected.index(x['scale']))
    if kind=='light':
        v=[x['gray_mean'] for x in summary]
        require(v[0]>v[2]+1 and v[0]>=v[1]-.5 and v[1]>=v[2]-.5,'actual illumination effect absent')
    else:
        for k in ('angular_x_stddev','acceleration_x_stddev'):
            v=[x[k] for x in summary];require(v[1]/v[0]>=5 and v[2]/v[1]>=5,'noise scale effect absent')
    return dict(verdict='PASS',kind=kind,runs=summary,total_samples=sum(x['samples'] for x in summary),
                derived_sdf_checks=3,scope='actual isolated Gazebo sensors; no robot control or full mission')
if __name__=='__main__':
    kind,root=sys.argv[1],Path(sys.argv[2]);r=check(kind,root)
    (root/'profile_summary.json').write_text(json.dumps(r,indent=2,allow_nan=False)+'\n')
    print('G04_ACTUAL_'+kind.upper()+'_PASS',r['total_samples'])
