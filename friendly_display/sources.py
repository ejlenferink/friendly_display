import time
from .net import get_json
from .tools import parse_iso8601, is_us_dst


class Departure:
    def __init__(self, route, destination, epoch, stop_name):
        self.route = route
        self.destination = destination
        self.epoch = epoch
        self.stop_name = stop_name

    @property
    def minutes_away(self):
        return max(0, int(self.epoch - time.time()) // 60)


class ClockSource:
    def __init__(self, utc_offset_hours=-5, us_dst=True):
        self.utc_offset_hours = utc_offset_hours
        self.us_dst = us_dst

    def fetch(self):
        utc = time.time()
        offset = self.utc_offset_hours
        if self.us_dst and is_us_dst(utc, offset):
            offset += 1
        return time.localtime(utc + int(offset * 3600))


class WeatherSource:
    def __init__(self, latitude, longitude, base_url="https://api.open-meteo.com/v1/forecast", cache_seconds=30):
        self.base_url = base_url
        self.latitude = latitude
        self.longitude = longitude
        self.cache_ms = cache_seconds * 1000
        self._data = None
        self._fetched = 0

    def fetch(self):
        now = time.ticks_ms()
        if self._data is not None and time.ticks_diff(now, self._fetched) < self.cache_ms:
            return self._data
        payload = get_json(self.base_url, {
            "latitude": self.latitude,
            "longitude": self.longitude,
            "current": ["temperature_2m", "weather_code"],
            "daily": ["temperature_2m_max", "temperature_2m_min", "precipitation_probability_max"],
            "temperature_unit": "fahrenheit",
            "timezone": "auto",
        })
        self._data = {"current": payload["current"], "daily": payload["daily"]}
        self._fetched = now
        return self._data


class MBTASource:
    def __init__(self, base_url="https://api-v3.mbta.com", api_key=None):
        self.base_url = base_url.rstrip("/")
        self.headers = {"Accept": "application/vnd.api+json"}
        if api_key:
            self.headers["x-api-key"] = api_key

    def fetch(self, stops, routes=None, limit=20):
        params = {
            "filter[stop]": stops,
            "include": "route,stop",
            "fields[route]": "direction_destinations",
            "fields[stop]": "name",
            "sort": "arrival_time",
            "page[limit]": limit,
        }
        if routes:
            params["filter[route]"] = routes
        payload = get_json(self.base_url + "/predictions", params, self.headers)

        included = {}
        for item in payload.get("included", []):
            included[(item["type"], item["id"])] = item.get("attributes", {})

        predictions = payload.get("data", [])
        departures = []
        for pred in predictions:
            try:
                attrs = pred["attributes"]
                when = attrs.get("arrival_time") or attrs.get("departure_time")
                if not when:
                    continue
                rels = pred["relationships"]
                route_id = rels["route"]["data"]["id"]
                stop_id = rels["stop"]["data"]["id"]
                destinations = included.get(("route", route_id), {}).get("direction_destinations") or []
                direction = attrs.get("direction_id")
                destination = destinations[direction] if direction is not None and direction < len(destinations) else ""
                stop_name = included.get(("stop", stop_id), {}).get("name") or "Stop %s" % stop_id
                departures.append(Departure(route_id, destination, parse_iso8601(when), stop_name))
            except (KeyError, TypeError, ValueError, IndexError):
                continue

        if predictions and not departures:
            raise ValueError("no usable predictions in %d returned" % len(predictions))
        departures.sort(key=lambda d: d.epoch)
        return departures
