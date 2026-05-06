from __future__ import annotations

from io import BytesIO
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from analyzer import analyze_portfolio, save_report
from config_loader import load_config
from insights import recommend_action


st.set_page_config(page_title="Portfolio Insights", layout="wide")

cfg = load_config()
output_dir = Path(cfg.get("output_dir", "reports"))
latest = output_dir / "latest_report.csv"


@st.cache_data(show_spinner=False)
def load_latest_report(path: Path) -> pd.DataFrame:
    return pd.read_csv(path)


def to_excel_bytes(df: pd.DataFrame) -> bytes:
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Insights", index=False)
    return output.getvalue()


def money(value: float) -> str:
    return f"INR {value:,.0f}"


def ensure_recommendation(df: pd.DataFrame) -> pd.DataFrame:
    if "recommendation" in df.columns:
        return df
    updated = df.copy()
    updated["recommendation"] = updated.apply(
        lambda r: recommend_action(r.to_dict()) if r.get("status") == "OK" else "Hold",
        axis=1,
    )
    return updated


st.markdown(
    """
    <style>
    .block-container {padding-top: 1.25rem;}
    div[data-testid="stMetric"] {
        border: 1px solid #e5e7eb;
        border-radius: 8px;
        padding: 14px 16px;
        background: #ffffff;
    }
    div[data-testid="stMetric"] label {color: #475569;}
    .insight-row {
        border: 1px solid #e5e7eb;
        border-left: 4px solid #64748b;
        border-radius: 8px;
        padding: 12px 14px;
        margin-bottom: 10px;
        background: #ffffff;
    }
    .insight-row strong {font-size: 1rem;}
    .muted {color: #64748b;}
    </style>
    """,
    unsafe_allow_html=True,
)

header_left, header_right = st.columns([0.7, 0.3])
with header_left:
    st.title("Portfolio Insights")
    st.caption("Live Zerodha holdings analysis with P&L, allocation, indicators, and rule-based signals.")
with header_right:
    run_analysis = st.button("Run fresh analysis", type="primary", use_container_width=True)

if run_analysis:
    with st.spinner("Analyzing holdings..."):
        report = analyze_portfolio()
        save_report(report, cfg.get("output_dir", "reports"))
        st.cache_data.clear()
        st.success("Analysis completed and saved under reports/.")
elif latest.exists():
    report = load_latest_report(latest)
else:
    st.info("No latest report found. Click 'Run fresh analysis'.")
    st.stop()

report = ensure_recommendation(report)

valid = report[report["status"] == "OK"].copy()
errors = report[report["status"] != "OK"].copy()

if valid.empty:
    st.error("No valid holdings rows found in the latest report.")
    if not errors.empty:
        st.dataframe(errors, use_container_width=True, hide_index=True)
    st.stop()

total_invested = valid["invested_value"].sum()
total_current = valid["current_value"].sum()
total_pnl = valid["pnl"].sum()
pnl_pct = (total_pnl / total_invested * 100) if total_invested else 0
best = valid.sort_values("pnl_percent", ascending=False).iloc[0]
worst = valid.sort_values("pnl_percent", ascending=True).iloc[0]

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Invested", money(total_invested))
col2.metric("Current", money(total_current))
col3.metric("Total P&L", money(total_pnl), f"{pnl_pct:.2f}%")
col4.metric("Best holding", best["tradingsymbol"], f"{best['pnl_percent']:.2f}%")
col5.metric("Worst holding", worst["tradingsymbol"], f"{worst['pnl_percent']:.2f}%")

st.divider()

filter_col1, filter_col2, filter_col3, filter_col4 = st.columns([0.25, 0.25, 0.25, 0.25])
with filter_col1:
    selected_recommendations = st.multiselect(
        "Recommendation",
        options=sorted(valid["recommendation"].dropna().unique()),
        default=sorted(valid["recommendation"].dropna().unique()),
    )
with filter_col2:
    selected_signals = st.multiselect(
        "Signal",
        options=sorted(valid["signal"].dropna().unique()),
        default=sorted(valid["signal"].dropna().unique()),
    )
with filter_col3:
    selected_exchanges = st.multiselect(
        "Exchange",
        options=sorted(valid["exchange"].dropna().unique()),
        default=sorted(valid["exchange"].dropna().unique()),
    )
with filter_col4:
    search = st.text_input("Symbol search", placeholder="INFY, TCS, RELIANCE")

filtered = valid[
    valid["recommendation"].isin(selected_recommendations)
    & valid["signal"].isin(selected_signals)
    & valid["exchange"].isin(selected_exchanges)
].copy()
if search:
    filtered = filtered[filtered["tradingsymbol"].str.contains(search.strip(), case=False, na=False)]

tab_overview, tab_insights, tab_table = st.tabs(["Overview", "Insights", "Table"])

with tab_overview:
    chart_col1, chart_col2 = st.columns([0.5, 0.5])
    with chart_col1:
        allocation = filtered.sort_values("current_value", ascending=False).head(15)
        fig = px.pie(
            allocation,
            names="tradingsymbol",
            values="current_value",
            hole=0.45,
            title="Allocation by Current Value",
        )
        fig.update_traces(textposition="inside", textinfo="percent+label")
        st.plotly_chart(fig, use_container_width=True)

    with chart_col2:
        recommendation_counts = filtered["recommendation"].value_counts().reset_index()
        recommendation_counts.columns = ["recommendation", "count"]
        fig = px.bar(
            recommendation_counts,
            x="recommendation",
            y="count",
            color="recommendation",
            color_discrete_map={"Buy": "#16a34a", "Hold": "#64748b", "Sell": "#dc2626"},
            title="Recommendation Mix",
        )
        fig.update_layout(xaxis_title="", yaxis_title="Holdings")
        st.plotly_chart(fig, use_container_width=True)

    pnl_chart = filtered.sort_values("pnl", ascending=True)
    pnl_height = min(1200, max(480, 28 * len(pnl_chart) + 140))
    fig = px.bar(
        pnl_chart,
        x="pnl",
        y="tradingsymbol",
        orientation="h",
        color="pnl",
        color_continuous_scale=["#dc2626", "#f8fafc", "#16a34a"],
        title="P&L by Holding",
        hover_data=["pnl_percent", "current_value", "weight_percent"],
        height=pnl_height,
    )
    fig.update_layout(
        coloraxis_showscale=False,
        margin=dict(l=170, r=30, t=70, b=60),
        xaxis_title="P&L",
        yaxis_title="",
    )
    fig.update_yaxes(automargin=True, tickfont=dict(size=12))
    st.plotly_chart(fig, use_container_width=True)

    top_weights = filtered.sort_values("weight_percent", ascending=False).head(15)
    fig = px.bar(
        top_weights,
        x="tradingsymbol",
        y="weight_percent",
        title="Top Portfolio Weights",
        hover_data=["current_value", "pnl_percent"],
    )
    fig.update_layout(xaxis_title="", yaxis_title="Weight %", margin=dict(l=50, r=20, t=70, b=90))
    fig.update_xaxes(automargin=True, tickangle=-35)
    st.plotly_chart(fig, use_container_width=True)

with tab_insights:
    insight_rows = filtered.sort_values(["recommendation", "weight_percent"], ascending=[True, False])
    st.caption(f"Showing {len(insight_rows)} holdings after filters.")
    for _, row in insight_rows.iterrows():
        st.markdown(
            f"""
            <div class="insight-row">
                <strong>{row['tradingsymbol']}</strong>
                <span class="muted"> | {row['exchange']} | {row['recommendation']} | {row['signal']} | Weight {row['weight_percent']:.2f}% | P&L {row['pnl_percent']:.2f}%</span>
                <br>{row['insight']}
            </div>
            """,
            unsafe_allow_html=True,
        )

with tab_table:
    table_cols = [
        "tradingsymbol",
        "exchange",
        "quantity",
        "average_price",
        "current_price",
        "invested_value",
        "current_value",
        "pnl",
        "pnl_percent",
        "weight_percent",
        "rsi_14",
        "one_month_change_percent",
        "three_month_change_percent",
        "recommendation",
        "signal",
        "insight",
    ]
    visible_cols = [col for col in table_cols if col in filtered.columns]
    st.dataframe(
        filtered[visible_cols].sort_values("current_value", ascending=False),
        use_container_width=True,
        hide_index=True,
        column_config={
            "tradingsymbol": st.column_config.TextColumn("Symbol", width="small"),
            "recommendation": st.column_config.TextColumn("Recommendation", width="small"),
            "pnl_percent": st.column_config.NumberColumn("P&L %", format="%.2f"),
            "weight_percent": st.column_config.NumberColumn("Weight %", format="%.2f"),
            "insight": st.column_config.TextColumn("Insight", width="large"),
        },
    )

    dl_col1, dl_col2 = st.columns(2)
    with dl_col1:
        st.download_button(
            "Download filtered CSV",
            filtered[visible_cols].to_csv(index=False).encode("utf-8"),
            "portfolio_insights_filtered.csv",
            "text/csv",
            use_container_width=True,
        )
    with dl_col2:
        st.download_button(
            "Download filtered Excel",
            to_excel_bytes(filtered[visible_cols]),
            "portfolio_insights_filtered.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

if not errors.empty:
    with st.expander(f"Rows with data errors ({len(errors)})"):
        st.dataframe(errors, use_container_width=True, hide_index=True)
