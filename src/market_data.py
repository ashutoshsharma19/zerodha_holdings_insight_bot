from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd
import yfinance as yf


def to_yfinance_symbol(tradingsymbol: str, exchange: str = "NSE") -> str:
    exchange = exchange.upper().strip()
    symbol = tradingsymbol.upper().strip()
    if exchange == "NSE" and not symbol.endswith(".NS"):
        return f"{symbol}.NS"
    if exchange == "BSE" and not symbol.endswith(".BO"):
        return f"{symbol}.BO"
    return symbol


def fetch_price_history(yf_symbol: str, period: str = "1y", interval: str = "1d") -> pd.DataFrame:
    df = yf.download(yf_symbol, period=period, interval=interval, progress=False, auto_adjust=True)
    if df.empty:
        raise ValueError(f"No market data returned for {yf_symbol}")
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [c[0] for c in df.columns]
    df = df.reset_index()
    return df


def latest_price(history: pd.DataFrame) -> float:
    return float(history["Close"].dropna().iloc[-1])


def pct_change(history: pd.DataFrame, days: int) -> Optional[float]:
    close = history["Close"].dropna()
    if len(close) <= days:
        return None
    return round(((close.iloc[-1] / close.iloc[-days - 1]) - 1) * 100, 2)
