"""G09 owner entrypoint. Isolated Docker only; no host sudo, services or clock modifications."""
import argparse,hashlib,json,os,platform,re,signal,subprocess,sys,time
from pathlib import Path
from uuid import uuid4
from owner_archive import pack,verify,files
ROOT=Path(__file__).resolve().parents[2]
IMAGE='ghcr.io/silverbjin/pysical-ai-book-gazebo@sha256:8288028a25df2dee0f8a4980231b0b9594bfd1048cdab9fc8ac49298e079e82f'
CHECKS=('preflight','build','mock','metrics','physical','faults','stress','demo','report','all')
def require(ok,why):
    if not ok:raise ValueError(why)
def write(p,x):
    with p.open('x') as f:json.dump(x,f,indent=2);f.write('\n')
def parse(argv):
    p=argparse.ArgumentParser()
    g=p.add_mutually_exclusive_group(required=True);g.add_argument('--check',choices=CHECKS);g.add_argument('--evidence',type=Path)
    g=p.add_mutually_exclusive_group();g.add_argument('--gui',action='store_true');g.add_argument('--headless',action='store_true')
    p.add_argument('--reuse-evidence',action='store_true');p.add_argument('--input',type=Path);p.add_argument('--scenario',choices=['F01','relay','matrix'])
    p.add_argument('--runs',type=int,choices=[3,10,50,100]);p.add_argument('--seed',type=int);p.add_argument('--extended',action='store_true')
    a=p.parse_args(argv)
    if a.evidence:
        if a.reuse_evidence or a.input or a.scenario or a.runs or a.seed is not None or a.extended or a.gui or a.headless:p.error('archive verify only')
        return a
    if (a.check in ('metrics','report'))!=bool(a.input):p.error('metrics/report require --input only')
    if a.input and (not a.input.is_absolute() or not a.input.is_dir() or a.input.is_symlink()):p.error('absolute input directory required')
    if a.reuse_evidence and (a.check!='faults' or a.scenario or a.gui):p.error('reuse only faults, no scenario/GUI')
    if a.scenario and a.check!='faults':p.error('scenario only for faults')
    if (a.runs is not None or a.seed is not None or a.extended) and a.check!='stress':p.error('stress flags only')
    a.runs=a.runs or 3;a.seed=42 if a.seed is None else a.seed
    if not 0<=a.seed<2**31 or (a.runs>=50 and not a.extended):p.error('seed / explicit extended opt-in')
    a.scenario=a.scenario or 'matrix'
    if a.gui and a.check!='demo':p.error('GUI only for demo')
    if a.check=='demo' and not a.headless:a.gui=True
    return a
def git(*args):return subprocess.check_output(['git','-C',str(ROOT),*args],text=True,timeout=20).strip()
def preflight(ci):
    pin=os.environ.get('CH16_SOURCE_SHA','')
    require(re.fullmatch('[0-9a-f]{40}',pin) and git('rev-parse','HEAD')==pin,'source PIN mismatch')
    bootstrap=ROOT/'Ch16/scripts/bootstrap_ch16.sh'
    sha=hashlib.sha256(bootstrap.read_bytes()).hexdigest()
    require(os.environ.get('CH16_BOOTSTRAP_VERIFIED_SHA256')==sha,'bootstrap verification missing')
    require(not git('status','--porcelain','--untracked-files=no'),'tracked source dirty')
    lock=json.loads((ROOT/'Ch16/dependencies/upstream.lock.json').read_text())
    for k,v in lock['protected_trees'].items():require(git('rev-parse','HEAD:'+k)==v,'protected tree drift '+k)
    osinfo=platform.freedesktop_os_release()
    require(platform.system()=='Linux' and osinfo.get('ID')=='ubuntu' and osinfo.get('VERSION_ID')=='24.04' and sys.version_info[:2]==(3,12),'Ubuntu24.04/Python3.12 required')
    require(ci or 'wsl2' in platform.release().lower(),'WSL2 required for Owner')
    ver=subprocess.check_output(['docker','version','--format','{{.Server.Version}}'],text=True,timeout=20).strip()
    require(bool(ver),'Docker unavailable')
    return dict(verdict='PASS',source_sha=pin,bootstrap_sha256=sha,protected_trees=15,environment='CI_LINUX' if ci else 'OWNER_WSL2',
                docker_server=ver,image=IMAGE,python=platform.python_version(),rights='LOCAL_VALIDATION_ONLY_PUBLICATION_HOLD')
def archive_result(d):
    archive=d.parent/(d.name+'.tar.gz')
    result=json.loads((d/'owner_result.json').read_text())
    final=d.parent/(d.name+'.archive_receipt.json')
    try:
        receipt=pack(d,archive)
    except Exception as exc:
        write(final,dict(verdict='FAIL',stage='ARCHIVE',runtime_verdict=result['verdict'],
                         run_id=d.name,source_sha=result['source_sha'],reason=str(exc)[:500],archive_verified=False))
        raise
    write(final,dict(verdict=result['verdict'],stage='ARCHIVE',runtime_verdict=result['verdict'],
        run_id=d.name,source_sha=result['source_sha'],archive_verified=True,integrity=receipt,
        owner_acceptance='USER_REVIEW_REQUIRED'))
    print('CH16_EVIDENCE_DIR='+str(d),flush=True)
    print('CH16_ARCHIVE='+str(archive),flush=True)
    print('CH16_ARCHIVE_SHA256='+str(archive)+'.sha256',flush=True)
    print('CH16_ARCHIVE_VERIFIED',json.dumps(receipt),flush=True)
def gui_mount(ci):
    require(not ci,'WSLg GUI cannot be accepted on CI')
    display=os.environ.get('DISPLAY','')
    match=re.fullmatch(r':(\d+)(?:\.\d+)?',display)
    require(match is not None,'local WSLg DISPLAY required')
    sockets=Path('/mnt/wslg/.X11-unix')
    require(sockets.is_dir() and (sockets/('X'+match.group(1))).is_socket(),'WSLg X11 socket missing')
    args=['--mount',f'type=bind,src={sockets},dst=/tmp/.X11-unix,readonly',
          '-e','DISPLAY='+display,'-e','QT_X11_NO_MITSHM=1','-e','CH16_G07_GUI=1']
    return args
def inherit_faults(d):
    subprocess.run([sys.executable,str(ROOT/'Ch16/python/import_upstream_evidence.py'),str(d/'inherited_fmea.json')],check=True)
    sources={}
    for name in ('g05_v1_receipt.json','g05_v2_relay_receipt.json'):
        p=ROOT/'Ch16/evidence'/name
        raw=p.read_bytes()
        sources[name]=dict(sha256=hashlib.sha256(raw).hexdigest(),receipt=json.loads(raw))
    write(d/'inherited_g05.json',dict(verdict='INHERITED_PASS',sources=sources,scope='prior accepted CI; no new O05'))
def run(a):
    ci=os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('CI')=='true'
    info=preflight(ci);pin=info['source_sha']
    work=Path(os.environ.get('CH16_WORK_ROOT',str(Path.home()/'ch16-owner'))).resolve()
    require(ci or work.is_relative_to(Path.home().resolve()),'Linux home work root required')
    work.mkdir(parents=True,exist_ok=True)
    rid=uuid4().hex;d=work/'runs'/rid;d.mkdir(parents=True,exist_ok=False,mode=0o700)
    write(d/'preflight.json',info)
    print('CH16_PREFLIGHT_PASS',rid,flush=True)
    if a.check=='preflight':
        write(d/'owner_result.json',dict(verdict='PASS',check=a.check,run_id=rid,source_sha=pin,scope=info['environment']))
        archive_result(d);return 0
    if a.reuse_evidence:
        inherit_faults(d)
        write(d/'owner_result.json',dict(verdict='INHERITED_PASS',check=a.check,run_id=rid,source_sha=pin,scope='prior receipts only; new O05 NOT_RUN'))
        archive_result(d);print('CH16_OWNER_RESULT=INHERITED_PASS',flush=True);return 0
    gui_args=[]
    if a.gui:
        try:gui_args=gui_mount(ci)
        except ValueError as exc:
            write(d/'owner_result.json',dict(verdict='BLOCKED',check=a.check,run_id=rid,source_sha=pin,reason=str(exc)))
            archive_result(d);print('CH16_GUI_BLOCKED',str(exc),flush=True);return 2
    input_hashes=files(a.input) if a.input else None
    if input_hashes is not None:write(d/'input_hashes.json',input_hashes)
    for p in (ROOT,d,a.input):
        if p:require(',' not in str(p) and '\n' not in str(p),'unsafe mount path')
    name='ch16-'+rid;label='ch16.owner.run='+rid
    args=['docker','run','--rm','--init','--name',name,'--label',label,'--shm-size=1g',
          '--mount',f'type=bind,src={ROOT},dst=/repo,readonly','--mount',f'type=bind,src={d},dst=/evidence',
          '-e','CH16_SOURCE_SHA='+pin,'-e','CH16_BOOTSTRAP_VERIFIED_SHA256='+info['bootstrap_sha256'],
          '-e','CH16_UID='+str(os.getuid()),'-e','CH16_GID='+str(os.getgid())]
    if a.input:args+=['--mount',f'type=bind,src={a.input},dst=/input,readonly']
    args+=gui_args
    args += [IMAGE,'bash','/repo/Ch16/scripts/owner_runtime.sh',a.check,a.scenario,str(a.runs),str(a.seed)]
    rc=1;forced=False;reason=None
    with (d/'container.log').open('xb') as log:
        import threading
        p=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True)
        def relay():
            for line in iter(p.stdout.readline,b''):
                log.write(line);log.flush();sys.stdout.buffer.write(line);sys.stdout.buffer.flush()
        worker=threading.Thread(target=relay,daemon=True);worker.start()
        try:rc=p.wait(timeout=3600 if a.check in ('all','stress','physical','faults') else 1200)
        except (KeyboardInterrupt,subprocess.TimeoutExpired) as e:
            reason=type(e).__name__
            p.send_signal(signal.SIGINT)
            try:p.wait(timeout=40)
            except subprocess.TimeoutExpired:
                forced=True
                # Stop only the owned exact name and label, never a shared container.
                ids=subprocess.check_output(['docker','ps','-aq','--filter','label='+label],text=True,timeout=15).splitlines()
                if len(ids)==1:subprocess.run(['docker','stop','--time','15',ids[0]],timeout=25,check=False)
                p.terminate()
                try:p.wait(timeout=10)
                except subprocess.TimeoutExpired:p.kill();p.wait(timeout=5)
            rc=130 if isinstance(e,KeyboardInterrupt) else 1
        worker.join(5)
        if worker.is_alive():rc=1;reason='log relay did not finish'
    residual=subprocess.check_output(['docker','ps','-aq','--filter','label='+label],text=True,timeout=15).splitlines()
    runtime=d/'runtime_result.json'
    runtime_data=json.loads(runtime.read_text()) if runtime.is_file() else {}
    valid=runtime_data.get('verdict')=='PASS' and runtime_data.get('source_sha')==pin and runtime_data.get('check')==a.check
    if a.input and input_hashes!=files(a.input):valid=False;reason='input changed'
    if a.gui and runtime_data.get('owner_gui')!='DISPLAYED_USER_CONFIRMATION_REQUIRED':valid=False;reason='GUI receipt absent'
    if not valid and reason is None:reason='missing or invalid runtime result'
    verdict='PASS' if rc==0 and valid and not forced and not residual else ('CANCELED' if rc==130 and not residual and not forced else 'FAIL')
    write(d/'owner_result.json',dict(verdict=verdict,check=a.check,run_id=rid,source_sha=pin,scope=info['environment'],
              exit_code=rc,forced=forced,residual_containers=len(residual),reason=reason,
              owner_acceptance='USER_REVIEW_REQUIRED' if not ci else 'CI_NOT_OWNER',owner_gui=runtime_data.get('owner_gui','NOT_RUN'),
              final_status='REQUIRES_EXTERNAL_ARCHIVE_RECEIPT')))
    archive_result(d)
    print('CH16_OWNER_RESULT='+verdict,flush=True)
    return 0 if verdict=='PASS' else (130 if verdict=='CANCELED' else 1)
def main():
    a=parse(sys.argv[1:])
    try:
        if a.evidence:print(json.dumps(verify(a.evidence)));return 0
        return run(a)
    except (ValueError,OSError,subprocess.SubprocessError,KeyError) as exc:
        print('CH16_BLOCKED',str(exc),file=sys.stderr,flush=True);return 2
if __name__=='__main__':sys.exit(main())
