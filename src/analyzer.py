from __future__ import annotations

import shutil
import subprocess
import sys
import time
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Dict, List
from urllib.error import URLError
from urllib.request import urlopen

import pandas as pd

from config_loader import load_config
from indicators import enrich_indicators, volatility
from insights import classify_signal, generate_insight, recommend_action
from market_data import fetch_price_history, latest_price, pct_change, to_yfinance_symbol
from portfolio_loader import load_holdings


def analyze_portfolio(config_path: str = "config/settings.yaml") -> pd.DataFrame:
    cfg = load_config(config_path)
    holdings = load_holdings(cfg)
    rows: List[Dict] = []

    for _, h in holdings.iterrows():
        symbol = h["tradingsymbol"]
        exchange = h.get("exchange", "NSE")
        yf_symbol = to_yfinance_symbol(symbol, exchange)
        try:
            hist = fetch_price_history(yf_symbol)
            hist = enrich_indicators(hist)
            current_price = latest_price(hist)
            qty = float(h["quantity"])
            avg_price = float(h["average_price"])
            invested = qty * avg_price
            current_value = qty * current_price
            pnl = current_value - invested
            pnl_pct = (pnl / invested * 100) if invested else 0
            last = hist.iloc[-1].to_dict()
            row = {
                "tradingsymbol": symbol,
                "exchange": exchange,
                "yf_symbol": yf_symbol,
                "quantity": qty,
                "average_price": round(avg_price, 2),
                "current_price": round(current_price, 2),
                "invested_value": round(invested, 2),
                "current_value": round(current_value, 2),
                "pnl": round(pnl, 2),
                "pnl_percent": round(pnl_pct, 2),
                "rsi_14": round(float(last.get("rsi_14")), 2) if pd.notna(last.get("rsi_14")) else None,
                "sma_20": round(float(last.get("sma_20")), 2) if pd.notna(last.get("sma_20")) else None,
                "sma_50": round(float(last.get("sma_50")), 2) if pd.notna(last.get("sma_50")) else None,
                "sma_200": round(float(last.get("sma_200")), 2) if pd.notna(last.get("sma_200")) else None,
                "macd": round(float(last.get("macd")), 2) if pd.notna(last.get("macd")) else None,
                "macd_signal": round(float(last.get("macd_signal")), 2) if pd.notna(last.get("macd_signal")) else None,
                "macd_hist": round(float(last.get("macd_hist")), 2) if pd.notna(last.get("macd_hist")) else None,
                "one_month_change_percent": pct_change(hist, 21),
                "three_month_change_percent": pct_change(hist, 63),
                "volatility_30d_percent": volatility(hist["Close"], 30),
                "status": "OK",
                "error": "",
            }
        except Exception as exc:
            row = {
                "tradingsymbol": symbol,
                "exchange": exchange,
                "yf_symbol": yf_symbol,
                "quantity": float(h["quantity"]),
                "average_price": float(h["average_price"]),
                "current_price": None,
                "invested_value": float(h["quantity"]) * float(h["average_price"]),
                "current_value": None,
                "pnl": None,
                "pnl_percent": None,
                "status": "ERROR",
                "error": str(exc),
            }
        rows.append(row)

    report = pd.DataFrame(rows)
    valid_current_total = report["current_value"].fillna(0).sum()
    if valid_current_total > 0:
        report["weight_percent"] = (report["current_value"].fillna(0) / valid_current_total * 100).round(2)
    else:
        report["weight_percent"] = 0

    report["signal"] = report.apply(lambda r: classify_signal(r.to_dict()) if r.get("status") == "OK" else "Data Error", axis=1)
    report["recommendation"] = report.apply(lambda r: recommend_action(r.to_dict()) if r.get("status") == "OK" else "Hold", axis=1)
    report["insight"] = report.apply(lambda r: generate_insight(r.to_dict(), cfg) if r.get("status") == "OK" else r.get("error", "Data error"), axis=1)
    return report


def save_report(report: pd.DataFrame, output_dir: str = "reports") -> Dict[str, str]:
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_path = Path(output_dir) / f"portfolio_insights_{stamp}.csv"
    xlsx_path = Path(output_dir) / f"portfolio_insights_{stamp}.xlsx"
    latest_csv = Path(output_dir) / "latest_report.csv"
    latest_xlsx = Path(output_dir) / "latest_report.xlsx"
    report.to_csv(csv_path, index=False)
    report.to_csv(latest_csv, index=False)
    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        report.to_excel(writer, sheet_name="Insights", index=False)
    with pd.ExcelWriter(latest_xlsx, engine="openpyxl") as writer:
        report.to_excel(writer, sheet_name="Insights", index=False)
    return {"csv": str(csv_path), "xlsx": str(xlsx_path), "latest_csv": str(latest_csv), "latest_xlsx": str(latest_xlsx)}


def _dashboard_url(port: int) -> str:
    return f"http://localhost:{port}"


def _is_dashboard_running(url: str) -> bool:
    try:
        with urlopen(url, timeout=2):
            return True
    except URLError:
        return False
    except OSError:
        return False


def _streamlit_command() -> List[str]:
    project_root = Path(__file__).resolve().parents[1]
    scripts_dir = "Scripts" if sys.platform.startswith("win") else "bin"
    executable_name = "streamlit.exe" if sys.platform.startswith("win") else "streamlit"
    venv_streamlit = project_root / "venv" / scripts_dir / executable_name
    if venv_streamlit.exists():
        return [str(venv_streamlit)]

    streamlit_path = shutil.which("streamlit")
    if streamlit_path:
        return [streamlit_path]

    return [sys.executable, "-m", "streamlit"]


def launch_dashboard(port: int = 8501, open_browser: bool = True) -> None:
    url = _dashboard_url(port)
    project_root = Path(__file__).resolve().parents[1]

    if not _is_dashboard_running(url):
        command = _streamlit_command() + [
            "run",
            "src/dashboard.py",
            "--server.port",
            str(port),
            "--server.headless",
            "true",
        ]
        subprocess.Popen(
            command,
            cwd=project_root,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=not sys.platform.startswith("win"),
        )
        for _ in range(10):
            if _is_dashboard_running(url):
                break
            time.sleep(1)

    if open_browser:
        webbrowser.open(url)
    print(f"Dashboard: {url}")


if __name__ == "__main__":
    try:
        cfg = load_config()
        df = analyze_portfolio()
        paths = save_report(df, cfg.get("output_dir", "reports"))
        print("Portfolio analysis completed.")
        print(df[["tradingsymbol", "quantity", "average_price", "current_price", "pnl_percent", "weight_percent", "signal", "recommendation"]].to_string(index=False))
        print("Reports generated:", paths)
        if cfg.get("open_dashboard_after_analysis", True):
            launch_dashboard(
                int(cfg.get("dashboard_port", 8501)),
                bool(cfg.get("open_browser", True)),
            )
    except EnvironmentError as exc:
        print(f"Configuration error: {exc}")
        raise SystemExit(1) from None
