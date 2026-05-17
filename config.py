# config.py
import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = "7912998305:AAG5NZTS2qiOqOmZXAjIADQ06QbtMw1oGFI"
CHANNEL_ID = os.getenv("CHANNEL_ID", "")
ADMIN_IDS = []
_admin_ids_str = os.getenv("ADMIN_IDS", "")
if _admin_ids_str:
    ADMIN_IDS = [int(x.strip()) for x in _admin_ids_str.split(",") if x.strip()]

COINGECKO_API_KEY = os.getenv("COINGECKO_API_KEY", "")

NEWS_SOURCES = {
    "coindesk": "https://www.coindesk.com/arc/outboundfeeds/rss/",
    "cointelegraph": "https://cointelegraph.com/rss",
    "decrypt": "https://decrypt.co/feed",
}

POST_INTERVAL_HOURS = 4
TOP_COINS_COUNT = 10
CHART_DAYS = 30
