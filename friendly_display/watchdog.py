import time
from machine import WDT, Timer

_wdt = None
_timer = None
_limit_ms = 0
_last_ms = 0


def start(limit_seconds):
    global _wdt, _timer, _limit_ms
    _limit_ms = limit_seconds * 1000
    checkin()
    _wdt = WDT(timeout=8000)
    _timer = Timer(mode=Timer.PERIODIC, period=1000, callback=_check)


def checkin():
    global _last_ms
    _last_ms = time.ticks_ms()


def _check(_):
    if time.ticks_diff(time.ticks_ms(), _last_ms) < _limit_ms:
        _wdt.feed()
