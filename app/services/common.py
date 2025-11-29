from datetime import datetime

def to_date(d):
    if d is None:
        return None
    if isinstance(d, datetime):
        return d.date()
    return d
