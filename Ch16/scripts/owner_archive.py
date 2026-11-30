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
def files(root):
    root=Path(root)
    if root.is_symlink() or not root.is_dir():raise ValueError('invalid evidence root')
    result={}
    total=0
    for p in sorted(root.rglob('*')):
        if p.is_symlink():raise ValueError('symlink in evidence')
        if p.is_dir():continue
        name=p.relative_to(root).as_posix()
        if not p.is_file() or not safe(name) or name=='SHA256SUMS.json':raise ValueError('invalid evidence member')
        total+=p.stat().st_size
        if total>LIMIT or len(result)>=MAX_FILES:raise ValueError('evidence size limit')
        result[name]=digest(p)
    if not result:raise ValueError('empty evidence')
    return result
def pack(root,archive):
    root=Path(root);archive=Path(archive)
    if archive.exists() or archive.is_relative_to(root):raise ValueError('archive path')
    manifest=files(root)
    import io
    data=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
    with tarfile.open(archive,'x:gz') as t:
        for name in manifest:
            p=root/name;info=t.gettarinfo(str(p),arcname=name)
            if not info.isfile():raise ValueError('nonregular evidence')
            with p.open('rb') as f:t.addfile(info,f)
        info=tarfile.TarInfo('SHA256SUMS.json');info.size=len(data);info.mode=0o600;t.addfile(info,io.BytesIO(data))
    side=Path(str(archive)+'.sha256')
    with side.open('x') as f:f.write(digest(archive)+'  '+archive.name+'\n')
    return verify(archive)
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
