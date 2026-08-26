# AI Agent for Transaction Anomaly Detection

**HAC219 · Artificial Intelligence in Accounting — Capstone Project 2**
Great Zimbabwe University, School of Business Sciences, Department of Economics and Finance

A working AI agent that reviews an accounting transaction ledger and flags the
transactions most likely to need human attention — duplicate payments, round-number
bias, out-of-hours postings, statistical outliers, and multivariate anomalies caught
by an unsupervised machine learning model — with a ranked worklist, plain-language
explanations, and recommended actions for each flag.

▶ **Live app:** _add your Streamlit Community Cloud URL here after deployment_
▶ **Repository:** _add your GitHub repository URL here_

## The business problem

Manually reviewing every transaction for errors, duplicate payments, or fraud
indicators does not scale as transaction volume grows, and manual review is
inconsistent between reviewers and prone to reviewer fatigue. This agent automates
first-pass detection so a financial controller or internal auditor can focus their
limited time on the transactions statistically most likely to matter, rather than
reviewing every line item with equal attention.

## How the agent works

The agent follows a perceive → reason → decide → act loop:

1. **Perceive** — ingest a ledger of transactions (date, time, account, counterparty,
   category, amount, description).
2. **Reason** — run five independent, explainable detectors:
   - **Duplicate payment detection** — same counterparty and amount within 3 days
   - **Round-number bias** — suspiciously "clean" amounts above a materiality threshold
   - **Timing anomalies** — postings on weekends or outside business hours
   - **Statistical outliers** — z-score of amount within its category peer group
   - **Isolation Forest (ML)** — an unsupervised model over engineered features
     (amount, log-amount, day-of-week, hour, category/vendor frequency) that can catch
     multivariate patterns none of the rules above would catch alone
3. **Decide** — combine each transaction's triggered signals into a single risk score
   (0–1) and a risk level (Low/Medium/High), with a human-readable explanation of
   *why* it was flagged.
4. **Act** — produce a ranked worklist of the highest-risk transactions, each with a
   recommended next action for a human reviewer. The agent never approves, rejects,
   or alters a transaction itself — every output remains subject to human review.

## Project structure

```
.
├── app.py                     # Streamlit front end
├── agent.py                   # Core agent (detectors + risk scoring, framework-independent)
├── generate_sample_data.py    # Script that built the sample dataset (for reproducibility)
├── requirements.txt
├── data/sample_transactions/
│   ├── sample_ledger_august_2026.csv   # 195 transactions, 25 planted anomalies
│   └── transaction_template.csv        # Blank template for your own data
├── tests/
│   └── test_agent.py          # 15 automated test cases (pytest)
├── docs/                      # Capstone report
└── .streamlit/config.toml
```

## Transaction file format

Required columns: `date, time, doc_no, account, counterparty, category, amount, description`

- **date**: YYYY-MM-DD
- **time**: HH:MM (24-hour) — optional, defaults to 12:00 if missing
- **amount**: numeric transaction value
- An optional `is_planted_anomaly` column (true/false) unlocks the evaluation panel
  in the app (precision/recall/F1 against known anomalies) — used for testing only,
  never seen by the agent's detectors.

A ready-to-edit template is at `data/sample_transactions/transaction_template.csv`.

## Running locally

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Click **Load sample dataset** to try it immediately, or upload your own CSV/Excel file.

## Running the tests

```bash
pip install -r requirements.txt
pytest -v
```

15 automated test cases cover every detector individually (duplicate payments,
round-number bias, timing anomalies, statistical outliers), the combined risk-scoring
and risk-level logic, and the evaluation metrics.

## Deploying to Streamlit Community Cloud

1. Push this folder to a new GitHub repository:
   ```bash
   git init
   git add .
   git commit -m "Initial commit: AI transaction anomaly detection agent"
   git branch -M main
   git remote add origin https://github.com/<your-username>/<your-repo>.git
   git push -u origin main
   ```
2. Go to [share.streamlit.io](https://share.streamlit.io), sign in with GitHub.
3. Click **New app** → select this repository → branch `main` → main file `app.py`.
4. Click **Deploy**.

No secrets or API keys are required — the agent is entirely self-contained (no
external LLM/API calls), which also means there is nothing that can silently fail or
expire on demo day.

## Security and confidentiality

- No API keys, passwords, or real transaction/client data are included in this repository.
- All data in `data/sample_transactions/` is simulated/fictitious, generated by
  `generate_sample_data.py`.
- Use only simulated or anonymised data when testing with your own files.

## Ethical and regulatory considerations

See the capstone report for the full discussion. In summary: the agent is a
decision-*support* tool, not a decision-*maker* — it surfaces transactions for human
review and never itself blocks, reverses, or approves a transaction. False positives
(flagging a legitimate transaction) waste reviewer time; false negatives (missing a
real anomaly) are the more serious risk and are reported transparently via the
evaluation metrics rather than hidden. The agent's thresholds and detectors should be
periodically reviewed against actual outcomes to avoid the model becoming stale as a
business's transaction patterns change.

## Limitations

- A coursework prototype: it does not connect to a live accounting system or ERP.
- The unsupervised ML component's "expected anomaly rate" is a rough prior, not a
  measured base rate — tune the "contamination" slider if your own data's true
  anomaly rate is known to differ.
- Recall is not perfect: subtle anomalies designed to mimic normal transactions may
  not be flagged (see the evaluation section of the report for measured precision/recall).
- The statistical outlier detector needs a reasonable sample size per category (at
  least 4 transactions) to compute a meaningful z-score.
