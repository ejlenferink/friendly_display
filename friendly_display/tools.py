import time

def get_local_time(offset_hours=-4):
    utc_secs = time.time()
    if not _is_us_dst(utc_secs):
        offset_hours -= 1   
    return time.localtime(utc_secs + (offset_hours * 3600))

def _is_us_dst(utc_secs):
    year, month, mday, hour, _, _, _, _ = time.gmtime(utc_secs)
    
    if month < 3 or month > 11:
        return False
    if 3 < month < 11:
        return True
        
    if month == 3:
        mar1_wday = time.gmtime(time.mktime((year, 3, 1, 0, 0, 0, 0, 0)))[6]
        second_sun = 1 + (6 - mar1_wday) % 7 + 7
        if mday < second_sun:
            return False
        if mday > second_sun:
            return True
        return hour >= 7
        
    if month == 11:
        nov1_wday = time.gmtime(time.mktime((year, 11, 1, 0, 0, 0, 0, 0)))[6]
        first_sun = 1 + (6 - nov1_wday) % 7
        if mday < first_sun:
            return True
        if mday > first_sun:
            return False
        return hour < 6
