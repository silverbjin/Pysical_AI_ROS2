"""Measure only the owned root and its descendants at one-second intervals."""
import csv
import time
import psutil

FIELDS=('monotonic_ns','interval_s','cpu_percent_one_core','rss_bytes','threads','process_count','missing','warmup')

def monitor(child, path):
    root=psutil.Process(child.pid)
    identity=root.create_time()
    previous={}
    last=None
    with path.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader()
        while child.poll() is None:
            begin=time.monotonic_ns()
            rss=threads=count=missing=0
            current={}
            cpu=0.0
            try:
                if root.create_time()!=identity:
                    raise RuntimeError('owned process identity changed')
                procs=[root,*root.children(recursive=True)]
            except psutil.NoSuchProcess:
                break
            dt=(begin-last)/1e9 if last is not None else None
            for proc in procs:
                try:
                    key=(proc.pid,proc.create_time())
                    t=proc.cpu_times()
                    total=t.user+t.system
                    current[key]=total
                    rss+=proc.memory_info().rss
                    threads+=proc.num_threads()
                    count+=1
                    if key in previous and dt:
                        cpu+=max(0,total-previous[key])/dt*100
                    elif last is not None:
                        missing+=1
                except (psutil.NoSuchProcess,psutil.AccessDenied):
                    missing+=1
            w.writerow(dict(monotonic_ns=begin,interval_s=dt,
                            cpu_percent_one_core=cpu if last is not None else '',
                            rss_bytes=rss,threads=threads,process_count=count,
                            missing=missing,warmup=int(last is None)))
            f.flush()
            previous=current;last=begin
            time.sleep(max(0,1-(time.monotonic_ns()-begin)/1e9))
