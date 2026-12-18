import gc
import time
import network
import ntptime
import urequests
from secrets import WIFI_SSID, WIFI_PASSWORD
from . import log

NTP_INTERVAL = 86400


def get_json(url, params=None, headers=None, timeout=6):
    if params:
        url += "?" + "&".join(
            "%s=%s" % (k, ",".join(str(x) for x in v) if isinstance(v, (list, tuple)) else v)
            for k, v in params.items()
        )
    gc.collect()
    resp = urequests.get(url, headers=headers or {}, timeout=timeout)
    try:
        if resp.status_code != 200:
            raise OSError("HTTP %d: %s" % (resp.status_code, url))
        return resp.json()
    finally:
        resp.close()


class WiFi:
    def __init__(self, connect_timeout=20, attempts=3):
        self.wlan = network.WLAN(network.STA_IF)
        self.connect_timeout = connect_timeout
        self.attempts = attempts
        self.last_ntp = None

    def ensure(self):
        for attempt in range(self.attempts):
            if self.wlan.isconnected() or self._connect():
                self._sync_time()
                return True
            time.sleep(5 * (attempt + 1))
        return False

    def _connect(self):
        try:
            self.wlan.disconnect()
        except OSError:
            pass
        self.wlan.active(False)
        time.sleep(1)
        self.wlan.active(True)
        self.wlan.config(pm=network.WLAN.PM_NONE)
        self.wlan.connect(WIFI_SSID, WIFI_PASSWORD)
        deadline = time.ticks_add(time.ticks_ms(), self.connect_timeout * 1000)
        while time.ticks_diff(deadline, time.ticks_ms()) > 0:
            if self.wlan.isconnected():
                log.info("wifi connected, ip %s" % self.wlan.ifconfig()[0])
                return True
            time.sleep_ms(500)
        log.error("wifi connect failed, status %d" % self.wlan.status())
        return False

    def _sync_time(self):
        if self.last_ntp is not None and time.time() - self.last_ntp < NTP_INTERVAL:
            return
        try:
            ntptime.settime()
            self.last_ntp = time.time()
        except Exception as e:
            log.error(e, "ntp")
