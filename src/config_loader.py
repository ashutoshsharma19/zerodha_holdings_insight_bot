from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict

try:
    import yaml
except ImportError:  # keep bot usable even if pyyaml is not installed
    yaml = None


def load_config(config_path: str = "config/settings.yaml") -> Dict[str, Any]:
    path = Path(config_path)
    defaults: Dict[str, Any] = {
        "portfolio_source": "csv",
        "csv_holdings_path": "sample_data/sample_holdings.csv",
        "output_dir": "reports",
        "benchmark_symbol": "^NSEI",
        "risk_free_rate": 0.06,
        "currency": "INR",
        "min_profit_percent_strong": 15,
        "min_loss_percent_alert": -10,
        "rsi_overbought": 70,
        "rsi_oversold": 30,
        "volume_spike_multiplier": 1.5,
        "schedule_time": os.getenv("SCHEDULE_TIME", "09:30"),
        "timezone": os.getenv("TIMEZONE", "Asia/Kolkata"),
    }

    if path.exists() and yaml:
        with path.open("r", encoding="utf-8") as f:
            loaded = yaml.safe_load(f) or {}
            defaults.update(loaded)
    return defaults
