"""Private evidence archive, exact member manifest; never extracts an untrusted tar."""
import hashlib,json,os,re,tarfile
from pathlib import Path,PurePosixPath
LIMIT=2*1024**3
MAX_FILES=20000
def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def safe(name):
    p=PurePosixPath(name)
    return bool(name) and not p.is_absolute() and p.as_posix()==name and '..' not in p.parts and not any(ord(c)<32 or c=='\\' for c in name)
def scan(root):
    """Archive regular files only; explicitly record a verified ROS log pointer.

    ROS launch may create ros-logs/latest. Never dereference a symlink into
    archive content. Only a pointer to an existing sibling log directory is
    eligible for omission; all other links, special files and traversal fail.
    """
    root=Path(root)
    if root.is_symlink() or not root.is_dir():raise ValueError('invalid evidence root')
    result={};omitted=[];total=0
    for p in sorted(root.rglob('*')):
        name=p.relative_to(root).as_posix()
        if p.is_symlink():
            raw=os.readlink(p);q=PurePosixPath(raw)
            allowed=p.name=='latest' and p.parent.name=='ros-logs' and bool(q.name) and q.name not in ('.','..') and '..' not in q.parts
            # Container absolute targets refer to /evidence; the host mount has
            # a different prefix. Require the same relative parent suffix,
            # and a real sibling directory within this evidence root.
            parent=PurePosixPath(name).parent.parts
            if q.is_absolute():
                allowed=allowed and q.parts[:2]==('/','evidence') and tuple(q.parent.parts[-len(parent):])==parent
            else:allowed=allowed and len(q.parts)==1
            target=p.parent/q.name
            allowed=allowed and target.is_dir() and not target.is_symlink()
            if not allowed:raise ValueError('unsupported symlink in evidence: '+name)
            omitted.append(dict(path=name,target=raw,kind='ROS_LOG_LATEST_POINTER',regular_target=target.relative_to(root).as_posix()))
            continue
        if p.is_dir():continue
        if not p.is_file() or not safe(name) or name in ('SHA256SUMS.json','archive_exclusions.json'):raise ValueError('invalid evidence member: '+name)
        total+=p.stat().st_size
        if total>LIMIT or len(result)>=MAX_FILES:raise ValueError('evidence size limit')
        result[name]=digest(p)
    if not result:raise ValueError('empty evidence')
    return result,omitted
def files(root):
    """Input integrity includes metadata for the one allowed non-data pointer."""
    regular,omitted=scan(root)
    return dict(regular_files=regular,excluded_ros_latest=omitted)
def pack(root,archive):
    root=Path(root);archive=Path(archive)
    if archive.exists() or archive.is_relative_to(root):raise ValueError('archive path')
    manifest,omitted=scan(root)
    import io
    exclusions=(json.dumps(dict(excluded_symlinks=omitted,policy='only verified ROS log latest pointers; never followed'),sort_keys=True,indent=2)+'\n').encode()
    names=list(manifest)
    manifest['archive_exclusions.json']=hashlib.sha256(exclusions).hexdigest()
    data=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
    with tarfile.open(archive,'x:gz') as t:
        for name in names:
            p=root/name;info=t.gettarinfo(str(p),arcname=name)
            if not info.isfile():raise ValueError('nonregular evidence')
            with p.open('rb') as f:t.addfile(info,f)
        for name,payload in [('archive_exclusions.json',exclusions),('SHA256SUMS.json',data)]:
            info=tarfile.TarInfo(name);info.size=len(payload);info.mode=0o600;t.addfile(info,io.BytesIO(payload))
    side=Path(str(archive)+'.sha256')
    with side.open('x') as f:f.write(digest(archive)+'  '+archive.name+'\n')
    return dict(verify(archive),excluded_ros_latest=len(omitted))
def verify(archive):
    archive=Path(archive);side=Path(str(archive)+'.sha256')
    if not archive.is_absolute() or archive.is_symlink() or side.is_symlink():raise ValueError('absolute regular archive required')
    line=side.read_text().strip()
    if line!=digest(archive)+'  '+archive.name:raise ValueError('outer hash mismatch')
    actual={};manifest=None;total=0
    with tarfile.open(archive,'r:gz') as t:
        for m in t:
            if not m.isfile() or not safe(m.name) or m.name in actual or (m.name=='SHA256SUMS.json' and manifest is not None):
                raise ValueError('unsafe/duplicate archive member')
            total+=m.size
            if total>LIMIT or len(actual)>=MAX_FILES:raise ValueError('archive size limit')
            f=t.extractfile(m)
            if m.name=='SHA256SUMS.json':
                if m.size>4*1024**2:raise ValueError('manifest size')
                def unique(pairs):
                    d={}
                    for k,v in pairs:
                        if k in d:raise ValueError('duplicate manifest key')
                        d[k]=v
                    return d
                manifest=json.loads(f.read(),object_pairs_hook=unique)
            else:
                h=hashlib.sha256()
                for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
                actual[m.name]=h.hexdigest()
    if not isinstance(manifest,dict) or not actual or manifest!=actual:raise ValueError('manifest mismatch')
    return dict(verdict='PASS',sha256=digest(archive),members=len(actual),scope='integrity only, not mission acceptance')
