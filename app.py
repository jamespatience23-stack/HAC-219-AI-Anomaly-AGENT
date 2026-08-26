"""
Streamlit front end for the AI Transaction Anomaly Detection Agent.

HAC219 · Artificial Intelligence in Accounting — Capstone Project 2
Great Zimbabwe University, School of Business Sciences.

Run locally:    streamlit run app.py
Deploy:         push this repo to GitHub, then deploy on Streamlit Community
                Cloud pointing at app.py (see README.md).
"""

import io
import pandas as pd
import streamlit as st

from agent import AnomalyDetectionAgent, REQUIRED_COLUMNS

st.set_page_config(
    page_title="AI Transaction Anomaly Detection Agent",
    page_icon="🕵️",
    layout="wide",
)

SAMPLE_PATH = "data/sample_transactions/sample_ledger_august_2026.csv"
TEMPLATE_PATH = "data/sample_transactions/transaction_template.csv"

st.sidebar.title("🕵️ Agent Settings")
contamination = st.sidebar.slider(
    "Expected anomaly rate (contamination)", min_value=0.02, max_value=0.20,
    value=0.08, step=0.01,
    help="Prior belief about what fraction of transactions are anomalous — "
         "tunes the Isolation Forest ML detector. Rule-based detectors are unaffected.",
)
min_level = st.sidebar.selectbox("Flag transactions at or above", ["Medium", "High"], index=0)

st.sidebar.markdown("---")
st.sidebar.caption(
    "⚠️ This agent surfaces transactions for human review — it does not itself "
    "approve, reject, or alter any transaction. All flags should be verified by "
    "a qualified reviewer before any action is taken. Not a substitute for "
    "professional audit judgement."
)

with st.sidebar.expander("📥 Download templates"):
    try:
        with open(TEMPLATE_PATH, "rb") as f:
            st.download_button("Blank transaction template (CSV)", f.read(),
                                file_name="transaction_template.csv", mime="text/csv")
    except FileNotFoundError:
        pass
    try:
        with open(SAMPLE_PATH, "rb") as f:
            st.download_button("Sample dataset with planted anomalies (CSV)", f.read(),
                                file_name="sample_ledger_august_2026.csv", mime="text/csv")
    except FileNotFoundError:
        pass

st.title("AI Agent for Transaction Anomaly Detection")
st.caption(
    "Upload a transaction ledger or use the sample dataset. The agent runs five "
    "independent detectors — duplicate payments, round-number bias, timing "
    "anomalies, statistical outliers, and an unsupervised ML model — and returns "
    "a ranked worklist of transactions worth a human reviewer's attention."
)

with st.expander("ℹ️ Required file format"):
    st.markdown(
        f"""
Your CSV/Excel file must contain these columns:

`{", ".join(REQUIRED_COLUMNS)}`

- **date**: YYYY-MM-DD
- **time**: HH:MM (24-hour), optional — defaults to 12:00 if missing
- **amount**: transaction value (numeric)
- An optional `is_planted_anomaly` column (true/false) enables the evaluation
  metrics panel below, for testing the agent against known anomalies.
        """
    )

st.subheader("1. Provide transaction data")
col1, col2 = st.columns([2, 1])
with col1:
    uploaded = st.file_uploader("Upload a transaction CSV or Excel file", type=["csv", "xlsx"])
with col2:
    use_sample = st.button("▶ Load sample dataset", use_container_width=True)

if "df" not in st.session_state:
    st.session_state.df = None

if use_sample:
    st.session_state.df = pd.read_csv(SAMPLE_PATH)
    st.session_state.source_label = "Sample dataset (August 2026, with planted anomalies)"
elif uploaded is not None:
    st.session_state.df = pd.read_excel(uploaded) if uploaded.name.endswith(".xlsx") else pd.read_csv(uploaded)
    st.session_state.source_label = f"Uploaded file: {uploaded.name}"

if st.session_state.df is not None:
    st.success(f"Loaded: {st.session_state.get('source_label', 'data')} "
               f"({len(st.session_state.df)} transactions)")

    st.markdown("**2. Review / edit transactions**")
    edited_df = st.data_editor(st.session_state.df, num_rows="dynamic", use_container_width=True)

    st.markdown("**3. Run the agent**")
    if st.button("🕵️ Run anomaly detection", type="primary"):
        try:
            agent = AnomalyDetectionAgent(contamination=contamination)
            report = agent.run(edited_df)
        except Exception as e:
            st.error(f"Could not process transactions: {e}")
            st.stop()

        summary = report.summary()
        st.subheader("Agent Summary")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Transactions", summary["total_transactions"])
        m2.metric("High Risk", summary["high_risk"])
        m3.metric("Medium Risk", summary["medium_risk"])
        m4.metric("Flagged for Review", summary["flagged_total"])

        metrics = report.evaluate(min_level=min_level)
        if metrics:
            st.markdown("---")
            st.subheader("Evaluation against known (planted) anomalies")
            e1, e2, e3 = st.columns(3)
            e1.metric("Precision", f"{metrics['precision']:.1%}")
            e2.metric("Recall", f"{metrics['recall']:.1%}")
            e3.metric("F1 Score", f"{metrics['f1_score']:.1%}")
            st.caption(
                f"True positives: {metrics['true_positives']} · "
                f"False positives: {metrics['false_positives']} · "
                f"False negatives: {metrics['false_negatives']} · "
                f"True negatives: {metrics['true_negatives']}"
            )

        st.markdown("---")
        st.subheader(f"Flagged transactions ({min_level} risk and above)")
        flagged = report.flagged(min_level)
        if flagged.empty:
            st.info("No transactions met the flagging threshold.")
        else:
            st.dataframe(flagged, use_container_width=True)

        st.subheader("Full worklist (all transactions, ranked)")
        full = report.to_dataframe().sort_values("risk_score", ascending=False)
        st.dataframe(full, use_container_width=True)

        csv_buf = io.StringIO()
        full.to_csv(csv_buf, index=False)
        st.download_button("⬇ Download full results (CSV)", csv_buf.getvalue(),
                            file_name="anomaly_agent_results.csv", mime="text/csv")
else:
    st.info("Upload a file or click **Load sample dataset** to get started.")

st.markdown("---")
st.caption(
    "Great Zimbabwe University · School of Business Sciences · HAC219 Artificial "
    "Intelligence in Accounting · Capstone Project 2"
)
