from datetime import datetime, timezone

import requests

from config import (
    USGS_MIN_LAT, USGS_MAX_LAT, USGS_MIN_LON, USGS_MAX_LON,
    USGS_INFO_MAGNITUDE,
)

USGS_URL = (
    "https://earthquake.usgs.gov/fdsnws/event/1/query"
    f"?format=geojson"
    f"&minlatitude={USGS_MIN_LAT}&maxlatitude={USGS_MAX_LAT}"
    f"&minlongitude={USGS_MIN_LON}&maxlongitude={USGS_MAX_LON}"
    f"&minmagnitude={USGS_INFO_MAGNITUDE}"
    f"&orderby=time&limit=10"
)


class UsgsCollector:
    def fetch_recent(self) -> list[dict]:
        """Вернуть список недавних землетрясений у берегов Камчатки."""
        try:
            resp = requests.get(USGS_URL, timeout=10)
            resp.raise_for_status()
            features = resp.json().get("features", [])
        except Exception:
            return []

        result = []
        for f in features:
            props = f.get("properties", {})
            mag = props.get("mag")
            place = props.get("place", "")
            ts = props.get("time", 0) / 1000
            dt = datetime.fromtimestamp(ts, tz=timezone.utc)
            result.append({
                "source": "usgs",
                "magnitude": mag,
                "place": place,
                "time_utc": dt,
                "time_str": dt.strftime("%d.%m %H:%M UTC"),
                "text": f"Землетрясение M{mag} {place}",
            })
        return result
