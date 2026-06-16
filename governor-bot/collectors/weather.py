import requests


def fetch_weather(api_key: str, city: str = "Petropavlovsk-Kamchatsky") -> dict:
    try:
        resp = requests.get(
            "https://api.openweathermap.org/data/2.5/weather",
            params={"q": city, "appid": api_key, "units": "metric", "lang": "ru"},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        return {
            "temp": round(data["main"]["temp"]),
            "description": data["weather"][0]["description"],
            "city": "Петропавловск-Камчатский",
        }
    except Exception as e:
        print(f"[Weather] Error: {e}")
        return {"temp": None, "description": "данные недоступны", "city": "Петропавловск-Камчатский"}
