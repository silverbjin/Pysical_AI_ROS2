import unittest
from ch15_interfaces.msg import MissionStatus
from ch16_validation.mission_status_doc import is_mock_completed
class StatusContract(unittest.TestCase):
    def test_mock_completed(self):
        self.assertTrue(is_mock_completed(MissionStatus(profile='mock',state='COMPLETED',full_mission_success=False)))
    def test_physical(self):
        self.assertFalse(is_mock_completed(MissionStatus(profile='physical',state='COMPLETED')))
    def test_aborted(self):
        self.assertFalse(is_mock_completed(MissionStatus(profile='mock',state='ABORTED')))
    def test_idle(self):
        self.assertFalse(is_mock_completed(MissionStatus(profile='mock',state='IDLE')))
    def test_falsely_claimed_physical(self):
        self.assertFalse(is_mock_completed(MissionStatus(profile='mock',state='COMPLETED',full_mission_success=True)))
if __name__=='__main__':unittest.main()
