from datetime import datetime
from pathlib import Path
import json

import requests


class HolidayApiService:
    API_URL = "https://date.nager.at/api/v3/PublicHolidays/{year}/PH"

    def __init__(self, timeout=5, cache_dir="data/cache"):
        self.timeout = timeout
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def get_holidays(self, year):
        cache_file = self.cache_dir / f"ph-holidays-{year}.json"
        if cache_file.exists():
            try:
                cached = json.loads(cache_file.read_text(encoding="utf-8"))
                if isinstance(cached, list):
                    return cached
            except (json.JSONDecodeError, OSError):
                pass
        try:
            response = requests.get(
                self.API_URL.format(year=year),
                timeout=self.timeout,
                headers={"Accept": "application/json"},
            )
            response.raise_for_status()
            holidays = response.json()
            if not isinstance(holidays, list):
                raise ValueError("Holiday API returned invalid JSON")
            cache_file.write_text(json.dumps(holidays), encoding="utf-8")
            return holidays
        except (requests.RequestException, ValueError, json.JSONDecodeError) as error:
            if cache_file.exists():
                try:
                    return json.loads(cache_file.read_text(encoding="utf-8"))
                except (json.JSONDecodeError, OSError):
                    pass
            return {"error": str(error), "fallback": []}
