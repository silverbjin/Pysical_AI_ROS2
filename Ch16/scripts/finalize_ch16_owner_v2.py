#!/usr/bin/env python3
"""Ch16 O06/O07 final approval; no runtime, upload or Git mutation."""
import argparse, hashlib, json, os, sys, tarfile, subprocess
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

PIN = '20683938537bcc6c2a5bfb2a5bcdae5c1e4d8b8d'
BOOT = '407a4ec37729cf73616a7f12e11647370402e9a0d71184b1988dfcf0eb2619fd'
REVIEW = 'b3feb10e2144351ab732c99448f3ff1bf575f0eb'
CASES = (
    ('mock','839dcfa085c84c16bb211b0de94fccc2','941c3a3cb27d4027620f07a83f8256424510b5795784f209645639da16248420',41),
    ('physical','d88c81e7256d422abf9e4c6bb9b3a7e6','c47c71f9246e45f8c47c7131909657bff7c1ee6b18edf3bb9dc93fb95626d2e2',121),
    ('faults','925de0083be54eae98e9c779275b91a3','885954ea7d1df377c142631eefbba55eaedc99aefb6c2e6f4b027120980a3953',86),
    ('demo','74507c71aec140a682493d84bafa0312','a5fcabb43458feede7876827f2584359a08b998536435dc9f011075e2ae6dfaf',30),
)

def require(ok, reason):
    if not ok: raise ValueError(reason)

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()

def unique(pairs):
    d = {}
    for k,v in pairs:
        require(k not in d, 'duplicate JSON key'); d[k] = v
    return d

def decode(raw): return json.loads(raw, object_pairs_hook=unique)

def check(root, case):
    mode,rid,digest,count = case
    p = root / (rid + '.tar.gz'); side = Path(str(p)+'.sha256')
    require(all(x.is_file() and not x.is_symlink() for x in (p,side)), 'missing/unsafe file: '+p.name)
    require(sha(p)==digest and side.read_text().strip()==digest+'  '+p.name, 'outer SHA256 mismatch: '+mode)
    actual={}; selected={}; seen=set(); manifest=None; total=0
    with tarfile.open(p,'r:gz') as t:
        for m in t:
            n=m.name; q=PurePosixPath(n); total+=m.size
            require(m.isfile() and n not in seen and not q.is_absolute() and q.as_posix()==n and '..' not in q.parts and not any(ord(c)<32 or c=='\\' for c in n), 'unsafe member: '+n)
            seen.add(n); require(total<=2*1024**3 and len(seen)<=20000, 'archive limit')
            f=t.extractfile(m)
            if n=='SHA256SUMS.json' or n in ('owner_result.json','preflight.json','runtime_result.json') or n.endswith('/gui_receipt.json'):
                require(m.size<=4*1024**2, 'receipt too large'); raw=f.read()
                if n=='SHA256SUMS.json': manifest=decode(raw); continue
                selected[n]=decode(raw); actual[n]=hashlib.sha256(raw).hexdigest()
            else: actual[n]=hashlib.file_digest(f,'sha256').hexdigest()
    require(manifest==actual and len(actual)==count, 'manifest mismatch: '+mode)
    o=selected['owner_result.json']; pre=selected['preflight.json']; run=selected['runtime_result.json']
    require(o['verdict']=='PASS' and o['check']==mode and o['run_id']==rid and o['source_sha']==PIN and o['scope']=='OWNER_WSL2' and o['exit_code']==0 and o['forced'] is False and o['residual_containers']==0, 'owner receipt mismatch: '+mode)
    require(pre['verdict']=='PASS' and pre['source_sha']==PIN and pre['bootstrap_sha256']==BOOT and pre['environment']=='OWNER_WSL2' and pre['protected_trees']==15, 'preflight mismatch: '+mode)
    require(run['verdict']=='PASS' and run['source_sha']==PIN and run['check']==mode and run['full_mission_success'] is False, 'runtime receipt mismatch: '+mode)
    if mode=='demo':
        g=selected['runs/'+run['results']['demo']['run_id']+'/gui_receipt.json']
        require(o['owner_gui']==run['owner_gui']=='DISPLAYED_USER_CONFIRMATION_REQUIRED' and g['displayed_pairs']==91 and len(g['headers'])==91 and g['visual_confirmation']=='REQUIRED', 'GUI receipt mismatch')
    ext=root/(rid+'.archive_receipt.json')
    ext_status='NOT_PRESENT_IN_SUBMISSION_INDEPENDENTLY_VERIFIED'
    if ext.exists() or ext.is_symlink():
        require(ext.is_file() and not ext.is_symlink(), 'unsafe external receipt')
        e=decode(ext.read_bytes()); i=e['integrity']
        require(e['verdict']=='PASS' and e['archive_verified'] is True and e['source_sha']==PIN and e['run_id']==rid and i['sha256']==digest and i['members']==count, 'external archive receipt mismatch')
        ext_status='PASS'
    print(f'CH16_ARCHIVE_PASS {mode} {rid} members={count}',flush=True)
    return dict(mode=mode,run_id=rid,sha256=digest,members=count,external_receipt=ext_status)

# Visual review of the previously accepted real WSLg run, not a new simulation.
PANEL_SHA = 'a4080014e1e69a5d86dde4619b07f84cdda7032eb56318d9df437ba0cf8863e8'
DEMO_RID = '74507c71aec140a682493d84bafa0312'
CAMERA_RID = 'f32096ae36494a2cafeab1873171c3b1'
IMAGE = 'ghcr.io/silverbjin/pysical-ai-book-gazebo@sha256:8288028a25df2dee0f8a4980231b0b9594bfd1048cdab9fc8ac49298e079e82f'


def load_panel(root):
    p = root / (DEMO_RID + '.tar.gz')
    require(sha(p)==CASES[-1][2], 'demo archive changed')
    with tarfile.open(p, 'r:gz') as t:
        base = 'runs/'+CAMERA_RID+'/'
        m = t.getmember(base+'viewer_render.png')
        require(m.isfile() and 0<m.size<10*1024**2, 'invalid panel member')
        raw = t.extractfile(m).read()
        require(hashlib.sha256(raw).hexdigest()==PANEL_SHA, 'panel SHA256 mismatch')
        g = decode(t.extractfile(base+'gui_receipt.json').read())
        pairs = decode(t.extractfile(base+'pair_summary.json').read())
    require(len(pairs)==91 and len(g['headers'])==91, 'pair count mismatch')
    require(all(x['header_equal'] is True and x['outside_bar_equal'] is True and x['kind']=='UNKNOWN' for x in pairs), 'pair evidence mismatch')
    require({tuple(x['header']) for x in pairs}=={tuple(x) for x in g['headers']}, 'header evidence mismatch')
    return raw, max(g['headers'])


def tk_view(raw, header):
    import base64, tkinter as tk
    root = tk.Tk()
    confirmed = False
    root.title('Ch16 - SAVED ACTUAL WSLg panel - manual confirmation')
    root.geometry(f'{min(1320,root.winfo_screenwidth()-40)}x{min(800,root.winfo_screenheight()-80)}')
    info = ('Previously recorded actual Gazebo camera / WSLg run (NOT LIVE)\n'
            f'Run: {CAMERA_RID}\nShared header: {header[2]}  {header[0]}.{header[1]:09d}  |  matched pairs: 91/91  |  expected: UNKNOWN')
    tk.Label(root,text=info,justify='left',anchor='w',font=('Sans',12),padx=12,pady=8).pack(fill='x')
    controls = tk.Frame(root); controls.pack(side='bottom',fill='x',pady=8)
    tk.Label(controls,text='No timeout. Inspect RAW / OVERLAY, header and UNKNOWN.').pack(side='top')
    box=tk.Frame(root);box.pack(fill='both',expand=True)
    canvas=tk.Canvas(box,background='black',highlightthickness=0)
    xbar=tk.Scrollbar(box,orient='horizontal',command=canvas.xview)
    ybar=tk.Scrollbar(box,orient='vertical',command=canvas.yview)
    canvas.configure(xscrollcommand=xbar.set,yscrollcommand=ybar.set)
    xbar.pack(side='bottom',fill='x');ybar.pack(side='right',fill='y');canvas.pack(side='left',fill='both',expand=True)
    original=tk.PhotoImage(data=base64.b64encode(raw).decode('ascii'))
    current=original; item=canvas.create_image(0,0,anchor='nw',image=current)
    canvas.configure(scrollregion=(0,0,original.width(),original.height()))
    def zoom(factor):
        nonlocal current
        current=original if factor==1 else original.zoom(factor,factor)
        canvas.itemconfigure(item,image=current);canvas.configure(scrollregion=(0,0,current.width(),current.height()))
        canvas.xview_moveto(0);canvas.yview_moveto(0)
    def accept():
        nonlocal confirmed
        confirmed=True;root.destroy()
    tk.Button(controls,text='100%',command=lambda:zoom(1)).pack(side='left',padx=8)
    tk.Button(controls,text='200% (scroll)',command=lambda:zoom(2)).pack(side='left',padx=8)
    tk.Button(controls,text='Cancel / not confirmed',command=root.destroy).pack(side='right',padx=8)
    tk.Button(controls,text='I checked the actual saved panel',command=accept).pack(side='right',padx=8)
    root.protocol('WM_DELETE_WINDOW',root.destroy)
    root.bind('<Escape>',lambda event:root.destroy())
    root.mainloop()
    return confirmed


CV_VIEWER = '''import sys, cv2
im=cv2.imread(sys.argv[1]); assert im is not None
name="Ch16 SAVED ACTUAL PANEL (not live) - ENTER=confirm, Q/close=cancel"
cv2.namedWindow(name,cv2.WINDOW_NORMAL)
cv2.resizeWindow(name,1280,552)
cv2.imshow(name,im)
while True:
    k=cv2.waitKey(100)&255
    if k in (10,13):
        cv2.destroyAllWindows();sys.exit(0)
    if k in (ord("q"),27) or cv2.getWindowProperty(name,cv2.WND_PROP_VISIBLE)<1:
        cv2.destroyAllWindows();sys.exit(3)
'''


def show_panel(raw, header):
    import re, subprocess, tempfile
    display=os.environ.get('DISPLAY','')
    match=re.fullmatch(r':(\d+)(?:\.\d+)?',display)
    require(match is not None, 'local WSLg DISPLAY required; no headless substitution')
    sock=Path('/mnt/wslg/.X11-unix')
    require((sock/('X'+match.group(1))).is_socket(), 'WSLg X11 socket unavailable')
    print('CH16_SAVED_PANEL_REVIEW no timeout; actual archived frame, not live',flush=True)
    try:
        import tkinter as tk
    except ImportError:
        tk=None
    if tk is not None:
        try: return tk_view(raw,header), 'WSLG_TK_SAVED_PANEL'
        except tk.TclError as exc:
            print('Local Tk unavailable: '+str(exc),flush=True)
    # Same known WSLg X11 path as the accepted demo. Only a viewer container,
    # no ROS/Gazebo/colcon. Install pinned OpenCV in disposable container only if absent.
    with tempfile.TemporaryDirectory(prefix='ch16-panel-') as tmp:
        panel=Path(tmp)/'panel.png';panel.write_bytes(raw)
        subprocess.run(['docker','image','inspect',IMAGE],stdout=subprocess.DEVNULL,check=True)
        shell='if ! python3 -c "import cv2"; then apt-get update -qq && apt-get install -y --no-install-recommends python3-opencv=4.6.0+dfsg-13.1ubuntu1; fi; exec python3 -c "$1" /panel.png'
        print('WSLg viewer fallback: disposable container only; ENTER confirms, Q cancels.',flush=True)
        p=subprocess.run(['docker','run','--rm','--init','--pull=never','--mount',f'type=bind,src={sock},dst=/tmp/.X11-unix,readonly','--mount',f'type=bind,src={panel},dst=/panel.png,readonly','-e','DISPLAY='+display,'-e','QT_QPA_PLATFORM=xcb','-e','QT_X11_NO_MITSHM=1',IMAGE,'bash','-ec',shell,'viewer',CV_VIEWER])
        require(p.returncode in (0,3),'viewer failed; approval withheld')
        return p.returncode==0, 'WSLG_CONTAINER_SAVED_PANEL'


def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--runs-dir',type=Path,default=Path.home()/'ch16-owner'/'runs')
    g=p.add_mutually_exclusive_group();g.add_argument('--verify-only',action='store_true');g.add_argument('--view-only',action='store_true'); a=p.parse_args()
    root=a.runs_dir.resolve(); receipts=[check(root,c) for c in CASES]
    print('CH16_EVIDENCE_VERIFIED archives=4/4 members=278/278',flush=True)
    if a.verify_only:
        print('CH16_VERIFY_ONLY_NO_APPROVAL'); return 0
    raw,header=load_panel(root)
    confirmed,viewer=show_panel(raw,header)
    if not confirmed:
        print('CH16_OWNER_APPROVAL_WITHHELD'); return 2
    print('CH16_SAVED_PANEL_CONFIRMED',flush=True)
    if a.view_only:
        print('CH16_VIEW_ONLY_NO_APPROVAL'); return 0
    require(sys.stdin.isatty(),'interactive owner approval required')
    if input('이전 실제 WSLg 실행의 저장된 RAW/OVERLAY, 동일 Header 및 UNKNOWN을 정상 확인했습니까? (YES): ').strip()!='YES':
        print('CH16_OWNER_APPROVAL_WITHHELD'); return 2
    print('인수 범위: Mock, Metric/KPI, 독립 Gazebo 조명/IMU/카메라, 대표 Mock F01. 전체 물리 미션, 실물 로봇, 물리 F01, PlotJuggler GUI, 출판 권리는 제외합니다.')
    if input('위 범위 최종 인수 및 PR #211의 main 병합을 승인합니까? (APPROVE CH16): ').strip()!='APPROVE CH16':
        print('CH16_OWNER_APPROVAL_WITHHELD'); return 2
    result=dict(schema_version=1,status='OWNER_MVP_SCOPED_PASS',functional_pin=PIN,bootstrap_sha256=BOOT,technical_review_commit=REVIEW,approved_at_utc=datetime.now(timezone.utc).isoformat(),gates={f'O{i:02d}':'PASS' for i in range(1,8)},archives=receipts,visual_confirmation='OWNER_CONFIRMED',visual_review_kind='SAVED_ACTUAL_WSLG_PANEL_NOT_LIVE',visual_review_viewer=viewer,visual_panel_sha256=PANEL_SHA,visual_header=header,visual_camera_run_id=CAMERA_RID,os_screenshot='NOT_SUBMITTED',merge_approved=True,merge_target='main',pull_request=211,merge_performed=False,publication='HOLD',excluded=['full physical mission','physical F01','hardware','PlotJuggler GUI','publication rights'])
    out=root.parent/'ch16_final_owner_approval.json'
    with out.open('x') as f: json.dump(result,f,ensure_ascii=False,indent=2); f.write('\n')
    print('CH16_FINAL_OWNER_APPROVAL='+str(out)); print('CH16_FINAL_OWNER_APPROVAL_SHA256='+sha(out)); print('CH16_OWNER_MVP_SCOPED_PASS O01-O07=7/7 MERGE_APPROVED_NOT_PERFORMED'); return 0

if __name__=='__main__':
    try: sys.exit(main())
    except (ValueError,OSError,KeyError,TypeError,tarfile.TarError,subprocess.SubprocessError,EOFError,KeyboardInterrupt) as e:
        print('CH16_FINAL_ACCEPTANCE_BLOCKED: '+str(e),file=sys.stderr); sys.exit(2)
