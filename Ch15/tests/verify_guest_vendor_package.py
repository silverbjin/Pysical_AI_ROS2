"""Check actual Ubuntu Noble package unit/Drop-in bytes without installing packages."""
import importlib.util,hashlib,json,pathlib,subprocess,sys
root=pathlib.Path(sys.argv[1]).resolve()
spec=importlib.util.spec_from_file_location("tx",pathlib.Path(__file__).resolve().parents[1]/"scripts/guest_timesyncd_transaction.py")
tx=importlib.util.module_from_spec(spec);spec.loader.exec_module(tx)
records={}
for name,pattern in [("systemd-timesyncd","*/systemd-timesyncd.service"),("wsl-setup","*/systemd-timesyncd.service.d/wsl.conf")]:
    debs=list(root.glob(name+"_*.deb"))
    if len(debs)!=1:raise RuntimeError("PACKAGE_DOWNLOAD_MISSING:"+name)
    deb=debs[0];d=root/name;d.mkdir();data=d/"data";control=d/"control"
    subprocess.run(["dpkg-deb","-x",str(deb),str(data)],check=True)
    subprocess.run(["dpkg-deb","-e",str(deb),str(control)],check=True)
    found=list(data.rglob(pattern.split("/")[-1]))
    if name=="wsl-setup":found=[p for p in found if p.parent.name=="systemd-timesyncd.service.d"]
    found=[p for p in found if p.is_file() and not p.is_symlink()]
    if len(found)!=1:raise RuntimeError("PACKAGE_FILE_SHAPE:"+name)
    p=found[0];rel=str(p.relative_to(data));sums=dict((n,h) for h,n in (x.split(None,1) for x in (control/"md5sums").read_text().splitlines()))
    if hashlib.md5(p.read_bytes(),usedforsecurity=False).hexdigest()!=sums[rel]:raise RuntimeError("PACKAGE_CHECKSUM:"+name)
    records[name]={"deb_sha256":tx.sha(deb),"version":subprocess.check_output(["dpkg-deb","-f",str(deb),"Version"],text=True).strip(),"relative_path":rel,"unit_sha256":tx.sha(p),"bytes":p.stat().st_size,"file":str(p)}
c={"fragment":records["systemd-timesyncd"]["file"],"dropins":[{"path":records["wsl-setup"]["file"]}]}
links=tx.install_contract(c,tx.SERVICE)
r={"scope":"OFFICIAL_NOBLE_PACKAGE_NOT_OWNER_FILE","packages":records,"install_links":links,"owner_package_version":"UNKNOWN","owner_acceptance":False}
(root/"package-receipt.json").write_text(json.dumps(r,indent=2));print(json.dumps(r))
