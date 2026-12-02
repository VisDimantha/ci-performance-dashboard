import os
import requests
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Cultural Infusion | Performance Dashboard", page_icon="📊", layout="wide")

# Values are read from Streamlit secrets in deployment, or environment variables locally.
API_URL = st.secrets.get("APPS_SCRIPT_URL", os.getenv("APPS_SCRIPT_URL", ""))
API_KEY = st.secrets.get("DASHBOARD_API_KEY", os.getenv("DASHBOARD_API_KEY", ""))

st.title("Cultural Infusion Performance Dashboard")
st.caption("Live dashboard powered by the existing Dashboard_Calc sheet")

if not API_URL or not API_KEY:
    st.info("Connection setup required. Follow the README to add your Apps Script URL and API key.")
    st.stop()

@st.cache_data(ttl=300, show_spinner="Loading calculated dashboard data…")
def load_dashboard(url: str, key: str):
    response = requests.get(url, params={"key": key}, timeout=30)
    response.raise_for_status()
    data = response.json()
    if not data.get("ok"):
        raise RuntimeError(data.get("error", "Unknown Apps Script error"))
    return data

try:
    data = load_dashboard(API_URL, API_KEY)
except Exception as exc:
    st.error(f"Could not load dashboard data: {exc}")
    st.stop()

st.caption(f"Source: {data.get('spreadsheet', 'Google Sheets')} · Last API refresh: {data.get('refreshedAt', 'N/A')}")


def rows_to_df(rows, columns):
    if not rows or len(rows) < 2:
        return pd.DataFrame(columns=columns)
    return pd.DataFrame(rows[1:], columns=columns)

# These sections mirror the exact ranges in Dashboard_Calc.
funnel_summary = rows_to_df(data["funnelSummary"], ["Stage", "Candidates", "Conversion"])
kpis = rows_to_df(data["executiveKpis"], ["Metric", "Current", "Target", "Achievement"])
funnel = rows_to_df(data["funnelChart"], ["Stage", "Applicants"])
team = rows_to_df(data["teamPerformance"], ["Lead Manager", "Assigned Leads", "Applications", "Conversion Rate"])
sources = rows_to_df(data["sourceAnalysis"][1:], ["Source", "Candidates", "Share", "Cumulative Share"])

for frame in (funnel_summary, kpis, funnel, team, sources):
    if not frame.empty:
        for col in frame.columns[1:]:
            frame[col] = pd.to_numeric(frame[col], errors="coerce")

# Executive KPIs are sourced directly from A11:D18; no recalculation of targets.
kpi_lookup = {str(row["Metric"]): row for _, row in kpis.iterrows()} if not kpis.empty else {}

def metric_value(name, default=0):
    value = kpi_lookup.get(name, {}).get("Current", default)
    return default if pd.isna(value) else value


def money(value):
    return f"AUD {value:,.0f}"

st.subheader("Executive overview")
metric_names = [
    ("Total Applications", "Applications", "number"),
    ("Total Paid Enrollees", "Paid enrollees", "number"),
    ("Confirmed Revenue (AUD)", "Confirmed revenue", "money"),
    ("End-to-End Win Rate", "End-to-end win rate", "percent"),
    ("Offer Acceptance Rate", "Offer acceptance rate", "percent"),
    ("Offers Awaiting Response", "Offers awaiting response", "number"),
    ("Avg Revenue Per Enrollee", "Average revenue per enrollee", "money"),
]
cols = st.columns(4)
for idx, (key, label, fmt) in enumerate(metric_names):
    val = metric_value(key)
    if fmt == "money":
        display = money(val)
    elif fmt == "percent":
        display = f"{val:.1%}" if pd.notna(val) else "—"
    else:
        display = f"{val:,.0f}" if pd.notna(val) else "—"
    cols[idx % 3].metric(label, display)

st.divider()
left, right = st.columns([1.15, 1])
with left:
    st.subheader("Application funnel")
    if not funnel.empty:
        funnel = funnel.dropna(subset=["Applicants"])
        fig = px.funnel(funnel, x="Applicants", y="Stage", title="Candidate progression")
        fig.update_layout(margin=dict(l=10, r=10, t=45, b=10), height=390)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("No funnel chart data returned.")
with right:
    st.subheader("Target achievement")
    target_view = kpis.dropna(subset=["Target"]).copy()
    if not target_view.empty:
        target_view["Achievement %"] = target_view["Achievement"].apply(
            lambda x: f"{x:.1%}" if pd.notna(x) else "—"
        )
        target_view["Current value"] = target_view.apply(
            lambda r: money(r["Current"]) if "Revenue" in str(r["Metric"]) else (
                f"{r['Current']:.1%}" if "Rate" in str(r["Metric"]) else f"{r['Current']:,.2f}"
            ), axis=1
        )
        target_view["Target value"] = target_view.apply(
            lambda r: money(r["Target"]) if "Revenue" in str(r["Metric"]) else (
                f"{r['Target']:.1%}" if "Rate" in str(r["Metric"]) else f"{r['Target']:,.2f}"
            ), axis=1
        )
        st.dataframe(target_view[["Metric", "Current value", "Target value", "Achievement %"]], hide_index=True, use_container_width=True)
    else:
        st.info("No target values found in the calculated sheet.")

st.divider()
col_team, col_source = st.columns(2)
with col_team:
    st.subheader("Team performance")
    team_view = team[team["Lead Manager"].astype(str).str.lower() != "total team"].dropna(subset=["Lead Manager"])
    if not team_view.empty:
        fig = px.bar(team_view.sort_values("Applications"), x="Applications", y="Lead Manager", orientation="h", text="Applications", title="Applications by lead manager")
        fig.update_layout(height=420, margin=dict(l=10, r=10, t=45, b=10))
        st.plotly_chart(fig, use_container_width=True)
        show_team = team_view.copy()
        show_team["Conversion Rate"] = show_team["Conversion Rate"].map(lambda x: f"{x:.2%}" if pd.notna(x) else "—")
        st.dataframe(show_team, hide_index=True, use_container_width=True)
    else:
        st.info("No team performance rows found.")
with col_source:
    st.subheader("Applicant source mix")
    source_view = sources[(sources["Source"].astype(str).str.lower() != "total")].dropna(subset=["Source"])
    if not source_view.empty:
        source_view = source_view[source_view["Candidates"].fillna(0) > 0]
        fig = px.pie(source_view, names="Source", values="Candidates", hole=0.48, title="Attributed applicants by source")
        fig.update_layout(height=420, margin=dict(l=10, r=10, t=45, b=10))
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(source_view[["Source", "Candidates", "Share"]], hide_index=True, use_container_width=True)
    else:
        st.info("No attributed applicant source rows found.")

with st.expander("View all calculated funnel milestones"):
    st.dataframe(funnel_summary, hide_index=True, use_container_width=True)

st.caption("Note: Figures are displayed as calculated in Dashboard_Calc. Team totals and source-attributed applicants may use different definitions or coverage; this dashboard does not reconcile them automatically.")
if st.button("Refresh data"):
    st.cache_data.clear()
    st.rerun()
