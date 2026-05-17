# bot.py
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, ContextTypes, 
    CallbackQueryHandler
)
from telegram.constants import ParseMode

from config import BOT_TOKEN, CHANNEL_ID, ADMIN_IDS, POST_INTERVAL_HOURS, TOP_COINS_COUNT
from crypto_data import CryptoData
from analysis import TechnicalAnalysis, AnalysisResult
from chart_generator import ChartGenerator
from news_fetcher import NewsFetcher

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class CryptoBot:
    def __init__(self):
        self.crypto = CryptoData()
        self.news = NewsFetcher()
        self.chart_gen = ChartGenerator()
        self.application: Optional[Application] = None

    async def start(self):
        self.application = Application.builder().token(BOT_TOKEN).build()

        # Handlers
        self.application.add_handler(CommandHandler("start", self.cmd_start))
        self.application.add_handler(CommandHandler("help", self.cmd_help))
        self.application.add_handler(CommandHandler("price", self.cmd_price))
        self.application.add_handler(CommandHandler("analyze", self.cmd_analyze))
        self.application.add_handler(CommandHandler("news", self.cmd_news))
        self.application.add_handler(CommandHandler("market", self.cmd_market))
        self.application.add_handler(CommandHandler("postnow", self.cmd_post_now))
        self.application.add_handler(CommandHandler("trending", self.cmd_trending))

        # Callbacks
        self.application.add_handler(CallbackQueryHandler(self.on_callback))

        # Scheduled Jobs
        job_queue = self.application.job_queue

        job_queue.run_repeating(
            self.scheduled_post,
            interval=timedelta(hours=POST_INTERVAL_HOURS),
            first=timedelta(minutes=5)
        )

        job_queue.run_daily(
            self.daily_analysis,
            time=datetime.time(hour=9, minute=0)
        )

        logger.info("Bot started...")
        await self.application.initialize()
        await self.application.start()
        await self.application.updater.start_polling()

        await asyncio.Event().wait()

    async def cmd_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        welcome_text = """Welcome """ + user.first_name + """!

Crypto Analysis Bot - Your Channel Admin

Features:
- Live prices for 10,000+ coins
- Technical Analysis (RSI, Bollinger, MA)
- Professional charts with data
- Crypto news updates
- Auto-posting to channel

Commands:
/price [coin] - Get price
/analyze [coin] - Technical analysis
/news - Latest news
/market - Market overview
/trending - Trending coins
/postnow - Manual post (admin)

Auto-posts every """ + str(POST_INTERVAL_HOURS) + """ hours!"""

        keyboard = [
            [InlineKeyboardButton("Analyze Bitcoin", callback_data="analyze_bitcoin")],
            [InlineKeyboardButton("News Now", callback_data="news_now")],
            [InlineKeyboardButton("Market Today", callback_data="market_now")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            welcome_text, 
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=reply_markup
        )

    async def cmd_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        help_text = """Bot Commands:

For Users:
- /price bitcoin - Get coin price
- /analyze ethereum - Technical analysis
- /news - Latest crypto news
- /market - Market stats
- /trending - Trending coins

For Admins:
- /postnow - Post to channel now

Examples:
- /price btc
- /analyze cardano
- /price solana"""
        await update.message.reply_text(help_text, parse_mode=ParseMode.MARKDOWN)

    async def cmd_price(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not context.args:
            await update.message.reply_text(
                "Usage: /price [coin name]\nExample: /price bitcoin or /price btc"
            )
            return

        coin_query = context.args[0].lower()
        coins = self.crypto.get_top_coins(100)
        coin = None

        for c in coins:
            if (coin_query in c["id"].lower() or 
                coin_query in c["symbol"].lower() or
                coin_query in c["name"].lower()):
                coin = c
                break

        if not coin:
            await update.message.reply_text("Coin not found! Try another name.")
            return

        price = coin["current_price"]
        change_24h = coin.get("price_change_percentage_24h", 0) or 0
        change_7d = coin.get("price_change_percentage_7d_in_currency", 0) or 0
        market_cap = coin.get("market_cap", 0) or 0
        volume = coin.get("total_volume", 0) or 0

        emoji = "+" if change_24h >= 0 else "-"

        message = """"" + coin["name"] + """ (""" + coin["symbol"].upper() + """)
------------------------
Price: $""" + f"{price:,.2f}" + ""
24h: """ + emoji + f"{change_24h:+.2f}" + """%
7d: """ + f"{change_7d:+.2f}" + """%
Market Cap: $""" + f"{market_cap:,.0f}" + ""
Volume: $""" + f"{volume:,.0f}" + ""
------------------------
Updated: """ + datetime.now().strftime("%H:%M:%S")

        if coin.get("image"):
            await update.message.reply_photo(
                photo=coin["image"],
                caption=message,
                parse_mode=ParseMode.MARKDOWN
            )
        else:
            await update.message.reply_text(message, parse_mode=ParseMode.MARKDOWN)

    async def cmd_analyze(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not context.args:
            await update.message.reply_text(
                "Usage: /analyze [coin name]\nExample: /analyze bitcoin"
            )
            return

        coin_query = context.args[0].lower()
        coins = self.crypto.get_top_coins(100)
        coin_id = None
        coin_name = None
        coin_symbol = None

        for c in coins:
            if (coin_query in c["id"].lower() or 
                coin_query in c["symbol"].lower()):
                coin_id = c["id"]
                coin_name = c["name"]
                coin_symbol = c["symbol"]
                break

        if not coin_id:
            await update.message.reply_text("Coin not found!")
            return

        await update.message.reply_text("Analyzing " + coin_name + "...")

        history = self.crypto.get_coin_history(coin_id, days=30)
        if not history:
            await update.message.reply_text("Failed to fetch historical data!")
            return

        prices = [p[1] for p in history.get("prices", [])]
        volumes = [v[1] for v in history.get("total_volumes", [])]
        dates = [datetime.fromtimestamp(p[0]/1000) for p in history.get("prices", [])]

        current_price = prices[-1] if prices else 0
        high_24h = max(prices[-2:]) if len(prices) >= 2 else current_price
        low_24h = min(prices[-2:]) if len(prices) >= 2 else current_price

        analysis = TechnicalAnalysis.analyze_coin(
            prices, volumes, current_price, high_24h, low_24h
        )

        chart_buf = self.chart_gen.generate_price_chart(
            prices, dates, coin_name, coin_symbol,
            analysis={"volumes": volumes}
        )

        signal_emoji = {
            "STRONG BUY": "STRONG BUY",
            "BUY": "BUY",
            "NEUTRAL": "NEUTRAL",
            "SELL": "SELL",
            "STRONG SELL": "STRONG SELL"
        }

        message = """Technical Analysis: """ + coin_name + """ (""" + coin_symbol.upper() + """)
------------------------
Current Price: $""" + f"{current_price:,.2f}" + ""

Signal: """ + signal_emoji.get(analysis.signal, "NEUTRAL") + """ - """ + analysis.signal + ""
Confidence: """ + str(analysis.confidence) + """%
Trend: """ + analysis.trend + ""

Support: $""" + f"{analysis.support:,.2f}" + ""
Resistance: $""" + f"{analysis.resistance:,.2f}" + ""

Analysis:"""

        for reason in analysis.reasons:
            message = message + "\n- " + reason

        message = message + "\n\n" + datetime.now().strftime("%Y-%m-%d %H:%M")

        await update.message.reply_photo(
            photo=chart_buf,
            caption=message,
            parse_mode=ParseMode.MARKDOWN
        )

    async def cmd_news(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("Fetching news...")

        news_items = self.news.fetch_all_news()
        if not news_items:
            await update.message.reply_text("Failed to fetch news!")
            return

        message = self.news.format_news_message(news_items)
        await update.message.reply_text(
            message, 
            parse_mode=ParseMode.MARKDOWN,
            disable_web_page_preview=True
        )

    async def cmd_market(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("Fetching market data...")

        coins = self.crypto.get_top_coins(TOP_COINS_COUNT)
        if not coins:
            await update.message.reply_text("Failed to fetch market data!")
            return

        global_data = self.crypto.get_global_data()
        sentiment = self.news.get_market_sentiment(coins)

        chart_buf = self.chart_gen.generate_market_overview(coins)

        message = """Market Overview
------------------------

"""

        if global_data and global_data.get("data"):
            gd = global_data["data"]
            mcap = gd.get("total_market_cap", {}).get("usd", 0)
            volume = gd.get("total_volume", {}).get("usd", 0)
            btc_dominance = gd.get("market_cap_percentage", {}).get("btc", 0)

            message = message + """Total Market Cap: $""" + f"{mcap:,.0f}" + ""
24h Volume: $""" + f"{volume:,.0f}" + ""
BTC Dominance: """ + f"{btc_dominance:.1f}" + """%
Sentiment: """ + sentiment + """

"""

        message = message + """Top 10 Coins:
"""
        for i, coin in enumerate(coins[:10], 1):
            emoji = "+" if (coin.get("price_change_percentage_24h") or 0) >= 0 else "-"
            message = message + str(i) + """. """ + coin["name"] + """ (""" + coin["symbol"].upper() + """)
   $""" + f"{coin['current_price']:,.2f}" + """ """ + emoji + """ """ + f"{(coin.get('price_change_percentage_24h') or 0):+.2f}" + """%
"""

        message = message + "\n" + datetime.now().strftime("%H:%M:%S")

        await update.message.reply_photo(
            photo=chart_buf,
            caption=message,
            parse_mode=ParseMode.MARKDOWN
        )

    async def cmd_trending(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("Fetching trending coins...")

        trending = self.crypto.get_trending_coins()
        if not trending:
            await update.message.reply_text("Failed to fetch trending coins!")
            return

        message = """Trending Coins
------------------------

"""

        for i, item in enumerate(trending[:7], 1):
            coin = item.get("item", {})
            message = message + str(i) + """. """ + coin.get("name", "Unknown") + """ (""" + coin.get("symbol", "").upper() + """)
   Rank: #""" + str(coin.get("market_cap_rank", "N/A")) + ""
   Price: $""" + f"{coin.get('price_btc', 0):.8f}" + """ BTC

"""

        message = message + """These coins are getting attention!"""

        await update.message.reply_text(message, parse_mode=ParseMode.MARKDOWN)

    async def cmd_post_now(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id

        if user_id not in ADMIN_IDS:
            await update.message.reply_text("You are not authorized!")
            return

        if not CHANNEL_ID:
            await update.message.reply_text("Channel ID not configured!")
            return

        await update.message.reply_text("Posting to channel now...")

        try:
            await self.post_market_update()
            await update.message.reply_text("Posted successfully!")
        except Exception as e:
            await update.message.reply_text("Error: " + str(e))

    async def on_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()

        data = query.data

        if data == "analyze_bitcoin":
            context.args = ["bitcoin"]
            await self.cmd_analyze(update, context)
        elif data == "news_now":
            await self.cmd_news(update, context)
        elif data == "market_now":
            await self.cmd_market(update, context)

    async def scheduled_post(self, context: ContextTypes.DEFAULT_TYPE):
        logger.info("Running scheduled post...")
        if not CHANNEL_ID:
            logger.warning("No channel ID configured!")
            return

        try:
            await self.post_market_update()
            logger.info("Scheduled post completed successfully")
        except Exception as e:
            logger.error("Scheduled post failed: " + str(e))

    async def daily_analysis(self, context: ContextTypes.DEFAULT_TYPE):
        logger.info("Running daily analysis...")
        if not CHANNEL_ID:
            return

        try:
            coins = self.crypto.get_top_coins(1)
            if not coins:
                return

            btc = coins[0]
            history = self.crypto.get_coin_history(btc["id"], days=30)
            if not history:
                return

            prices = [p[1] for p in history.get("prices", [])]
            volumes = [v[1] for v in history.get("total_volumes", [])]
            dates = [datetime.fromtimestamp(p[0]/1000) for p in history.get("prices", [])]

            current_price = prices[-1] if prices else 0
            analysis = TechnicalAnalysis.analyze_coin(
                prices, volumes, current_price, 
                max(prices[-2:]) if len(prices) >= 2 else current_price,
                min(prices[-2:]) if len(prices) >= 2 else current_price
            )

            chart_buf = self.chart_gen.generate_price_chart(
                prices, dates, btc["name"], btc["symbol"],
                analysis={"volumes": volumes}
            )

            signal_emoji = {
                "STRONG BUY": "STRONG BUY",
                "BUY": "BUY",
                "NEUTRAL": "NEUTRAL",
                "SELL": "SELL",
                "STRONG SELL": "STRONG SELL"
            }

            message = """Daily Bitcoin Analysis
------------------------

Price: $""" + f"{current_price:,.2f}" + ""
Signal: """ + signal_emoji.get(analysis.signal, "NEUTRAL") + """ - """ + analysis.signal + ""
Confidence: """ + str(analysis.confidence) + """%
Trend: """ + analysis.trend + ""

Support: $""" + f"{analysis.support:,.2f}" + ""
Resistance: $""" + f"{analysis.resistance:,.2f}" + ""

Analysis:"""

            for reason in analysis.reasons:
                message = message + "\n- " + reason

            message = message + "\n\n" + datetime.now().strftime("%Y-%m-%d %H:%M") + """
This is not financial advice"""

            await context.bot.send_photo(
                chat_id=CHANNEL_ID,
                photo=chart_buf,
                caption=message,
                parse_mode=ParseMode.MARKDOWN
            )

        except Exception as e:
            logger.error("Daily analysis failed: " + str(e))

    async def post_market_update(self):
        if not CHANNEL_ID:
            return

        coins = self.crypto.get_top_coins(TOP_COINS_COUNT)
        if not coins:
            return

        global_data = self.crypto.get_global_data()
        sentiment = self.news.get_market_sentiment(coins)

        chart_buf = self.chart_gen.generate_market_overview(coins)

        message = """Crypto Market Update
------------------------

"""

        if global_data and global_data.get("data"):
            gd = global_data["data"]
            mcap = gd.get("total_market_cap", {}).get("usd", 0)
            volume = gd.get("total_volume", {}).get("usd", 0)
            btc_dominance = gd.get("market_cap_percentage", {}).get("btc", 0)

            message = message + """Market Cap: $""" + f"{mcap:,.0f}" + ""
Volume: $""" + f"{volume:,.0f}" + ""
BTC Dom: """ + f"{btc_dominance:.1f}" + """%
Sentiment: """ + sentiment + """

"""

        message = message + """Top 10:
"""
        for i, coin in enumerate(coins[:10], 1):
            emoji = "+" if (coin.get("price_change_percentage_24h") or 0) >= 0 else "-"
            message = message + str(i) + """. """ + coin["name"] + """ (""" + coin["symbol"].upper() + "")
   $""" + f"{coin['current_price']:,.2f}" + """ """ + emoji + """ """ + f"{(coin.get('price_change_percentage_24h') or 0):+.2f}" + """%
"""

        message = message + "\n" + datetime.now().strftime("%H:%M:%S") + """
Auto-posted by CryptoBot"""

        await self.application.bot.send_photo(
            chat_id=CHANNEL_ID,
            photo=chart_buf,
            caption=message,
            parse_mode=ParseMode.MARKDOWN
        )

if __name__ == "__main__":
    bot = CryptoBot()
    asyncio.run(bot.start())
