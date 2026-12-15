import urequests as requests

class Client:
    def __init__(self, base_url, api_key=None):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        
class WeatherClient(Client):
    def __init__(self, base_url="https://api.open-meteo.com/v1/forecast", api_key=None, latitude=0, longitude=0):
        super().__init__(base_url, api_key)
        self.latitude = latitude
        self.longitude = longitude
        
    def fetch_daily(self):
        params = {
            "latitude": self.latitude,
            "longitude": self.longitude,
            "daily": ["temperature_2m_max", "temperature_2m_min", "precipitation_probability_max"],
            "temperature_unit": "fahrenheit",
            "timezone": "auto"
        }
        query_string = "&".join(f"{k}={','.join(v) if isinstance(v, list) else v}" for k, v in params.items())
        full_url = f"{self.base_url}?{query_string}"
        resp = requests.get(full_url, timeout=10).json()
        return resp
        
    def fetch_current(self):
        params = {
            "latitude": self.latitude,
            "longitude": self.longitude,
            "current": ["temperature_2m", "weather_code"],
            "temperature_unit": "fahrenheit",
            "timezone": "auto"
        }
        query_string = "&".join(f"{k}={','.join(v) if isinstance(v, list) else v}" for k, v in params.items())
        full_url = f"{self.base_url}?{query_string}"
        resp = requests.get(full_url, timeout=10).json()
        return resp

class MBTAClient(Client):
    def __init__(self, base_url="https://api-v3.mbta.com", api_key=None):
        super().__init__(base_url, api_key)
        self.headers = {"Accept": "application/vnd.api+json"}
        if self.api_key and self.api_key != "YOUR_FREE_MBTA_API_KEY":
            self.headers["x-api-key"] = self.api_key
        self._stop_name_cache = {}

    def get_stop_name(self, stop_id):
        if stop_id in self._stop_name_cache:
            return self._stop_name_cache[stop_id]
        try:
            resp = requests.get(
                f"{self.base_url}/stops/{stop_id}", headers=self.headers, timeout=10
            )
            #resp.raise_for_status()
            name = resp.json()["data"]["attributes"]["name"]
        except Exception:
            name = f"Stop #{stop_id}"
        self._stop_name_cache[stop_id] = name
        return name

    def fetch_predictions(self, stop_ids, route_ids=None):
        params = {
            "filter[stop]": ",".join(str(s) for s in stop_ids),
            "include": "route",
            "sort": "arrival_time",
        }
        if route_ids:
            params["filter[route]"] = ",".join(str(r) for r in route_ids)
            
        query_string = "&".join(f"{k}={v}" for k, v in params.items())
        full_url = f"{self.base_url}/predictions?{query_string}"
        resp = requests.get(full_url, headers=self.headers, timeout=10).json()
        #resp.raise_for_status()
        return resp
