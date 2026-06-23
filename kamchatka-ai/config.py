import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.environ["BOT_TOKEN"]
TG_API_ID = int(os.environ["TG_API_ID"])
TG_API_HASH = os.environ["TG_API_HASH"]
TG_PHONE = os.environ["TG_PHONE"]
OPENROUTER_API_KEY = os.environ["OPENROUTER_API_KEY"]

ALLOWED_USER_IDS = {
    int(uid.strip())
    for uid in os.environ["ALLOWED_USER_IDS"].split(",")
}

GOVERNOR_CHANNELS = [
    ch.strip() for ch in os.environ.get("GOVERNOR_CHANNELS", "").split(",") if ch.strip()
]

DB_PATH = os.environ.get("DB_PATH", "kamchatka.db")

DIGEST_HOUR_UTC = int(os.environ.get("DIGEST_HOUR_UTC", 19))
DIGEST_MINUTE_UTC = int(os.environ.get("DIGEST_MINUTE_UTC", 0))

# Пороги USGS
USGS_ALERT_MAGNITUDE = 5.5    # 🔴 ТРЕВОГА
USGS_INFO_MAGNITUDE = 4.5     # 🟡 ВНИМАНИЕ

# Камчатка: bbox для USGS
USGS_MIN_LAT = 50.0
USGS_MAX_LAT = 64.0
USGS_MIN_LON = 158.0
USGS_MAX_LON = 170.0

# Скользящее окно диалога
SESSION_WINDOW_SIZE = 20
