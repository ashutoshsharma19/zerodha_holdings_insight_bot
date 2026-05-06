from __future__ import annotations

import os
from pathlib import Path
from typing import Dict

import pandas as pd
from dotenv import load_dotenv

load_dotenv()

HOLDINGS_FILE_HINTS = ("holding", "holdings")


CSV_COLUMN_ALIASES = {
    "instrument": "tradingsymbol",
    "tradingsymbol": "tradingsymbol",
    "trading symbol": "tradingsymbol",
    "symbol": "tradingsymbol",
    "exchange": "exchange",
    "qty.": "quantity",
    "qty": "quantity",
    "quantity": "quantity",
    "avg. cost": "average_price",
    "avg cost": "average_price",
    "average price": "average_price",
    "average_price": "average_price",
}


def _canonical_column_name(column: str) -> str:
    cleaned = str(column).strip().lower()
    return CSV_COLUMN_ALIASES.get(cleaned, str(column).strip())


def _prepare_csv_holdings(df: pd.DataFrame, default_exchange: str = "NSE") -> pd.DataFrame:
    out = df.rename(columns={column: _canonical_column_name(column) for column in df.columns})
    out = out.loc[:, [column for column in out.columns if column]]
    if "exchange" not in out.columns:
        out["exchange"] = default_exchange
    return out


def _normalise_holdings(df: pd.DataFrame) -> pd.DataFrame:
    required = {"tradingsymbol", "exchange", "quantity", "average_price"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required holdings columns: {sorted(missing)}")

    out = df.copy()
    out["tradingsymbol"] = out["tradingsymbol"].astype(str).str.strip().str.upper()
    out["exchange"] = out["exchange"].astype(str).str.strip().str.upper()
    out["quantity"] = pd.to_numeric(out["quantity"], errors="coerce").fillna(0)
    out["average_price"] = pd.to_numeric(out["average_price"], errors="coerce").fillna(0)
    out = out[out["quantity"] > 0].reset_index(drop=True)
    return out[["tradingsymbol", "exchange", "quantity", "average_price"]]


def _resolve_csv_path(csv_path: str) -> Path:
    path = Path(csv_path).expanduser()
    if path.is_file():
        return path

    if path.is_dir():
        csv_files = [file for file in path.glob("*.csv") if file.is_file()]
        if not csv_files:
            raise FileNotFoundError(f"No CSV files found in directory: {csv_path}")

        hinted = [
            file
            for file in csv_files
            if any(hint in file.name.lower() for hint in HOLDINGS_FILE_HINTS)
        ]
        candidates = hinted or csv_files
        return max(candidates, key=lambda file: file.stat().st_mtime)

    raise FileNotFoundError(f"CSV holdings file or directory not found: {csv_path}")


def load_holdings_from_csv(csv_path: str, default_exchange: str = "NSE") -> pd.DataFrame:
    path = _resolve_csv_path(csv_path)
    raw = pd.read_csv(path)
    return _normalise_holdings(_prepare_csv_holdings(raw, default_exchange))


def load_holdings_from_zerodha() -> pd.DataFrame:
    """Fetch holdings from Zerodha Kite Connect.

    Requires ZERODHA_API_KEY and ZERODHA_ACCESS_TOKEN in .env.
    Access token is generated after Zerodha login flow and is valid for the trading day.
    """
    try:
        from kiteconnect import KiteConnect
        from kiteconnect.exceptions import TokenException
    except ImportError as exc:
        raise ImportError("Install kiteconnect or use CSV mode.") from exc

    api_key = (os.getenv("ZERODHA_API_KEY") or "").strip()
    access_token = (os.getenv("ZERODHA_ACCESS_TOKEN") or "").strip()
    if not api_key or not access_token:
        raise EnvironmentError("ZERODHA_API_KEY and ZERODHA_ACCESS_TOKEN are required in .env")

    kite = KiteConnect(api_key=api_key)
    kite.set_access_token(access_token)
    try:
        holdings = kite.holdings()
    except TokenException as exc:
        raise EnvironmentError(
            "Zerodha rejected the configured API credentials. "
            "Regenerate ZERODHA_ACCESS_TOKEN for the current trading session and ensure it belongs to "
            "the same ZERODHA_API_KEY, or set portfolio_source: csv in config/settings.yaml for offline analysis."
        ) from exc
    rows = []
    for item in holdings:
        rows.append({
            "tradingsymbol": item.get("tradingsymbol"),
            "exchange": item.get("exchange", "NSE"),
            "quantity": item.get("quantity", 0),
            "average_price": item.get("average_price", 0),
        })
    return _normalise_holdings(pd.DataFrame(rows))


def load_holdings(config: Dict) -> pd.DataFrame:
    source = str(config.get("portfolio_source", "csv")).lower()
    if source == "zerodha":
        return load_holdings_from_zerodha()
    return load_holdings_from_csv(
        config.get("csv_holdings_path", "sample_data/sample_holdings.csv"),
        config.get("csv_default_exchange", "NSE"),
    )
