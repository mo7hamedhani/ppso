# chart_generator.py
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
from datetime import datetime
from typing import List, Dict, Optional
import io
from analysis import TechnicalAnalysis

plt.rcParams["font.family"] = "DejaVu Sans"

class ChartGenerator:
    @staticmethod
    def generate_price_chart(prices: List[float], dates: List[datetime], coin_name: str, coin_symbol: str, analysis: Optional[Dict] = None) -> io.BytesIO:
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), gridspec_kw={"height_ratios": [3, 1]}, facecolor="#0a0e27")

        ax1.set_facecolor("#0a0e27")
        ax1.plot(dates, prices, color="#00d4ff", linewidth=2, label="Price")
        ax1.fill_between(dates, prices, alpha=0.3, color="#00d4ff")

        if len(prices) >= 20:
            sma_20 = [TechnicalAnalysis.calculate_sma(prices[:i+1], 20) for i in range(19, len(prices))]
            ax1.plot(dates[19:], sma_20, color="#ffd700", linewidth=1.5, label="SMA 20", alpha=0.8)

        if len(prices) >= 50:
            sma_50 = [TechnicalAnalysis.calculate_sma(prices[:i+1], 50) for i in range(49, len(prices))]
            ax1.plot(dates[49:], sma_50, color="#ff6b6b", linewidth=1.5, label="SMA 50", alpha=0.8)

        if len(prices) >= 20:
            upper_band, middle_band, lower_band = [], [], []
            for i in range(19, len(prices)):
                u, m, l = TechnicalAnalysis.calculate_bollinger_bands(prices[:i+1])
                upper_band.append(u)
                middle_band.append(m)
                lower_band.append(l)
            ax1.plot(dates[19:], upper_band, color="#ff00ff", linewidth=1, linestyle="--", alpha=0.5, label="BB Upper")
            ax1.plot(dates[19:], lower_band, color="#ff00ff", linewidth=1, linestyle="--", alpha=0.5, label="BB Lower")
            ax1.fill_between(dates[19:], upper_band, lower_band, alpha=0.1, color="#ff00ff")

        ax1.set_ylabel("Price (USD)", color="white", fontsize=12)
        ax1.tick_params(colors="white")
        ax1.grid(True, alpha=0.2, color="white")
        ax1.legend(loc="upper left", facecolor="#1a1f3a", edgecolor="white", labelcolor="white", fontsize=9)

        current_price = prices[-1] if prices else 0
        title = f"{coin_name} ({coin_symbol.upper()}) - ${current_price:,.2f}"
        ax1.set_title(title, color="white", fontsize=14, fontweight="bold", pad=20)

        if analysis and "volumes" in analysis:
            volumes = analysis["volumes"]
            ax2.set_facecolor("#0a0e27")
            colors = ["#00ff88" if prices[i] >= prices[i-1] else "#ff4757" for i in range(1, len(prices))]
            ax2.bar(dates[1:], volumes[1:], color=colors, alpha=0.7, width=0.8)
            ax2.set_ylabel("Volume", color="white", fontsize=10)
            ax2.tick_params(colors="white")
            ax2.grid(True, alpha=0.2, color="white")

        ax2.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
        ax2.xaxis.set_major_locator(mdates.DayLocator(interval=5))
        plt.xticks(rotation=45, color="white")

        plt.tight_layout()
        buf = io.BytesIO()
        plt.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor="#0a0e27", edgecolor="none")
        buf.seek(0)
        plt.close()
        return buf

    @staticmethod
    def generate_market_overview(coins_data: List[Dict]) -> io.BytesIO:
        fig, ax = plt.subplots(figsize=(12, 6), facecolor="#0a0e27")
        ax.set_facecolor("#0a0e27")

        names = [coin["name"][:10] for coin in coins_data[:10]]
        changes = [coin.get("price_change_percentage_24h", 0) or 0 for coin in coins_data[:10]]
        colors = ["#00ff88" if c >= 0 else "#ff4757" for c in changes]

        bars = ax.barh(names, changes, color=colors, alpha=0.8, edgecolor="white")

        for bar, change in zip(bars, changes):
            width = bar.get_width()
            ax.text(width, bar.get_y() + bar.get_height()/2, f"{change:+.2f}%", ha="left" if width >= 0 else "right", va="center", color="white", fontweight="bold", fontsize=10)

        ax.axvline(x=0, color="white", linewidth=1)
        ax.set_xlabel("Change % (24h)", color="white", fontsize=12)
        ax.set_title("Top 10 Coins - 24h Performance", color="white", fontsize=14, fontweight="bold", pad=20)
        ax.tick_params(colors="white")
        ax.grid(True, alpha=0.2, color="white", axis="x")

        plt.tight_layout()
        buf = io.BytesIO()
        plt.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor="#0a0e27")
        buf.seek(0)
        plt.close()
        return buf
