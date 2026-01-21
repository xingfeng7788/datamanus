from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo


def get_cst_now():
    """
    Returns the current datetime in China Standard Time (UTC+8).
    """
    return datetime.now(ZoneInfo("Asia/Shanghai"))
