import os
import json
import pandas as pd
import streamlit as st
from adaption import Adaption

# ---------------------------------------------------------
# 1. PAGE CONFIG & CUSTOM EXECUTIVE SaaS STYLING
# ---------------------------------------------------------
st.set_page_config(
    page_title="Supply Chain Exception & Reorder Copilot",
    page_icon="🚚",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    /* Global dark slate theme polish */
    .stApp {
        background-color: #0B1120;
        color: #F8FAFC;
    }
    section[data-testid="stSidebar"] {
        background-color: #111827;
        border-right: 1px solid #1F2937;
    }
    /* Gradient Hero Banner */
    .hero-banner {
        background: linear-gradient(135deg, #1E1B4B 0%, #1E293B 55%, #0F172A 100%);
        border: 1px solid #312E81;
        border-radius: 14px;
        padding: 22px 26px;
        margin-bottom: 20px;
    }
    .hero-title {
        font-size: 1.75rem;
        font-weight: 700;
        color: #FFFFFF;
        margin: 0 0 6px 0;
    }
    .hero-badge {
        display: inline-block;
        background: rgba(99, 102, 241, 0.2);
        border: 1px solid #6366F1;
        color: #A5B4FC;
        font-size: 0.8rem;
        font-weight: 600;
        padding: 3px 10px;
        border-radius: 999px;
    }
    /* Styled KPI Cards */
    .kpi-card {
        background-color: #111827;
        border: 1px solid #1F2937;
        border-radius: 12px;
        padding: 16px 20px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
    }
    .kpi-green { border-bottom: 3px solid #10B981; }
    .kpi-red   { border-bottom: 3px solid #EF4444; }
    .kpi-amber { border-bottom: 3px solid #F59E0B; }
    .kpi-indigo{ border-bottom: 3px solid #6366F1; }
    .kpi-label {
        font-size: 0.75rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #94A3B8;
        margin-bottom: 6px;
    }
    .kpi-value {
        font-size: 1.85rem;
        font-weight: 700;
        color: #F8FAFC;
        line-height: 1.1;
    }
    .kpi-sub {
        font-size: 0.8rem;
        color: #64748B;
        margin-top: 6px;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# 2. SECURE ADAPTION CLIENT INITIALIZATION
# ---------------------------------------------------------
api_key = os.environ.get("ADAPTION_API_KEY")
if not api_key:
    st.error("ADAPTION_API_KEY environment variable not set. Add it in Streamlit Secrets.")
    st.stop()


@st.cache_resource
def get_adaption_client(key: str) -> Adaption:
    return Adaption(api_key=key)


client = get_adaption_client(api_key)

# ---------------------------------------------------------
# 3. SCENARIO PRESETS & SAMPLE DATASETS
# ---------------------------------------------------------
SCENARIOS = {
    "Customs Hold & Port Delay (Nhava Sheva)": {
        "note": (
            "Carrier update: Container #CN-8842 holding SKU-101 and SKU-309 is awaiting "
            "customs clearance at Nhava Sheva due to an HS code classification query. "
            "Estimated 72-hour delay; cold-chain storage fees accrue after 48 hours."
        ),
        "data": [
            {"SKU": "SKU-101", "Item": "Barrier Packaging Film", "Stock": 120, "ROP": 200, "Unit_Cost": 45, "ABC": "A", "Transit_Status": "Delayed 3d (Port)", "Priority": "CRITICAL"},
            {"SKU": "SKU-309", "Item": "Cold-Chain Gel Packs", "Stock": 45, "ROP": 150, "Unit_Cost": 18, "ABC": "A", "Transit_Status": "Customs Hold", "Priority": "CRITICAL"},
            {"SKU": "SKU-204", "Item": "Export Corrugated Cartons", "Stock": 850, "ROP": 500, "Unit_Cost": 4, "ABC": "B", "Transit_Status": "On Schedule", "Priority": "ON TRACK"},
            {"SKU": "SKU-412", "Item": "Pallet Shrink Wrap", "Stock": 90, "ROP": 100, "Unit_Cost": 22, "ABC": "C", "Transit_Status": "In Transit (ETA 24h)", "Priority": "DELAYED"},
        ]
    },
    "Peak Season Demand Surge (+40% Orders)": {
        "note": (
            "Sales Ops alert: Enterprise retail orders jumped 40% this week. "
            "SKU-502 and SKU-101 safety stock will exhaust within 4 days unless secondary supplier dispatches air-freight replenishment."
        ),
        "data": [
            {"SKU": "SKU-502", "Item": "Thermal Shipping Labels", "Stock": 180, "ROP": 400, "Unit_Cost": 15, "ABC": "A", "Transit_Status": "Supplier Backlog", "Priority": "CRITICAL"},
            {"SKU": "SKU-101", "Item": "Barrier Packaging Film", "Stock": 140, "ROP": 250, "Unit_Cost": 45, "ABC": "A", "Transit_Status": "In Transit (3d)", "Priority": "CRITICAL"},
            {"SKU": "SKU-610", "Item": "Tamper-Evident Seals", "Stock": 310, "ROP": 350, "Unit_Cost": 8, "ABC": "B", "Transit_Status": "On Schedule", "Priority": "DELAYED"},
            {"SKU": "SKU-204", "Item": "Export Corrugated Cartons", "Stock": 920, "ROP": 500, "Unit_Cost": 4, "ABC": "B", "Transit_Status": "On Schedule", "Priority": "ON TRACK"},
        ]
    },
    "Cold-Chain Reefer Malfunction": {
        "note": (
            "Fleet telemetry alert: Reefer Truck #MH-04-TR-912 reported a 6-hour compressor fault on NH-48. "
            "QA inspection required for SKU-309 and SKU-715 before warehouse intake."
        ),
        "data": [
            {"SKU": "SKU-715", "Item": "Insulated Pharma Liners", "Stock": 30, "ROP": 120, "Unit_Cost": 65, "ABC": "A", "Transit_Status": "QA Quarantine Hold", "Priority": "CRITICAL"},
            {"SKU": "SKU-309", "Item": "Cold-Chain Gel Packs", "Stock": 60, "ROP": 150, "Unit_Cost": 18, "ABC": "A", "Transit_Status": "Delayed - Rerouted", "Priority": "CRITICAL"},
            {"SKU": "SKU-801", "Item": "Temperature Data Loggers", "Stock": 95, "ROP": 100, "Unit_Cost": 35, "ABC": "B", "Transit_Status": "On Schedule", "Priority": "DELAYED"},
            {"SKU": "SKU-412", "Item": "Pallet Shrink Wrap", "Stock": 240, "ROP": 100, "Unit_Cost": 22, "ABC": "C", "Transit_Status": "On Schedule", "Priority": "ON TRACK"},
        ]
    }
}

# ---------------------------------------------------------
# 4. SIDEBAR CONTROLS
# ---------------------------------------------------------
with st.sidebar:
    st.markdown("### 🚚 Supply Chain Copilot")
    st.caption("v2.4 Enterprise • Logistics Automation")
    st.divider()

    selected_scenario = st.selectbox(
        "Scenario Presets",
        options=list(SCENARIOS.keys()),
        index=0
    )

    uploaded_file = st.file_uploader(
        "Upload Custom Inventory CSV",
        type=["csv"],
        help="Optional: Upload a CSV with columns SKU, Item, Stock, ROP, ABC, Transit_Status"
    )

    st.divider()
    temperature = st.slider("Model Temperature", 0.0, 1.0, 0.3, 0.1)
    debug_mode = st.checkbox("Show Raw Adaption JSON", value=False)

# Load DataFrame
if uploaded_file is not None:
    df = pd.read_csv(uploaded_file)
    default_note = "Custom CSV uploaded. Analyze reorder gaps, transit risks, and generate supplier escalation actions."
else:
    df = pd.DataFrame(SCENARIOS[selected_scenario]["data"])
    default_note = SCENARIOS[selected_scenario]["note"]

# ---------------------------------------------------------
# 5. HERO HEADER & DYNAMIC KPI CARDS
# ---------------------------------------------------------
st.markdown("""
<div class="hero-banner">
    <div class="hero-title">Supply Chain Exception & Reorder Copilot</div>
    <span class="hero-badge">⚡ Powered by Adaption Inference Stacks (qwen3.5-397b)</span>
</div>
""", unsafe_allow_html=True)

total_skus = len(df)
below_rop_df = df[df["Stock"] < df["ROP"]] if {"Stock", "ROP"}.issubset(df.columns) else pd.DataFrame()
rop_alerts_count = len(below_rop_df)
total_deficit = int((below_rop_df["ROP"] - below_rop_df["Stock"]).sum()) if not below_rop_df.empty else 0
transit_delays = int(df["Transit_Status"].str.contains("Delay|Hold|Backlog|Quarantine", case=False, na=False).sum()) if "Transit_Status" in df.columns else 0
risk_value = int(((below_rop_df["ROP"] - below_rop_df["Stock"]) * below_rop_df.get("Unit_Cost", 30)).sum()) if not below_rop_df.empty else 0

k1, k2, k3, k4 = st.columns(4)
with k1:
    st.markdown(f"""
    <div class="kpi-card kpi-green">
        <div class="kpi-label">Active SKUs Monitored</div>
        <div class="kpi-value">{total_skus}</div>
        <div class="kpi-sub">ABC Inventory Classified</div>
    </div>""", unsafe_allow_html=True)
with k2:
    st.markdown(f"""
    <div class="kpi-card kpi-red">
        <div class="kpi-label">Critical ROP Alerts</div>
        <div class="kpi-value">{rop_alerts_count}</div>
        <div class="kpi-sub">-{total_deficit} units below threshold</div>
    </div>""", unsafe_allow_html=True)
with k3:
    st.markdown(f"""
    <div class="kpi-card kpi-amber">
        <div class="kpi-label">Transit Exceptions</div>
        <div class="kpi-value">{transit_delays}</div>
        <div class="kpi-sub">Port / Customs / Carrier holds</div>
    </div>""", unsafe_allow_html=True)
with k4:
    st.markdown(f"""
    <div class="kpi-card kpi-indigo">
        <div class="kpi-label">Stockout Risk Exposure</div>
        <div class="kpi-value">${risk_value:,}</div>
        <div class="kpi-sub">Est. replenishment gap value</div>
    </div>""", unsafe_allow_html=True)

st.write("")

# ---------------------------------------------------------
# 6. MAIN WORKSPACE: PIPELINE TABLE & DISPATCH INPUT
# ---------------------------------------------------------
left_col, right_col = st.columns([1.35, 1])

def highlight_priority(val):
    if val == "CRITICAL":
        return "background-color: rgba(239, 68, 68, 0.22); color: #FCA5A5; font-weight: 600;"
    if val == "DELAYED":
        return "background-color: rgba(245, 158, 11, 0.22); color: #FCD34D; font-weight: 600;"
    if val == "ON TRACK":
        return "background-color: rgba(16, 185, 129, 0.22); color: #6EE7B7; font-weight: 600;"
    return ""

with left_col:
    st.subheader("📦 Active Inventory & Transit Pipeline")
    if "Priority" in df.columns:
        styled_df = df.style.map(highlight_priority, subset=["Priority"])
        st.dataframe(styled_df, use_container_width=True, height=235)
    else:
        st.dataframe(df, use_container_width=True, height=235)

with right_col:
    st.subheader("📨 Live Dispatch & Carrier Feed")
    vendor_note = st.text_area(
        "Raw supplier email, customs notice, or fleet alert:",
        value=default_note,
        height=175
    )
    run_btn = st.button("✨ Run Adaption AI Triage & Action Plan", type="primary", use_container_width=True)

# ---------------------------------------------------------
# 7. AI TRIAGE EXECUTION & TABBED RESPONSE
# ---------------------------------------------------------
if run_btn:
    with st.spinner("Running Adaption qwen3.5-397b inference across inventory & transit records..."):
        prompt = f"""
        Analyze this supply chain inventory table and live dispatch note:

        INVENTORY & TRANSIT JSON:
        {df.to_json(orient="records", indent=2)}

        DISPATCH / VENDOR NOTE:
        {vendor_note}

        Return strictly valid JSON with exactly these three keys:
        - "alerts": list of concise, high-impact alert strings prioritized by ABC class and Reorder Point deficit.
        - "action_checklist": list of concrete operational steps (exact restock order quantities, customs/carrier escalation steps).
        - "escalation_email": a complete, ready-to-send supplier & customs escalation email referencing exact SKUs and container/shipment details.
        """

        try:
            response = client.responses.create(
                model="qwen3.5-397b",
                instructions="You are a senior supply chain planning and logistics automation specialist. Output valid JSON only.",
                input=prompt,
                max_output_tokens=2048,
                temperature=temperature
            )
            raw_text = response.output_text.strip()
        except Exception as e:
            st.error(f"Adaption API Error: {e}")
            st.stop()

        if raw_text.startswith("```"):
            raw_text = raw_text.split("\n", 1)[1].rsplit("```", 1)[0].strip()

        try:
            result = json.loads(raw_text)
        except json.JSONDecodeError as e:
            st.error(f"Invalid JSON returned by model: {e}")
            st.text(raw_text)
            st.stop()

        st.divider()
        st.subheader("🤖 AI Copilot Triage & Execution Plan")

        tab1, tab2, tab3 = st.tabs([
            "🚨 Critical Alerts",
            "✅ Restock Action Checklist",
            "✉️ Ready-to-Send Escalation Email"
        ])

        with tab1:
            alerts = result.get("alerts", [])
            if not isinstance(alerts, list):
                alerts = [str(alerts)]
            for alert in alerts:
                st.warning(alert)

        with tab2:
            checklist = result.get("action_checklist", [])
            if not isinstance(checklist, list):
                checklist = [str(checklist)]
            for idx, step in enumerate(checklist):
                st.checkbox(step, value=False, key=f"triage_step_{idx}")

        with tab3:
            email_text = str(result.get("escalation_email", ""))
            st.caption("Use the copy icon in the top-right corner of the box below to copy:")
            st.code(email_text, language="text")

        # Downloadable Action Report
        report_md = (
            f"# Supply Chain Triage Report ({selected_scenario})\n\n"
            f"## Critical Alerts\n" + "\n".join(f"- {a}" for a in alerts) + "\n\n"
            f"## Action Checklist\n" + "\n".join(f"- [ ] {s}" for s in checklist) + "\n\n"
            f"## Escalation Email\n```text\n{email_text}\n```\n"
        )
        st.download_button(
            label="📥 Download Action Report (.md)",
            data=report_md,
            file_name="supply_chain_triage_report.md",
            mime="text/markdown"
        )

        if debug_mode:
            st.divider()
            st.subheader("Raw Adaption API JSON")
            st.code(raw_text, language="json")
