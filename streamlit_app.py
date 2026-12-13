import os
import json
import pandas as pd
import streamlit as st
from adaption import Adaption

st.set_page_config(
    page_title="Supply Chain Quick-Automation Copilot",
    layout="wide"
)

st.title("Supply Chain Exception & Reorder Copilot")
st.caption("Powered by Adaption Inference Stacks (qwen3.5-397b)")

api_key = os.environ.get("ADAPTION_API_KEY")
if not api_key:
    st.error("ADAPTION_API_KEY environment variable not set. Add it in Streamlit Secrets.")
    st.stop()


@st.cache_resource
def get_adaption_client(key: str) -> Adaption:
    return Adaption(api_key=key)


client = get_adaption_client(api_key)

# KPI Summary Row
col_a, col_b, col_c = st.columns(3)
col_a.metric("Active SKUs Monitored", "4", "Class A/B/C")
col_b.metric("Below Reorder Point", "3", "-185 units gap", delta_color="inverse")
col_c.metric("Transit Exceptions", "2", "Customs / Port Delay", delta_color="inverse")

st.divider()

col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("1. Inventory & Transit Feed")
    uploaded_file = st.file_uploader("Upload Inventory & Shipment CSV (Optional)", type=["csv"])

    sample_data = pd.DataFrame([
        {
            "SKU": "SKU-101",
            "Item": "Barrier Packaging Film",
            "Current_Stock": 120,
            "Reorder_Point": 200,
            "ABC_Class": "A",
            "Transit_Status": "Delayed 3 days at port"
        },
        {
            "SKU": "SKU-204",
            "Item": "Export Corrugated Cartons",
            "Current_Stock": 850,
            "Reorder_Point": 500,
            "ABC_Class": "B",
            "Transit_Status": "On Schedule"
        },
        {
            "SKU": "SKU-309",
            "Item": "Cold-Chain Gel Packs",
            "Current_Stock": 45,
            "Reorder_Point": 150,
            "ABC_Class": "A",
            "Transit_Status": "Customs Hold - Invoice Mismatch"
        },
        {
            "SKU": "SKU-412",
            "Item": "Pallet Shrink Wrap",
            "Current_Stock": 90,
            "Reorder_Point": 100,
            "ABC_Class": "C",
            "Transit_Status": "In Transit - ETA Tomorrow"
        }
    ])

    df = pd.read_csv(uploaded_file) if uploaded_file else sample_data
    st.dataframe(df, use_container_width=True)

with col2:
    st.subheader("2. Vendor / Warehouse Notes")
    vendor_note = st.text_area(
        "Paste raw supplier email or dispatch update:",
        value=(
            "Carrier update: Container #CN-8842 holding SKU-101 and SKU-309 is awaiting "
            "customs clearance at Nhava Sheva due to HS code query. Estimated 72-hour delay."
        ),
        height=210
    )

debug_mode = st.checkbox("Debug Mode: Show raw Adaption API JSON response", value=False)

if st.button("Run Adaption AI Triage & Action Plan", type="primary"):
    with st.spinner("Running Adaption inference to triage supply chain bottlenecks..."):
        prompt = f"""
        Analyze the following supply chain inventory dataset and raw dispatch update:

        INVENTORY & TRANSIT JSON:
        {df.to_json(orient="records", indent=2)}

        DISPATCH / VENDOR NOTE:
        {vendor_note}

        Respond strictly in valid JSON format with exactly three keys:
        - "alerts": list of strings detailing critical stockout & bottleneck alerts prioritized by ABC class and Reorder Point gap.
        - "action_checklist": list of strings with immediate restock quantities and customs/carrier steps.
        - "escalation_email": a single string containing a ready-to-send supplier and customs escalation email referencing exact SKUs.
        """

        try:
            response = client.responses.create(
                model="qwen3.5-397b",
                instructions="You are a senior supply chain planning and logistics automation specialist. Output valid JSON only.",
                input=prompt,
                max_output_tokens=2048,
                temperature=0.4
            )
            raw_text = response.output_text.strip()
        except Exception as e:
            st.error(f"Error calling Adaption API: {e}")
            st.stop()

        if raw_text.startswith("```"):
            raw_text = raw_text.split("\n", 1)[1].rsplit("```", 1)[0].strip()

        try:
            result = json.loads(raw_text)
        except json.JSONDecodeError as e:
            st.error(f"Model returned invalid JSON: {e}")
            st.text(raw_text)
            st.stop()

        st.divider()
        tab1, tab2, tab3 = st.tabs([
            "Critical Alerts",
            "Action Checklist",
            "Supplier Escalation Email"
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
                st.checkbox(step, value=False, key=f"step_{idx}")

        with tab3:
            email_text = str(result.get("escalation_email", ""))
            st.caption("Click the copy icon in the top-right corner of the box below to copy the email:")
            st.code(email_text, language="text")

        if debug_mode:
            st.divider()
            st.subheader("Raw Adaption API JSON Output")
            st.code(raw_text, language="json")
