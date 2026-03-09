"""
예약 재가공 자동화 (Selenium)
- 재가공 완료 여부: Remark 마커 또는 Update by/Date로 구분
- OTA별 규칙: Remark VCC 추가 / Mobile·Email 삭제 등
"""
from .reprocess_bot import ReprocessBot

__all__ = ["ReprocessBot"]
