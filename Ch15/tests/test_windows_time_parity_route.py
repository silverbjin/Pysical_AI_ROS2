import copy,json,pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"python"))
from windows_time_parity_route import route,sessions,DOMAIN_START,DOMAIN_STOP,trigger_class
F=json.loads((ROOT/"tests/fixtures/r10_windows_owner_parity.json").read_text())
class TestRoute(unittest.TestCase):
    def test_owner_network_stopped(self):
        r=route(F); self.assertEqual(r["route"],"START_ONLY_APPROVAL_REQUIRED"); self.assertFalse(r["reapply_trigger"]); self.assertFalse(r["change_peer"]); self.assertFalse(r["mutation_authorized"])
    def test_sessions(self):
        s=sessions(F["events"]); self.assertEqual([x["duration_ms"] for x in s],[16063,16188]); self.assertEqual([x["sources"][0]["stratum"] for x in s],[5,5]); self.assertEqual([x["stop_error"] for x in s],[0,0])
    def test_reboot_tick_reset(self):
        self.assertEqual(sessions([{"id":257,"record":1,"tick_ms":50},{"id":258,"record":2,"tick_ms":10}]),[])
    def test_no_start_no_session(self):
        self.assertEqual(sessions([{"id":258,"record":1,"tick_ms":10}]),[])
    def test_out_of_order(self):
        with self.assertRaises(ValueError):sessions([{"id":257,"record":2,"tick_ms":1},{"id":258,"record":1,"tick_ms":2}])
    def test_domain(self):
        for rows in [[DOMAIN_START],[DOMAIN_START,DOMAIN_STOP]]:
            self.assertEqual(route({**F,"triggers":rows})["route"],"DOMAIN_LIFECYCLE_REVIEW")
    def test_unknown_duplicate(self):
        for rows in [None,["x"],[DOMAIN_START,DOMAIN_START]]:
            self.assertEqual(trigger_class(rows),"UNKNOWN")
            self.assertEqual(route({**F,"triggers":rows})["route"],"UNKNOWN_STOPPED_REVIEW")
    def test_running(self):
        for state,expected in [("HEALTHY","NO_CHANGE_OBSERVE"),("UNHEALTHY","SYNC_PATH_REVIEW"),("HEALTHY_OTHER_SOURCE","OTHER_SOURCE_REVIEW"),("UNAVAILABLE","SYNC_UNAVAILABLE_REVIEW")]:
            self.assertEqual(route({**F,"state":"Running","sync":state})["route"],expected)
    def test_management(self):
        for x in ["MANAGED","UNKNOWN",None]:
            self.assertEqual(route({**F,"management":x})["route"],"MANAGEMENT_OR_UNKNOWN_HOLD")
    def test_changed_peer(self):
        self.assertEqual(route({**F,"peer":"time.windows.com,0x8"})["route"],"CONFIG_CHANGED_REVIEW")
    def test_unknown_state(self):
        self.assertEqual(route({**F,"state":"Start Pending"})["route"],"STATE_UNKNOWN_REVIEW")
if __name__=="__main__": unittest.main()
