"""Code 16-10: documentation and type-hint example, not a safety assessor."""
from ch15_interfaces.msg import MissionStatus

def is_mock_completed(status: MissionStatus) -> bool:
    """Ch15 Mock 미션의 완료 상태 관측값을 확인한다.

    Args:
        status: Ch15의 구조화된 미션 상태 메시지.

    Returns:
        mock 프로파일의 COMPLETED 상태이고 full_mission_success가 False이면 True.

    Note:
        호출자는 mission_id, epoch, freshness를 확인한다.
        독립 안전 검수나 실제 파지 증거를 대체하지 않는다.
    """
    return status.profile == 'mock' and status.state == 'COMPLETED' and not status.full_mission_success
