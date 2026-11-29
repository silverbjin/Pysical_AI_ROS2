"""Owner-derived service shape. Drop-in bytes are synthetic, never claim owner content."""
import importlib.util,json,pathlib,tempfile,unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("tx",ROOT/"scripts/guest_timesyncd_transaction.py")
tx=importlib.util.module_from_spec(spec);spec.loader.exec_module(tx)
PROFILE=json.loads((ROOT/"tests/fixtures/owner_environment/guest_profile.json").read_text())
class OwnerRegression(unittest.TestCase):
    def test_owner_vendor_dropin_shape(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"systemd-timesyncd.service";p.write_text("[Service]\nExecStart=/bin/sleep infinity\n")
            q=p.parent/(p.name+".d");q.mkdir();f=q/"wsl.conf";f.write_text("[Unit]\nConditionVirtualization=\n")
            s=dict(PROFILE["service"],FragmentPath=str(p),DropInPaths=str(f))
            with patch.object(tx,"state",return_value=s),patch.object(tx,"links",return_value={}):
                c=tx.config()
            self.assertIn("dropins",c)
            self.assertEqual(len(c["dropins"]),1)
if __name__=="__main__":unittest.main()
