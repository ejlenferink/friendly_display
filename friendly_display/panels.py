from secrets import WIFI_PASSWORD, WIFI_SSID
from .queriers import TransitGroupQuerier, CurrentWeatherQuerier, WeatherForecastQuerier
from .tools import get_local_time

class Panel():
    def __init__(self, parent, config):
        self.parent = parent
        self.config = config
        self.ticks = self.config.get('ticks')
        if self.ticks is None:
            self.ticks = 1
        self._tick = self.ticks
        self.scale = self.config.get('scale') or 1
        self.x, self.y = self.config.get('position') or (0, 0)
        self.width, self.height = self.config.get('size') or (100, 100)
        self.name = self.config.get('name') or ""
        
    def tick(self):
        if self.ticks == 0:
            return False
        if self.ticks == 1:
            return True
        self._tick -= 1
        if self._tick <= 0:
            self._tick = self.ticks
            return True
        return False        
        
    def refresh(self, **kwargs):
        pass

    def draw(self, **kwargs):
        pass
    
class QRCodePanel(Panel):
    def __init__(self, parent, config):
        super().__init__(parent, config)
        self.data = f"WIFI:S:{WIFI_SSID};T:WPA;P:{WIFI_PASSWORD};H:false;;"
        self.matrix = None
        qr = self.parent.qr
        if qr is not None:
            qr.clear()
            qr.add_data(self.data)
            self.matrix = qr.get_matrix()
            self.width = len(self.matrix) * self.scale
            self.height = self.width
    
class TablePanel(Panel):
    def __init__(self, parent, config):
        super().__init__(parent, config)
        self.lines = []
        
class WeatherForecastPanel(TablePanel):
    def __init__(self, parent, config):
        super().__init__(parent, config)
        self.weather_client = self.parent.weather_client
        self.querier = WeatherForecastQuerier(self.weather_client)
        
    def refresh(self):
        self.querier.refresh()
        weather = self.querier.get_items()
        max_days = self.config.get('max_days')
        if max_days is None:
            max_days = len(weather['time']) - 1
        self.lines = [
            [_.replace("-", "/") for _ in weather['time'][1:max_days+1]],
            ["%.1f - %.1f F"%(_, __) for _, __ in zip(weather['temperature_2m_min'][1:max_days+1], weather['temperature_2m_max'][1:max_days+1])],
            ["%.1f%%"%_ for _ in weather['precipitation_probability_max'][1:max_days+1]]
        ]
            
class CurrentWeatherPanel(TablePanel):
    def __init__(self, parent, config):
        super().__init__(parent, config)
        self.weather_client = self.parent.weather_client
        self.querier = CurrentWeatherQuerier(self.weather_client)

    def refresh(self):
        self.querier.refresh()
        weather = self.querier.get_items()
        if weather is None:
            return
        temperature = weather.get('temperature_2m')
        self.lines = [
            [weather['time'].split("T")[0].replace("-", "/")],
            ["%.1f F"%weather['temperature_2m']]
        ]
        

class ClockPanel(TablePanel):
    def __init__(self, parent, config):
        super().__init__(parent, config)
        self.offset_hours = self.config.get('offset_hours')
        if self.offset_hours is None:
            self.offset_hours = -4
    
    def refresh(self):
        now = get_local_time(self.offset_hours)
        self.lines = [["{:04d}/{:02d}/{:02d} {:02d}:{:02d}:{:02d}".format(*now[:6])]]
        #self.lines = [
        #    ["{:04d}/{:02d}/{:02d}".format(*now[:3])],
        #    ["{:02d}:{:02d}:{:02d}".format(*now[3:6])]
        #]

class MBTAPanel(TablePanel):
    def __init__(self, parent, config):
        super().__init__(parent, config)
        self.mbta_client = self.parent.mbta_client
        self.querier = TransitGroupQuerier(self.mbta_client, config["stops"], config.get("routes"))
        self.max_departures = self.config.get('max_departures') or 5

    def refresh(self):
        self.querier.refresh()
        self.lines = [[f"{self.name.upper()}"]]
        departures = self.querier.get_items()[: self.max_departures]
        if not departures:
            self.lines.append(["No upcoming arrivals scheduled."])
        else:
            for dep in departures:
                line = [
                    f"{dep.route} to {dep.destination}",
                    f"{dep.minutes_away} min",
                    f"{dep.stop_name}"
                ]
                self.lines.append(line)
        
        
        
        
