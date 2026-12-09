#!/usr/bin/env python3
"""Generate measurement-only URDF/world; optionally isolate the single-leg model."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as E

def plugin(parent,filename,name,params):
    p=E.SubElement(parent,'plugin',filename=filename,name=name)
    for k,v in params.items():E.SubElement(p,k).text=str(v)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--urdf',type=Path,required=True);p.add_argument('--world',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--scenario',choices=['single','stand','gait'],required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    root=E.parse(a.urdf).getroot();assert root.get('name')=='my_quadruped'
    gz=E.SubElement(root,'gazebo')
    plugin(gz,'gz-sim-odometry-publisher-system','gz::sim::systems::OdometryPublisher',{
        'odom_frame':'qa_world','robot_base_frame':'base_footprint','odom_topic':'/model/my_quadruped/odometry',
        'tf_topic':'/model/my_quadruped/odometry_tf_qa_only','dimensions':3,'odom_publish_frequency':30})
    plugin(gz,'gz-sim-pose-publisher-system','gz::sim::systems::PosePublisher',{
        'publish_link_pose':'true','publish_model_pose':'true','use_pose_vector_msg':'true','update_frequency':30})
    model=a.out/'measurement.urdf';E.ElementTree(root).write(model,encoding='utf-8',xml_declaration=True)
    world=E.parse(a.world).getroot()
    w=world.find("./world[@name='my_empty_world']")
    assert w is not None
    ground=w.find("./model[@name='ground_plane']/link[@name='link']")
    assert ground is not None and ground.find("./collision[@name='collision']") is not None
    plugin(w,'gz-sim-contact-system','gz::sim::systems::Contact',{})
    s=E.SubElement(ground,'sensor',name='book_ch10_ground_contact',type='contact')
    E.SubElement(s,'always_on').text='true';E.SubElement(s,'update_rate').text='30'
    E.SubElement(E.SubElement(s,'contact'),'collision').text='collision'
    dest=a.out/'measurement_world.sdf';E.ElementTree(world).write(dest,encoding='utf-8',xml_declaration=True)
    links=[]
    if a.scenario=='single':
        # Real original articulations, with a test-only world-to-base fixed joint.
        data=subprocess.check_output(['gz','sdf','-p',str(model)],timeout=25)
        sdf=E.fromstring(data);m=sdf.find('model')
        assert m is not None
        links=[x.get('name') for x in m.findall('link')]
        base='base_link' if 'base_link' in links else 'base_footprint'
        assert base in links
        j=E.SubElement(m,'joint',name='qa_isolation_fixed',type='fixed')
        E.SubElement(j,'parent').text='world';E.SubElement(j,'child').text=base
        model=a.out/'isolated_model.sdf';E.ElementTree(sdf).write(model,encoding='utf-8',xml_declaration=True)
    (a.out/'model_path.txt').write_text(str(model)+'\n')
    (a.out/'fixture_manifest.json').write_text(json.dumps(dict(scenario=a.scenario,
        source_urdf_sha256=sha(a.urdf),source_world_sha256=sha(a.world),measurement_world_sha256=sha(dest),
        fixture_model_sha256=sha(model),isolation_world_joint=a.scenario=='single',
        converted_links=links,modifications=['odometry measurement','pose measurement','ground contact sensor']+
        (['world-to-base fixed joint'] if a.scenario=='single' else []),source_model_changed=False,
        controller_pid_friction_torque_changed=False),indent=2)+'\n')
if __name__=='__main__':main()
