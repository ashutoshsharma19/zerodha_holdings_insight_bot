from __future__ import annotations

import numpy as np
import pandas as pd


def sma(series: pd.Series, window: int) -> pd.Series:
    return series.rolling(window=window, min_periods=window).mean()


def ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=span, adjust=False).mean()


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(period, min_periods=period).mean()
    avg_loss = loss.rolling(period, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def macd(close: pd.Series) -> pd.DataFrame:
    macd_line = ema(close, 12) - ema(close, 26)
    signal = ema(macd_line, 9)
    hist = macd_line - signal
    return pd.DataFrame({"macd": macd_line, "macd_signal": signal, "macd_hist": hist})


def volatility(close: pd.Series, days: int = 30) -> float:
    returns = close.pct_change().dropna()
    if len(returns) < days:
        return float("nan")
    return round(float(returns.tail(days).std() * (252 ** 0.5) * 100), 2)


def enrich_indicators(history: pd.DataFrame) -> pd.DataFrame:
    df = history.copy()
    df["sma_20"] = sma(df["Close"], 20)
    df["sma_50"] = sma(df["Close"], 50)
    df["sma_200"] = sma(df["Close"], 200)
    df["rsi_14"] = rsi(df["Close"], 14)
    macd_df = macd(df["Close"])
    return pd.concat([df, macd_df], axis=1)
