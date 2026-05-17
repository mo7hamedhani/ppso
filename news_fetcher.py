# news_fetcher.py
import feedparser
import requests
from bs4 import BeautifulSoup
from typing import List, Dict
from datetime import datetime
import random
from config import NEWS_SOURCES

class NewsFetcher:
    def __init__(self):
        self.sources = NEWS_SOURCES

    def fetch_rss_news(self, source: str, max_items: int = 5) -> List[Dict]:
        try:
            feed = feedparser.parse(self.sources.get(source, ""))
            news_items = []
            for entry in feed.entries[:max_items]:
                summary = entry.get("summary", "")
                if summary:
                    soup = BeautifulSoup(summary, "html.parser")
                    summary = soup.get_text()[:300]
                news_items.append({
                    "title": entry.get("title", ""),
                    "link": entry.get("link", ""),
                    "summary": summary + "..." if summary else "",
                    "published": entry.get("published", ""),
                    "source": source
                })
            return news_items
        except Exception as e:
            print(f"Error fetching RSS from {source}: {e}")
            return []

    def fetch_all_news(self, max_per_source: int = 3) -> List[Dict]:
        all_news = []
        for source in self.sources.keys():
            news = self.fetch_rss_news(source, max_per_source)
            all_news.extend(news)
        random.shuffle(all_news)
        return all_news[:10]

    def format_news_message(self, news_items: List[Dict]) -> str:
        message = "📰 *Crypto News*\n"
        message += "━━━━━━━━━━━━━━━\n\n"
        for i, item in enumerate(news_items[:5], 1):
            message += f"🔸 *{item[chr(39)+chr(39)+chr(39)]title[chr(39)+chr(39)+chr(39)]}*\n"
            if item['summary']:
                message += f"📝 {item[chr(39)+chr(39)+chr(39)]summary[chr(39)+chr(39)+chr(39)][:200]}...\n"
            message += f"🔗 [Read more]({item[chr(39)+chr(39)+chr(39)]link[chr(39)+chr(39)+chr(39)]})\n"
            message += f"📌 Source: {item[chr(39)+chr(39)+chr(39)]source[chr(39)+chr(39)+chr(39)].title()}\n\n"
        message += "━━━━━━━━━━━━━━━\n"
        message += "💡 Follow for more updates!"
        return message

    def get_market_sentiment(self, coins_data: List[Dict]) -> str:
        positive = sum(1 for c in coins_data if (c.get(chr(39)+chr(39)+chr(39)]price_change_percentage_24h[chr(39)+chr(39)+chr(39)]) or 0) > 0)
        total = len(coins_data)
        if total == 0:
            return "Unknown"
        ratio = positive / total
        if ratio >= 0.7: return "Very Bullish"
        elif ratio >= 0.55: return "Bullish"
        elif ratio <= 0.3: return "Very Bearish"
        elif ratio <= 0.45: return "Bearish"
        else: return "Neutral"
