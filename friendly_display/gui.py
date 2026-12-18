import gc
import json
import time
import machine
from . import log, watchdog
from .net import WiFi
from .screen import Screen
from .writer import Writer
from .panels import PANEL_TYPES
from .sources import ClockSource, MBTASource, WeatherSource

CONFIG_PATH = "friendly_display/config.json"


class GUI:
    def __init__(self, config_path=CONFIG_PATH):
        with open(config_path) as f:
            config = json.load(f)
        settings = config["settings"]
        general = settings["global"]
        self.tick_ms = general.get("tick_seconds", 60) * 1000
        self.max_failed_rounds = general.get("max_failed_rounds", 10)
        self.debug = general.get("debug", False)
        self.failed_rounds = 0

        if general.get("watchdog", False):
            watchdog.start(general.get("watchdog_seconds", 300))

        self.writer = Writer(Screen())
        self.wifi = WiFi()
        self.wifi.ensure()
        log.boot()

        sources = {
            "clock": ClockSource(**settings.get("clock", {})),
            "mbta": MBTASource(**settings.get("mbta", {})),
            "weather": WeatherSource(**settings["weather"]),
        }

        self.panels = []
        for kind, panel_configs in config["panels"].items():
            cls = PANEL_TYPES.get(kind)
            if cls is None:
                log.error("unknown panel type %s" % kind)
                continue
            for panel_config in panel_configs:
                self.panels.append(cls(panel_config, sources))
        gc.collect()

    def run(self):
        watchdog.checkin()
        self.update(self.panels)
        next_tick = time.ticks_ms()
        while True:
            next_tick = time.ticks_add(next_tick, self.tick_ms)
            delay = time.ticks_diff(next_tick, time.ticks_ms())
            if delay > 0:
                time.sleep_ms(delay)
            else:
                next_tick = time.ticks_ms()
            watchdog.checkin()
            self.update([p for p in self.panels if p.tick()])

    def update(self, panels):
        if not panels:
            return
        online = not any(p.needs_network for p in panels) or self.wifi.ensure()
        attempted = succeeded = 0
        for panel in panels:
            label = panel.name or type(panel).__name__
            if panel.needs_network:
                attempted += 1
            if panel.needs_network and not online:
                panel.stale = True
            else:
                try:
                    panel.refresh()
                    panel.stale = False
                    if panel.needs_network:
                        succeeded += 1
                except Exception as e:
                    log.error(e, label + " refresh")
                    panel.stale = True
            try:
                self.writer.panel(panel)
            except Exception as e:
                log.error(e, label + " draw")
            gc.collect()
        self.writer.display()
        if self.debug:
            log.info("mem free %d" % gc.mem_free())
        self.track_failures(attempted, succeeded)

    def track_failures(self, attempted, succeeded):
        if succeeded:
            self.failed_rounds = 0
        elif attempted:
            self.failed_rounds += 1
            if self.failed_rounds >= self.max_failed_rounds:
                log.error("%d failed rounds, resetting" % self.failed_rounds)
                machine.reset()
