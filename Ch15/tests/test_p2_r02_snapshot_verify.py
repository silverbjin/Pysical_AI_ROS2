import copy
import importlib.util
import json
import pathlib
import unittest

spec = importlib.util.spec_from_file_location("v", pathlib.Path(__file__).parents[1] / "python" / "p2_r02_snapshot_verify.py")
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)

def snap(peer, tick):
    rows = []
    for key, name, kind, value in [
        (r"\Parameters", "NtpServer", "String", json.dumps(peer)),
        (r"\Config", "LastKnownGoodTime", "QWord", str(tick)),
        (r"\Config\Status", "LastGoodSampleInfo", "String", json.dumps(f"{tick};{peer}")),
        (r"\TimeProviders\NtpClient", "SpecialPollTimeRemaining", "MultiString", '["time.windows.com,ab"]'),
        (r"\Config", "MaxPollInterval", "DWord", "15"),
    ]:
        rows.append(dict(key=v.ROOT + key, name=name, kind=kind, value_json=value))
    return dict(state=dict(state="Running", start=3, delayed=None, type="NTP", peers=peer, ntp_enabled=1),
                registry_json=json.dumps(rows), qc="Manual", triggers=["fixture"], tasks_json="[]")

class TestIndependent(unittest.TestCase):
    def setUp(self):
        self.a = snap("time.windows.com,0x9", 100)
        self.b = snap("time.windows.com,0x8", 200)
        self.c = snap("time.windows.com,0x8", 300)
        self.audit = dict(backup_consistent=True, management_clear=True, recovery_idle=True,
                          static_match=False, peer="time.windows.com,0x8", clock_mutation=False)
    def test_runtime_only(self):
        self.assertTrue(v.compare(self.a, self.b, self.c, self.audit)["static_match"])
    def test_drift(self):
        for field in ("qc", "tasks_json", "triggers"):
            c = copy.deepcopy(self.c)
            c[field] = "foreign"
            self.assertFalse(v.compare(self.a, self.b, c, self.audit)["static_match"])
        c = copy.deepcopy(self.c)
        c["registry_json"] = c["registry_json"].replace('"15"', '"14"')
        self.assertFalse(v.compare(self.a, self.b, c, self.audit)["static_match"])
    def test_bad_runtime_and_duplicate(self):
        for mutate in (lambda r: r + [r[0]], lambda r: [dict(x, kind="String") if x["name"] == "LastKnownGoodTime" else x for x in r]):
            c = copy.deepcopy(self.c)
            c["registry_json"] = json.dumps(mutate(json.loads(c["registry_json"])))
            self.assertFalse(v.compare(self.a, self.b, c, self.audit)["static_match"])
    def test_guard(self):
        for k in ("backup_consistent", "management_clear", "recovery_idle"):
            a = dict(self.audit, **{k: False})
            self.assertFalse(v.compare(self.a, self.b, self.c, a)["static_match"])

if __name__ == "__main__":
    unittest.main()
