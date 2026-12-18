from secrets import WIFI_PASSWORD, WIFI_SSID


def _num(value, fmt="%.1f"):
    return "--" if value is None else fmt % value


class Panel:
    needs_network = False

    def __init__(self, config, sources):
        self.config = config
        self.ticks = config.get("ticks", 1)
        self._countdown = self.ticks
        self.x, self.y = config.get("position", (0, 0))
        self.width, self.height = config.get("size", (100, 100))
        self.name = config.get("name", "")
        self.stale = False

    def tick(self):
        if self.ticks == 0:
            return False
        self._countdown -= 1
        if self._countdown <= 0:
            self._countdown = self.ticks
            return True
        return False

    def refresh(self):
        pass

    def draw(self, writer):
        pass


class TablePanel(Panel):
    def __init__(self, config, sources):
        super().__init__(config, sources)
        self.lines = []
        self.column_width = config.get("column_width", self.width)

    def draw(self, writer):
        dy = int(1.2 * writer.line_height)
        y = self.y
        for line in self.lines:
            if len(line) == 1:
                widths = (self.width,)
            elif isinstance(self.column_width, list):
                widths = self.column_width
            else:
                widths = (self.column_width,) * len(line)
            x = self.x
            for text, width in zip(line, widths):
                writer.text(text, x, y, max_width=width - 10)
                x += width
            y += dy
        if self.stale:
            writer.label("stale", self.x + self.width, self.y)


class ClockPanel(TablePanel):
    def __init__(self, config, sources):
        super().__init__(config, sources)
        self.source = sources["clock"]

    def refresh(self):
        self.lines = [["{:04d}/{:02d}/{:02d} {:02d}:{:02d}:{:02d}".format(*self.source.fetch()[:6])]]


class CurrentWeatherPanel(TablePanel):
    needs_network = True

    def __init__(self, config, sources):
        super().__init__(config, sources)
        self.source = sources["weather"]

    def refresh(self):
        current = self.source.fetch()["current"]
        self.lines = [
            [current["time"].split("T")[0].replace("-", "/")],
            ["%s F" % _num(current.get("temperature_2m"))],
        ]


class WeatherForecastPanel(TablePanel):
    needs_network = True

    def __init__(self, config, sources):
        super().__init__(config, sources)
        self.source = sources["weather"]
        self.max_days = config.get("max_days")

    def refresh(self):
        daily = self.source.fetch()["daily"]
        end = None if self.max_days is None else self.max_days + 1
        self.lines = [
            [d.replace("-", "/") for d in daily["time"][1:end]],
            ["%s - %s F" % (_num(lo), _num(hi))
             for lo, hi in zip(daily["temperature_2m_min"][1:end], daily["temperature_2m_max"][1:end])],
            ["%s%%" % _num(p, "%d") for p in daily["precipitation_probability_max"][1:end]],
        ]


class MBTAPanel(TablePanel):
    needs_network = True

    def __init__(self, config, sources):
        super().__init__(config, sources)
        self.source = sources["mbta"]
        self.stops = [str(s) for s in config["stops"]]
        self.routes = [str(r) for r in config.get("routes", [])]
        self.max_departures = config.get("max_departures", 5)

    def refresh(self):
        departures = self.source.fetch(self.stops, self.routes)[:self.max_departures]
        lines = [[self.name.upper()]]
        if not departures:
            lines.append(["No upcoming arrivals scheduled."])
        for dep in departures:
            lines.append(["%s to %s" % (dep.route, dep.destination), "%d min" % dep.minutes_away, dep.stop_name])
        self.lines = lines


class QRCodePanel(Panel):
    def __init__(self, config, sources):
        super().__init__(config, sources)
        self.scale = config.get("scale", 1)
        self.matrix = None
        try:
            from uQR import QRCode
        except Exception:
            return
        qr = QRCode(version=4, border=0)
        qr.add_data("WIFI:S:%s;T:WPA;P:%s;H:false;;" % (WIFI_SSID, WIFI_PASSWORD))
        self.matrix = qr.get_matrix()
        self.width = self.height = len(self.matrix) * self.scale

    def draw(self, writer):
        if self.matrix is None:
            return
        for row, values in enumerate(self.matrix):
            for col, value in enumerate(values):
                if value:
                    writer.block(self.x + col * self.scale, self.y + row * self.scale, self.scale)


PANEL_TYPES = {
    "clock": ClockPanel,
    "current_weather": CurrentWeatherPanel,
    "weather_forecast": WeatherForecastPanel,
    "mbta": MBTAPanel,
    "qrcode": QRCodePanel,
}