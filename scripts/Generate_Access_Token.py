from __future__ import annotations

import getpass
import os
from pathlib import Path
from typing import Dict, List, Optional

from dotenv import load_dotenv
from kiteconnect import KiteConnect
from kiteconnect.exceptions import KiteException


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = PROJECT_ROOT / ".env"


def _read_env(path: Path) -> Dict[str, str]:
    values: Dict[str, str] = {}
    if not path.exists():
        return values

    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def _update_env(path: Path, updates: Dict[str, str]) -> None:
    lines: List[str] = []
    seen = set()

    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if "=" not in line or line.lstrip().startswith("#"):
                lines.append(line)
                continue

            key = line.split("=", 1)[0].strip()
            if key in updates:
                lines.append(f"{key}={updates[key]}")
                seen.add(key)
            else:
                lines.append(line)

    for key, value in updates.items():
        if key not in seen:
            lines.append(f"{key}={value}")

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _prompt_secret() -> str:
    api_secret = getpass.getpass("API secret (hidden; press Enter after paste): ").strip()
    if api_secret:
        return api_secret
    print("No hidden input received. Using visible input fallback.")
    return input("API secret (visible): ").strip()


def _mask_value(value: str) -> str:
    if len(value) <= 4:
        return "*" * len(value)
    return f"{value[:2]}{'*' * (len(value) - 4)}{value[-2:]}"


def main() -> int:
    load_dotenv(ENV_PATH)
    env_values = _read_env(ENV_PATH)

    default_api_key: Optional[str] = env_values.get("ZERODHA_API_KEY") or os.getenv("ZERODHA_API_KEY")
    if default_api_key:
        print(f"Using API key from .env: {_mask_value(default_api_key)}")
        api_key = input("API key (press Enter to use .env value): ").strip() or default_api_key
    else:
        api_key = input("API key: ").strip()
    request_token = input("request_token from redirect URL: ").strip()
    api_secret = _prompt_secret()

    if not api_key or not request_token or not api_secret:
        print("API key, request_token, and API secret are all required.")
        return 1

    kite = KiteConnect(api_key=api_key)
    try:
        session = kite.generate_session(request_token, api_secret=api_secret)
        access_token = session["access_token"]
        kite.set_access_token(access_token)
        holdings = kite.holdings()
    except KiteException as exc:
        print(f"Zerodha token generation/validation failed: {exc}")
        print("Generate a fresh request_token and confirm the API secret belongs to the same app.")
        return 1

    _update_env(
        ENV_PATH,
        {
            "ZERODHA_API_KEY": api_key,
            "ZERODHA_ACCESS_TOKEN": access_token,
        },
    )
    print(f"Updated {ENV_PATH}")
    print(f"Validated access token with Zerodha holdings API. Holdings returned: {len(holdings)}")
    print("Now run: python src/analyzer.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
