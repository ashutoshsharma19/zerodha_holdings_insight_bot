# Zerodha Holdings Insight Bot

A Python-based bot that assesses your Zerodha equity holdings and generates stock-wise insights using:

- Current market price
- Invested value and current value
- Profit / loss amount and percentage
- Portfolio allocation weight
- RSI indicator
- 20-day, 50-day, and 200-day moving averages
- MACD momentum
- 1-month and 3-month price movement
- 30-day annualized volatility
- Rule-based insight for each holding
- Signal classification: `Positive Watch`, `Neutral Monitor`, `Risk Review`, or `Data Error`

The bot can be run:

1. Manually whenever required
2. Through a Streamlit dashboard
3. Through a daily scheduler
4. With CSV input or direct Zerodha Kite Connect input

> Disclaimer: This bot is for educational and analytical use only. It does not provide financial advice, buy/sell recommendations, or guaranteed trading signals. Always verify data and consult a qualified financial advisor before making investment decisions.

---

## 1. Project Structure

```text
zerodha_holdings_insight_bot/
│
├── config/
│   └── settings.yaml
│
├── sample_data/
│   └── sample_holdings.csv
│
├── src/
│   ├── analyzer.py
│   ├── config_loader.py
│   ├── dashboard.py
│   ├── indicators.py
│   ├── insights.py
│   ├── market_data.py
│   ├── portfolio_loader.py
│   └── scheduler.py
│
├── scripts/
│   ├── run_bot.sh
│   ├── run_dashboard.sh
│   └── run_scheduler.sh
│
├── reports/
├── logs/
├── requirements.txt
├── .env.example
└── README.md
```

---

## 2. Prerequisites

Install Python 3.10 or above.

Check Python version:

```bash
python --version
```

or:

```bash
python3 --version
```

---

## 3. Setup Steps

### Step 1: Extract the ZIP

Extract the downloaded ZIP file.

```bash
unzip zerodha_holdings_insight_bot.zip
cd zerodha_holdings_insight_bot
```

### Step 2: Create a virtual environment

#### Windows

```bash
python -m venv venv
venv\Scripts\activate
```

#### macOS / Linux

```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Create environment file

Copy `.env.example` to `.env`.

#### Windows

```bash
copy .env.example .env
```

#### macOS / Linux

```bash
cp .env.example .env
```

---

## 4. Input Option 1: Run Using CSV Holdings

This is the simplest option.

Open:

```text
sample_data/sample_holdings.csv
```

You can use either the simple project format or the raw Kite holdings export format.

### Simple CSV format

```csv
tradingsymbol,exchange,quantity,average_price
INFY,NSE,10,1400
HDFCBANK,NSE,8,1450
TCS,NSE,5,3500
RELIANCE,NSE,4,2600
```

Required columns:

| Column | Meaning |
|---|---|
| `tradingsymbol` | NSE/BSE trading symbol, for example `INFY`, `TCS`, `RELIANCE` |
| `exchange` | `NSE` or `BSE` |
| `quantity` | Number of shares held |
| `average_price` | Your average buy price |

### Kite holdings export format

You can also download holdings directly from Kite and use that CSV without manually editing the columns.

Kite exports columns like:

```csv
Instrument,Qty.,Avg. cost,LTP,Invested,Cur. val,P&L,Net chg.,Day chg.
AFFLE,38,757.29,1434.3,28777,54503.4,25726.4,89.4,1.32
```

The bot maps:

| Kite export column | Bot field |
|---|---|
| `Instrument` | `tradingsymbol` |
| `Qty.` | `quantity` |
| `Avg. cost` | `average_price` |

Kite exports may not include an exchange column, so the bot uses `csv_default_exchange` from `config/settings.yaml`. Keep it as `NSE` unless your CSV contains BSE-only symbols.

In `config/settings.yaml`, keep:

```yaml
portfolio_source: csv
csv_holdings_path: sample_data/sample_holdings.csv
csv_default_exchange: NSE
```

To use your exported Kite file, set `csv_holdings_path` to that file path. On Windows, quote paths that contain spaces:

```yaml
portfolio_source: csv
csv_holdings_path: "C:/Users/hp/OneDrive/Desktop/holdings (9).csv"
csv_default_exchange: NSE
```

You can also point `csv_holdings_path` to a folder instead of a specific file. In that case, the bot automatically loads the newest `.csv` file in that folder, preferring files with `holding` or `holdings` in the file name. This keeps the workflow independent of names like `holdings.csv`, `holdings (1).csv`, or `holdings (9).csv`.

```yaml
portfolio_source: csv
csv_holdings_path: "C:/Users/hp/OneDrive/Desktop"
csv_default_exchange: NSE
```

---

## 5. Input Option 2: Run Using Zerodha Kite Connect

Use this only if you have Zerodha Kite Connect API access.

In `config/settings.yaml`, change:

```yaml
portfolio_source: zerodha
```

In `.env`, add:

```env
ZERODHA_API_KEY=your_api_key
ZERODHA_ACCESS_TOKEN=your_access_token
```

### Generate `ZERODHA_ACCESS_TOKEN`

To generate `ZERODHA_ACCESS_TOKEN`, you need three things:

- `ZERODHA_API_KEY` from the Kite Connect app page.
- API secret from **Show API secret** on the Kite Connect app page.
- `request_token` from the Kite login redirect URL.

Steps:

1. Open this URL with your real API key:

```text
https://kite.zerodha.com/connect/login?v=3&api_key=YOUR_API_KEY
```

2. Login to Zerodha.

3. After login, Zerodha redirects you to your redirect URL. The page may show `127.0.0.1 refused to connect` if no local server is running. That is okay. Copy the value after `request_token=` from the browser URL.

Example:

```text
http://your-redirect-url/?request_token=abc123xyz&action=login&status=success
```

Copy only:

```text
abc123xyz
```

4. Recommended: run the helper script from the project root:

```powershell
python scripts/Generate_Access_Token.py
```

The script prompts for API key, `request_token`, and API secret. It then generates the access token, validates it with Zerodha, and updates `.env` automatically.

5. Alternative PowerShell one-liner:

```powershell
python -c "from kiteconnect import KiteConnect; import getpass; api_key=input('API key: ').strip(); request_token=input('request_token: ').strip(); api_secret=getpass.getpass('API secret: ').strip(); kite=KiteConnect(api_key=api_key); print(kite.generate_session(request_token, api_secret)['access_token'])"
```

Paste the printed token into `.env`:

```env
ZERODHA_ACCESS_TOKEN=generated_access_token_here
```

Important notes:

- Zerodha access token is generally valid only for the current trading session/day.
- You may need to regenerate the access token as per Zerodha Kite Connect login flow.
- The `request_token` expires quickly, so generate the access token immediately after login.
- Do not share your API secret or access token.
- If token generation is not automated, CSV mode is easier and more stable for personal analysis.

---

## 6. Run the Bot Manually

From the project root folder:

```bash
python src/analyzer.py
```

or on macOS/Linux:

```bash
./scripts/run_bot.sh
```

The bot will:

1. Load holdings
2. Fetch market data
3. Calculate indicators
4. Generate insights
5. Save reports in the `reports/` folder
6. Open the Streamlit dashboard automatically, if enabled

Generated files:

```text
reports/latest_report.csv
reports/latest_report.xlsx
reports/portfolio_insights_YYYYMMDD_HHMMSS.csv
reports/portfolio_insights_YYYYMMDD_HHMMSS.xlsx
```

By default, `python src/analyzer.py` starts the dashboard and opens:

```text
http://localhost:8501
```

To disable auto-opening for scheduled/background runs, set this in `config/settings.yaml`:

```yaml
open_dashboard_after_analysis: false
```

---

## 7. Run the Dashboard

Start dashboard:

```bash
streamlit run src/dashboard.py
```

or on macOS/Linux:

```bash
./scripts/run_dashboard.sh
```

Then open the local browser URL shown by Streamlit, usually:

```text
http://localhost:8501
```

Dashboard features:

- Run fresh analysis button
- Portfolio invested value
- Current value
- Total P&L
- Portfolio P&L percentage
- Stock-wise insight table
- Allocation pie chart
- P&L bar chart

---

## 8. Run the Scheduler

The scheduler runs the bot daily at the time configured in `config/settings.yaml`.

Default:

```yaml
schedule_time: "09:30"
timezone: "Asia/Kolkata"
```

Start scheduler:

```bash
python src/scheduler.py
```

or on macOS/Linux:

```bash
./scripts/run_scheduler.sh
```

The terminal will show:

```text
Scheduler started. Bot will run daily at 09:30 Asia/Kolkata.
Press Ctrl+C to stop.
```

Scheduler logs are written to:

```text
logs/scheduler.log
```

To stop scheduler:

```bash
Ctrl + C
```

---

## 9. How to Schedule Permanently

### Option A: Windows Task Scheduler

1. Open **Task Scheduler**.
2. Click **Create Basic Task**.
3. Name it: `Zerodha Holdings Insight Bot`.
4. Choose **Daily**.
5. Select the time, for example `09:30 AM`.
6. Choose **Start a Program**.
7. Program/script:

```text
<project_path>\venv\Scripts\python.exe
```

8. Add arguments:

```text
src\analyzer.py
```

9. Start in:

```text
<project_path>
```

10. Save the task.

Example:

```text
Program/script: C:\Users\Ashutosh\zerodha_holdings_insight_bot\venv\Scripts\python.exe
Arguments: src\analyzer.py
Start in: C:\Users\Ashutosh\zerodha_holdings_insight_bot
```

### Option B: Linux/macOS Cron

Open crontab:

```bash
crontab -e
```

Add this line to run every trading day at 9:30 AM:

```bash
30 9 * * 1-5 cd /path/to/zerodha_holdings_insight_bot && /path/to/zerodha_holdings_insight_bot/venv/bin/python src/analyzer.py >> logs/cron.log 2>&1
```

Save and exit.

### Option C: Keep Python Scheduler Running

Run:

```bash
python src/scheduler.py
```

This is good for local testing, but for production usage, Windows Task Scheduler or cron is more reliable.

---

## 10. Configuration Details

File:

```text
config/settings.yaml
```

Example:

```yaml
portfolio_source: csv
csv_holdings_path: sample_data/sample_holdings.csv
csv_default_exchange: NSE
output_dir: reports
open_dashboard_after_analysis: true
open_browser: true
dashboard_port: 8501
benchmark_symbol: ^NSEI
risk_free_rate: 0.06
currency: INR

min_profit_percent_strong: 15
min_loss_percent_alert: -10
rsi_overbought: 70
rsi_oversold: 30
volume_spike_multiplier: 1.5

schedule_time: "09:30"
timezone: "Asia/Kolkata"
```

Important fields:

| Field | Meaning |
|---|---|
| `portfolio_source` | `csv` or `zerodha` |
| `csv_holdings_path` | CSV file path if using CSV mode |
| `csv_default_exchange` | Exchange to use when CSV does not include an exchange column, for example Kite export |
| `output_dir` | Folder where reports are generated |
| `open_dashboard_after_analysis` | Start dashboard after `python src/analyzer.py` completes |
| `open_browser` | Open the dashboard URL in the default browser |
| `dashboard_port` | Local Streamlit dashboard port |
| `min_profit_percent_strong` | Profit percentage threshold for strong profit insight |
| `min_loss_percent_alert` | Loss percentage threshold for risk review insight |
| `rsi_overbought` | RSI threshold for overbought condition |
| `rsi_oversold` | RSI threshold for oversold condition |
| `schedule_time` | Daily run time for scheduler |
| `timezone` | Scheduler timezone |

---

## 11. Output Columns Explained

| Column | Meaning |
|---|---|
| `tradingsymbol` | Stock symbol |
| `exchange` | NSE/BSE |
| `quantity` | Holding quantity |
| `average_price` | Your average buy price |
| `current_price` | Latest fetched market price |
| `invested_value` | Quantity × average price |
| `current_value` | Quantity × current price |
| `pnl` | Current value - invested value |
| `pnl_percent` | P&L percentage |
| `weight_percent` | Stock allocation in portfolio |
| `rsi_14` | 14-day RSI |
| `sma_20` | 20-day simple moving average |
| `sma_50` | 50-day simple moving average |
| `sma_200` | 200-day simple moving average |
| `macd` | MACD line |
| `macd_signal` | MACD signal line |
| `macd_hist` | MACD histogram |
| `one_month_change_percent` | Approx. 21 trading-day return |
| `three_month_change_percent` | Approx. 63 trading-day return |
| `volatility_30d_percent` | 30-day annualized volatility |
| `signal` | Bot classification |
| `insight` | Human-readable stock-wise insight |

---

## 12. Signal Logic

The bot calculates a score based on:

- Positive P&L
- Current price above 50-DMA
- 50-DMA above 200-DMA
- RSI between 40 and 65
- Positive MACD histogram

Classification:

| Score | Signal |
|---|---|
| 4 to 5 | `Positive Watch` |
| 2 to 3 | `Neutral Monitor` |
| 0 to 1 | `Risk Review` |

This is a rule-based classification, not investment advice.

---

## 13. Common Issues and Fixes

### Issue: No market data returned

Possible reasons:

- Wrong symbol
- Wrong exchange
- yfinance temporary issue
- Stock recently listed or delisted

Fix:

- For NSE, use symbols like `INFY`, `TCS`, `RELIANCE`.
- Do not manually add `.NS` in the CSV. The bot adds it automatically.

### Issue: Zerodha token error

Fix:

- Regenerate Zerodha access token.
- Update `.env`.
- Restart bot.

### Issue: Streamlit command not found

Fix:

```bash
pip install -r requirements.txt
```

### Issue: Scheduler not running

Fix:

- Confirm virtual environment is activated.
- Confirm `config/settings.yaml` has valid `schedule_time`.
- Check `logs/scheduler.log`.

---

## 14. Suggested Production Enhancements

For a more production-grade version, you can add:

- Email report delivery
- Telegram/WhatsApp alerts
- Sector-wise exposure analysis
- Fundamental ratios using another data provider
- Stop-loss and target tracking
- Watchlist mode
- Portfolio risk score
- Benchmark comparison with Nifty 50
- Docker deployment
- Cloud deployment on AWS/GCP/Azure
- Database storage for historical portfolio snapshots

---

## 15. Recommended Usage Flow

For personal usage, the best flow is:

1. Export or maintain holdings in CSV.
2. Run the bot manually after market close or before review.
3. Open dashboard for quick analysis.
4. Use scheduler only when your input data is regularly updated.
5. Treat generated insights as decision-support, not final investment advice.
