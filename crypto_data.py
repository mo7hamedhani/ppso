# crypto_data.py
import requests
from typing import Dict, List, Optional
from config import COINGECKO_API_KEY

class CryptoData:
    def __init__(self):
        self.base_url = "https://api.coingecko.com/api/v3"
        self.headers = {}
        if COINGECKO_API_KEY:
            self.headers["x-cg-demo-api-key"] = COINGECKO_API_KEY

    def get_top_coins(self, limit: int = 10) -> List[Dict]:
        url = f"{self.base_url}/coins/markets"
        params = {
            "vs_currency": "usd",
            "order": "market_cap_desc",
            "per_page": limit,
            "page": 1,
            "sparkline": True,
            "price_change_percentage": "24h,7d,30d"
        }
        try:
            response = requests.get(url, params=params, headers=self.headers, timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error fetching top coins: {e}")
            return []

    def get_coin_history(self, coin_id: str, days: int = 30) -> Optional[Dict]:
        url = f"{self.base_url}/coins/{coin_id}/market_chart"
        params = {"vs_currency": "usd", "days": days, "interval": "daily"}
        try:
            response = requests.get(url, params=params, headers=self.headers, timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error fetching history for {coin_id}: {e}")
            return None

    def get_global_data(self) -> Optional[Dict]:
        try:
            response = requests.get(f"{self.base_url}/global", headers=self.headers, timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error fetching global data: {e}")
            return None

    def get_trending_coins(self) -> List[Dict]:
        try:
            response = requests.get(f"{self.base_url}/search/trending", headers=self.headers, timeout=30)
            response.raise_for_status()
            return response.json().get("coins", [])
        except Exception as e:
            print(f"Error fetching trending: {e}")
            return []

    def get_coin_details(self, coin_id: str) -> Optional[Dict]:
        url = f"{self.base_url}/coins/{coin_id}"
        params = {"localization": False, "tickers": False, "market_data": True, "community_data": False, "developer_data": False}
        try:
            response = requests.get(url, params=params, headers=self.headers, timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error fetching details for {coin_id}: {e}")
            return None
