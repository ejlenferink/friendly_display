import time


def parse_iso8601(s):
    t = time.mktime((int(s[0:4]), int(s[5:7]), int(s[8:10]), int(s[11:13]), int(s[14:16]), int(s[17:19]), 0, 0))
    offset = int(s[20:22]) * 3600 + int(s[23:25]) * 60
    return t + offset if s[19] == "-" else t - offset


def is_us_dst(utc_secs, std_offset_hours):
    year, month, mday, hour = time.gmtime(utc_secs)[:4]
    if month < 3 or month > 11:
        return False
    if 3 < month < 11:
        return True
    if month == 3:
        second_sunday = 8 + (6 - _first_weekday(year, 3)) % 7
        return mday > second_sunday or (mday == second_sunday and hour >= 2 - std_offset_hours)
    first_sunday = 1 + (6 - _first_weekday(year, 11)) % 7
    return mday < first_sunday or (mday == first_sunday and hour < 1 - std_offset_hours)


def _first_weekday(year, month):
    return time.gmtime(time.mktime((year, month, 1, 0, 0, 0, 0, 0)))[6]
