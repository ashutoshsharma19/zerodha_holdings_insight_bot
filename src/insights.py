from __future__ import annotations

from typing import Dict, List

import pandas as pd


def generate_insight(row: Dict, cfg: Dict) -> str:
    points: List[str] = []

    pnl_pct = row.get("pnl_percent")
    if pnl_pct is not None:
        if pnl_pct >= cfg.get("min_profit_percent_strong", 15):
            points.append("Holding is in strong profit; consider partial profit booking only if allocation is overweight or fundamentals weaken.")
        elif pnl_pct <= cfg.get("min_loss_percent_alert", -10):
            points.append("Position is in notable loss; review thesis, stop-loss discipline, and averaging risk before adding more.")
        else:
            points.append("PnL is within moderate range; monitor trend, valuation comfort, and portfolio weight.")

    rsi = row.get("rsi_14")
    if pd.notna(rsi):
        if rsi >= cfg.get("rsi_overbought", 70):
            points.append("RSI indicates overbought momentum; avoid fresh aggressive entry without confirmation.")
        elif rsi <= cfg.get("rsi_oversold", 30):
            points.append("RSI indicates oversold conditions; watch for reversal confirmation before action.")

    price = row.get("current_price")
    sma_50 = row.get("sma_50")
    sma_200 = row.get("sma_200")
    if pd.notna(price) and pd.notna(sma_50) and pd.notna(sma_200):
        if price > sma_50 > sma_200:
            points.append("Trend structure is bullish: price above 50-DMA and 50-DMA above 200-DMA.")
        elif price < sma_50 < sma_200:
            points.append("Trend structure is weak: price below 50-DMA and 50-DMA below 200-DMA.")
        else:
            points.append("Trend is mixed; wait for clearer moving-average alignment.")

    macd_hist = row.get("macd_hist")
    if pd.notna(macd_hist):
        points.append("MACD momentum is positive." if macd_hist > 0 else "MACD momentum is negative.")

    if row.get("weight_percent", 0) > 25:
        points.append("Portfolio concentration is high in this stock; review diversification risk.")

    return " ".join(points)


def classify_signal(row: Dict) -> str:
    score = 0
    if row.get("pnl_percent", 0) > 0:
        score += 1
    if pd.notna(row.get("current_price")) and pd.notna(row.get("sma_50")) and row["current_price"] > row["sma_50"]:
        score += 1
    if pd.notna(row.get("sma_50")) and pd.notna(row.get("sma_200")) and row["sma_50"] > row["sma_200"]:
        score += 1
    if pd.notna(row.get("rsi_14")) and 40 <= row["rsi_14"] <= 65:
        score += 1
    if pd.notna(row.get("macd_hist")) and row["macd_hist"] > 0:
        score += 1

    if score >= 4:
        return "Positive Watch"
    if score <= 1:
        return "Risk Review"
    return "Neutral Monitor"


def recommend_action(row: Dict) -> str:
    """Return a simple Buy/Hold/Sell recommendation from technical and portfolio signals."""
    score = 0

    pnl_pct = row.get("pnl_percent", 0) or 0
    weight_pct = row.get("weight_percent", 0) or 0
    rsi = row.get("rsi_14")
    price = row.get("current_price")
    sma_50 = row.get("sma_50")
    sma_200 = row.get("sma_200")
    macd_hist = row.get("macd_hist")
    one_month = row.get("one_month_change_percent")
    three_month = row.get("three_month_change_percent")

    if pd.notna(price) and pd.notna(sma_50):
        score += 2 if price > sma_50 else -2
    if pd.notna(sma_50) and pd.notna(sma_200):
        score += 2 if sma_50 > sma_200 else -2
    if pd.notna(macd_hist):
        score += 1 if macd_hist > 0 else -1
    if pd.notna(rsi):
        if 45 <= rsi <= 65:
            score += 1
        elif rsi >= 75:
            score -= 2
        elif rsi <= 30:
            score -= 1
    if pd.notna(one_month):
        score += 1 if one_month > 0 else -1
    if pd.notna(three_month):
        score += 1 if three_month > 0 else -1

    if pnl_pct <= -15:
        score -= 2
    elif pnl_pct >= 40 and (pd.isna(macd_hist) or macd_hist <= 0):
        score -= 1

    if weight_pct >= 10 and pnl_pct > 20:
        score -= 1
    if weight_pct >= 20:
        score -= 2

    if score >= 4:
        return "Buy"
    if score <= -3:
        return "Sell"
    return "Hold"
