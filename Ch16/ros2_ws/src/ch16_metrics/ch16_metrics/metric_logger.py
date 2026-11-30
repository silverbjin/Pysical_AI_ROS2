"""Code 16-3: bounded passive CSV writer; no control publishers or clients."""
import argparse
import csv
import json
import queue
import threading
import time
from pathlib import Path

FIELDS = ('run_id','source_sha','mission_id','epoch','wall_ns',
          'receive_monotonic_ns','ros_stamp_ns','producer','event_seq',
          'source_steady_ns','event','request_id','goal_uuid','detail')

class CsvSink:
    def __init__(self, path, capacity=1024, stream=None):
        if capacity < 1:
            raise ValueError('capacity')
        self.path = Path(path)
        self.stream = stream if stream is not None else self.path.open('x', newline='', encoding='utf-8')
        self.q = queue.Queue(capacity)
        self.counters = dict(received=0, written=0, overflow=0, duplicate=0,
                             conflicting=0, gap=0, wrong_epoch=0, io_error=0)
        self.seen = {}
        self.last = {}
        self.identity = None
        self.finished = False
        self.failure = ''
        self.thread = threading.Thread(target=self._writer, daemon=True)
        self.thread.start()

    def add(self, row):
        self.counters['received'] += 1
        identity = (row['mission_id'], row['epoch'])
        if self.identity is None:
            self.identity = identity
        if identity != self.identity:
            self.counters['wrong_epoch'] += 1
        if row['producer'] != 'status':
            seq = int(row['event_seq'])
            key = (*identity, row['producer'], seq)
            payload = tuple(row[k] for k in ('source_steady_ns','ros_stamp_ns','event','request_id','goal_uuid','detail'))
            if key in self.seen:
                self.counters['duplicate'] += 1
                if self.seen[key] != payload:
                    self.counters['conflicting'] += 1
            else:
                previous = self.last.get(key[:-1], 0)
                if seq != previous + 1:
                    self.counters['gap'] += 1
                self.last[key[:-1]] = max(seq, previous)
                if len(self.seen) >= 20000:
                    self.counters['overflow'] += 1
                    return
                self.seen[key] = payload
        try:
            self.q.put_nowait(row)
        except queue.Full:
            self.counters['overflow'] += 1

    def _writer(self):
        try:
            writer = csv.DictWriter(self.stream, fieldnames=FIELDS)
            writer.writeheader()
            while True:
                row = self.q.get()
                if row is None:
                    break
                writer.writerow(row)
                self.counters['written'] += 1
            self.stream.flush()
            self.finished = True
        except Exception as exc:
            self.counters['io_error'] += 1
            self.failure = type(exc).__name__

    def close(self):
        deadline = time.monotonic() + 5
        while self.thread.is_alive() and time.monotonic() < deadline:
            try:
                self.q.put(None, timeout=0.1)
                break
            except queue.Full:
                pass
        self.thread.join(max(0, deadline-time.monotonic()))
        if self.thread.is_alive():
            self.counters['io_error'] += 1
        else:
            try:
                self.stream.close()
            except Exception:
                self.counters['io_error'] += 1
        good = (self.finished and self.counters['received']==self.counters['written']
                and not any(self.counters[k] for k in ('overflow','duplicate','conflicting','gap','wrong_epoch','io_error')))
        return dict(self.counters, flush=self.finished, verdict='PASS' if good else 'FAIL', failure=self.failure)

def make_row(run_id, source_sha, msg, status=False):
    row = dict(run_id=run_id, source_sha=source_sha, mission_id=msg.mission_id,
               epoch=msg.epoch, wall_ns=time.time_ns(), receive_monotonic_ns=time.monotonic_ns(),
               ros_stamp_ns=msg.header.stamp.sec*10**9+msg.header.stamp.nanosec)
    if status:
        row.update(producer='status', event_seq='', source_steady_ns='', event=msg.state,
                   request_id='', goal_uuid='', detail=msg.error_code)
    else:
        row.update(producer=msg.producer,event_seq=msg.event_seq,source_steady_ns=msg.steady_ns,
                   event=msg.event,request_id=msg.request_id,goal_uuid=msg.goal_uuid,detail=msg.detail)
    return row

def main():
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
    from ch15_interfaces.msg import MissionEvent, MissionStatus
    ap=argparse.ArgumentParser()
    ap.add_argument('--run-id',required=True)
    ap.add_argument('--source-sha',required=True)
    ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args()
    sink=CsvSink(args.output/'mission_events.csv')
    rclpy.init(args=[])
    node=Node('ch16_metric_logger')
    def qos(depth,tl=False):
        return QoSProfile(depth=depth,reliability=ReliabilityPolicy.RELIABLE,
                          durability=DurabilityPolicy.TRANSIENT_LOCAL if tl else DurabilityPolicy.VOLATILE)
    node.create_subscription(MissionEvent,'/ch15/mission_event',
                             lambda m:sink.add(make_row(args.run_id,args.source_sha,m)),qos(100))
    node.create_subscription(MissionStatus,'/ch15/mission_state',
                             lambda m:sink.add(make_row(args.run_id,args.source_sha,m,True)),qos(10,True))
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt,rclpy.executors.ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
        result=sink.close()
        with (args.output/'logger_result.json').open('x') as f:
            json.dump(result,f,indent=2)
    return 0 if result['verdict']=='PASS' else 1

if __name__=='__main__':
    raise SystemExit(main())
