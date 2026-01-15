from datetime import datetime, timezone, timedelta

def get_cst_now():
    """
    Returns the current datetime in China Standard Time (UTC+8).
    """
    return datetime.now(timezone(timedelta(hours=8)))
