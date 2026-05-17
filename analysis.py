# analysis.py
import numpy as np
from typing import Dict, List, Tuple
from dataclasses import dataclass

@dataclass
class AnalysisResult:
    signal: str
    confidence: int
    reasons: List[str]
    support: float
    resistance: float
    trend: str

class TechnicalAnalysis:
    @staticmethod
    def calculate_rsi(prices: List[float], period: int = 14) -> float:
        if len(prices) < period + 1:
            return 50.0
        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])
        if avg_loss == 0:
            return 100.0
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return rsi

    @staticmethod
    def calculate_sma(prices: List[float], period: int) -> float:
        if len(prices) < period:
            return prices[-1] if prices else 0
        return np.mean(prices[-period:])

    @staticmethod
    def calculate_ema(prices: List[float], period: int) -> float:
        if len(prices) < period:
            return prices[-1] if prices else 0
        multiplier = 2 / (period + 1)
        ema = prices[0]
        for price in prices[1:]:
            ema = (price * multiplier) + (ema * (1 - multiplier))
        return ema

    @staticmethod
    def calculate_bollinger_bands(prices: List[float], period: int = 20) -> Tuple[float, float, float]:
        if len(prices) < period:
            return prices[-1], prices[-1], prices[-1] if prices else (0, 0, 0)
        sma = np.mean(prices[-period:])
        std = np.std(prices[-period:])
        upper = sma + (2 * std)
        lower = sma - (2 * std)
        return upper, sma, lower

    @staticmethod
    def analyze_coin(prices: List[float], volumes: List[float], current_price: float, high_24h: float, low_24h: float) -> AnalysisResult:
        reasons = []
        rsi = TechnicalAnalysis.calculate_rsi(prices)
        if rsi < 30:
            reasons.append("RSI Low (" + f"{rsi:.1f}" + ") - Oversold")
        elif rsi > 70:
            reasons.append("RSI High (" + f"{rsi:.1f}" + ") - Overbought")
        else:
            reasons.append("RSI Neutral (" + f"{rsi:.1f}" + ")")

        sma_20 = TechnicalAnalysis.calculate_sma(prices, 20)
        sma_50 = TechnicalAnalysis.calculate_sma(prices, 50)

        if current_price > sma_20 > sma_50:
            trend = "Bullish"
            reasons.append("Price above MAs (Positive)")
        elif current_price < sma_20 < sma_50:
            trend = "Bearish"
            reasons.append("Price below MAs (Negative)")
        else:
            trend = "Sideways"
            reasons.append("MAs crossing - unclear trend")

        upper, middle, lower = TechnicalAnalysis.calculate_bollinger_bands(prices)
        if current_price > upper:
            reasons.append("Price above Bollinger - might be overbought")
        elif current_price < lower:
            reasons.append("Price below Bollinger - potential opportunity")

        if len(volumes) >= 2:
            avg_volume = np.mean(volumes[-5:])
            current_volume = volumes[-1]
            if current_volume > avg_volume * 1.5:
                reasons.append("High volume - strong market interest")

        support = min(prices[-30:]) if len(prices) >= 30 else low_24h
        resistance = max(prices[-30:]) if len(prices) >= 30 else high_24h

        score = 50
        if rsi < 30: score += 15
        elif rsi > 70: score -= 15
        if trend == "Bullish": score += 20
        elif trend == "Bearish": score -= 20
        if current_price < lower: score += 10
        elif current_price > upper: score -= 10

        if score >= 80: signal = "STRONG BUY"
        elif score >= 65: signal = "BUY"
        elif score <= 20: signal = "STRONG SELL"
        elif score <= 35: signal = "SELL"
        else: signal = "NEUTRAL"

        confidence = abs(score - 50) * 2

        return AnalysisResult(
            signal=signal,
            confidence=min(confidence, 100),
            reasons=reasons,
            support=support,
            resistance=resistance,
            trend=trend
        )
