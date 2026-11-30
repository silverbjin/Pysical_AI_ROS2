"""Validate every embedded byte against canonical source (not only selected files)."""
import base64,hashlib,json,pathlib,re,subprocess,sys
root=pathlib.Path(__file__).resolve().parents[2]
mapping=json.loads((root/"Ch15/scripts/guest_stability_bundle_map.json").read_text())
raw=pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
rows=dict(re.findall(r"^    '([^']+)'='([A-Za-z0-9+/=]+)'$",raw,re.M))
assert set(rows)==set(mapping)==set(rows) and len(rows)==12
for name,path in mapping.items():
    # Git blob, not platform line ending conversion.
    data=subprocess.check_output(["git","show","HEAD:"+path],cwd=root)
    assert base64.b64decode(rows[name],validate=True)==data, "EMBEDDED_SOURCE_DRIFT:"+name
print("ALL_12_EMBEDDED_RAW_BYTES_PASS")
