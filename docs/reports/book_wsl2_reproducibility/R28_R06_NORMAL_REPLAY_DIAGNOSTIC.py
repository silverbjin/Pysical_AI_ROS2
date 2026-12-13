"""Scope: ordinary reader launch with no artificial delay, no changed safety contracts."""
import cv2,json,os,sys,signal,subprocess,time
from pathlib import Path
import rclpy
from ch14_ai_interfaces.srv import SwapModel
from rcl_interfaces.srv import SetParametersAtomically
from g03_ros_dds_probe import Probe,hit
from g04_actual_probe import until,call,param,parse
reg,image,out=map(Path,sys.argv[1:])
models={m['model_id']:m for m in json.loads(reg.read_text())['models']}
n,s=models['yolov8n'],models['yolov8s'];node=None;proc=None;mon=None
result={'status':'FAIL','scope':'normal replay, zero artificial delay; not full G04 fault-injection acceptance','thresholds':[]}
log=out/'launch.log'
with log.open('w') as f, (out/'monitor.log').open('w') as mf:
 try:
  cmd=['ros2','launch','ch14_ai_perception','robot_ai_system.launch.py','profile:=replay',
      'model_path:='+str(reg.parent/n['file']),'model_sha256:='+n['sha256'],'model_registry:='+str(reg),'trace_inputs:=true']
  proc=subprocess.Popen(cmd,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
  rclpy.init();node=Probe(cv2.imread(str(image)),out,reliable=True);node.wait_ready(proc)
  mon=subprocess.Popen(['ros2','run','ch14_performance_monitor','monitor_node','--seconds','60','--out',str(out/'monitor.json')],stdout=mf,stderr=subprocess.STDOUT,start_new_session=True)
  node.spin(2.)
  setter=node.create_client(SetParametersAtomically,'/yolo_detector_node/set_parameters_atomically')
  swap=node.create_client(SwapModel,'/ch14/swap_model')
  assert setter.wait_for_service(timeout_sec=5) and swap.wait_for_service(timeout_sec=5)
  def capture(expect,threshold):
   stamp=node.send();row=until(node,lambda:next((d for d in node.ds if d['stamp']==stamp),None),3)
   assert hit(row)==expect
   if not expect:assert not row['boxes']
   result['thresholds'].append({'value':threshold,'stamp':stamp,'hits':len(row['boxes'])})
  capture(True,.5)
  for v,expect in [(1.,False),(.5,True)]:
   x=call(node,setter,SetParametersAtomically.Request(parameters=[param('confidence_threshold',v)]));assert x.result.successful
   capture(expect,v)
  result['threshold_path']='PASS'
  req=call(node,swap,SwapModel.Request(model_id='yolov8s'));assert req.accepted and req.request_id
  terminal=until(node,lambda:next((x for x in parse(log,'CH14_SWAP') if x.get('request_id')==req.request_id and x.get('state') in ('FAILED','SUCCEEDED','CANCELLED')),None),15)
  result['swap_terminal']=terminal
  assert terminal['state']=='SUCCEEDED' and terminal['generation']==1 and terminal['active_sha256']==s['sha256']
  result['swap_service']='PASS'
  stamp=node.send()
  row=until(node,lambda:next((d for d in node.ds if d['stamp']==stamp),None),3)
  assert hit(row)
  emit=next(x for x in parse(log,'CH14_EMIT') if x['stamp']==stamp)
  assert emit['generation']==1 and emit['model_sha256']==s['sha256']
  result['fresh_s']='PASS'
  result['status']='PASS'
 except BaseException as exc:
  result['error']=repr(exc)
 finally:
  if node:
   # Finish the actual 60s observer while the same owned launch remains alive.
   # No resend of failed inputs. Preserve all measured DDS evidence.
   if mon:
    deadline=time.monotonic()+65
    while mon.poll() is None and time.monotonic()<deadline:node.spin(.1)
    if mon.poll() is None:mon.send_signal(signal.SIGINT)
    try:result['monitor_exit']=mon.wait(timeout=8)
    except subprocess.TimeoutExpired:os.killpg(mon.pid,signal.SIGKILL);mon.wait();result['monitor_exit']=-9
   node.dump('dds')
  if proc:
   if proc.poll() is None:proc.send_signal(signal.SIGINT)
   try:result['launch_exit']=proc.wait(timeout=15)
   except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait();result['launch_exit']=-9
  if node:node.destroy_node();rclpy.try_shutdown()
  f.flush()
  result['clean_shutdown']='CH14_SHUTDOWN' in log.read_text() and '"worker_joined": true' in log.read_text() and result.get('launch_exit')==0
  if (out/'monitor.json').is_file():
   m=json.loads((out/'monitor.json').read_text())
   result['monitor_counts']={k:len(m[k]) for k in ('inputs','outputs','heartbeats')}
   result['monitor_debug_invalid']=m['debug_invalid']
   result['monitor_scope']='actual 60 wall-second observer, sparse replay input; not G05 A/B/C benchmark'
  (out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
  print(json.dumps(result,indent=2))
sys.exit(0 if result['status']=='PASS' and result['clean_shutdown'] and result.get('monitor_exit')==0 else 1)
