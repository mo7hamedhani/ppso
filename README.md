# Crypto Telegram Bot

Telegram bot for crypto channel with technical analysis and charts.

## Features
- Live prices for 10,000+ coins (CoinGecko API)
- Technical Analysis (RSI, Bollinger Bands, Moving Averages)
- Professional charts with data
- Crypto news updates (RSS Feeds)
- Auto-posting to channel every 4 hours
- Daily Bitcoin analysis

## Commands
| Command | Description |
|---------|-------------|
| /start | Welcome message |
| /price [coin] | Get coin price |
| /analyze [coin] | Technical analysis + chart |
| /news | Latest crypto news |
| /market | Market overview + chart |
| /trending | Trending coins |
| /postnow | Manual post (admin only) |

## Setup
```bash
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your CHANNEL_ID and ADMIN_IDS
python bot.py
```

## Security Warning
**IMPORTANT:** The token in the code is sensitive. After testing, go to @BotFather and regenerate the token.
