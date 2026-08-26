"""
agent.py
========
Core AI agent for Transaction Anomaly Detection (HAC219 Capstone Project 2).

Business problem
-----------------
Manual review of accounting transactions for errors, duplicate payments,
policy breaches, or fraud indicators is slow, inconsistent, and does not
scale as transaction volume grows. This agent automates first-pass
detection so that human reviewers (internal audit, financial controllers)
can focus their limited time on the transactions most likely to matter.

Agent architecture (perceive -> reason -> decide -> act)
----------------------------------------------------------
1. PERCEIVE: ingest a ledger of transactions (date, account, counterparty,
   category, amount, posting time, description).
2. REASON: run five independent detectors over the ledger — each one
   encodes a distinct, explainable heuristic or statistical technique used
   in real audit/anomaly-detection practice:
     - Duplicate payment detection (same counterparty + amount within a
       short window)
     - Round-number bias detection (suspiciously "clean" amounts, a known
       indicator of estimated/fabricated figures)
     - Timing anomaly detection (postings outside business hours/days)
     - Statistical outlier detection (z-score of amount within its peer
       group/category)
     - Unsupervised ML anomaly scoring (Isolation Forest over engineered
       features), which can catch multivariate patterns none of the single
       rules above would catch alone
3. DECIDE: each transaction's signals are combined into a single risk
   score and a risk level (Low/Medium/High), with an explicit, human
   readable explanation of *why* it was flagged (an auditable trail).
4. ACT: the agent produces a ranked worklist of the transactions most
   worth a human reviewer's attention, each with a recommended next
   action, rather than silently "deciding" anything on the business's
   behalf. Every decision is designed to remain reviewable by a person.

This module has no dependency on Streamlit and can be tested, reused, or
wrapped in another interface (CLI, batch job) independently of the web UI.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

RANDOM_SEED = 42

REQUIRED_COLUMNS = [
    "date", "time", "doc_no", "account", "counterparty",
    "category", "amount", "description",
]

# Weights each rule-based detector contributes to the combined risk score.
RULE_WEIGHTS = {
    "duplicate_payment": 0.40,
    "round_number": 0.15,
    "timing_anomaly": 0.15,
    "statistical_outlier": 0.20,
}
ML_WEIGHT = 0.30  # Isolation Forest contribution

RISK_HIGH = 0.55
RISK_MEDIUM = 0.30

RECOMMENDED_ACTIONS = {
    "duplicate_payment": "Verify with accounts payable that this is not a duplicate disbursement before month-end close.",
    "round_number": "Request supporting documentation (invoice/receipt) to confirm the amount is not an estimate.",
    "timing_anomaly": "Confirm the posting was authorised — out-of-hours/weekend entries warrant a second signature.",
    "statistical_outlier": "Compare against budget/prior-period figures for this category and obtain an explanation from the preparer.",
    "ml_anomaly": "Flagged by the anomaly model as an unusual combination of features — recommend manual review.",
}


def _to_datetime(date_str, time_str):
    time_str = time_str if isinstance(time_str, str) and time_str.strip() else "12:00"
    try:
        return pd.to_datetime(f"{date_str} {time_str}")
    except Exception:
        return pd.to_datetime(date_str)


@dataclass
class DetectionResult:
    """Per-transaction output of the agent's reasoning stage."""
    index: int
    triggers: list = field(default_factory=list)   # list of rule keys triggered
    ml_score_raw: float = 0.0                        # isolation forest raw score
    ml_contribution: float = 0.0                      # normalised 0-1 contribution
    risk_score: float = 0.0
    risk_level: str = "Low"
    explanation: str = ""
    recommended_action: str = ""


class AnomalyDetectionAgent:
    """
    A lightweight, explainable multi-detector agent for flagging anomalous
    accounting transactions. No external API / LLM dependency — every
    signal is a transparent statistical or rule-based technique so a human
    reviewer can audit exactly why a transaction was flagged.
    """

    def __init__(self, contamination: float = 0.08, random_seed: int = RANDOM_SEED):
        self.contamination = contamination
        self.random_seed = random_seed

    # ------------------------------------------------------------------
    # PERCEIVE
    # ------------------------------------------------------------------
    def _prepare(self, df: pd.DataFrame) -> pd.DataFrame:
        missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
        if missing:
            raise ValueError(f"Missing required column(s): {missing}")
        df = df.copy()
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
        df["_datetime"] = [
            _to_datetime(d, t) for d, t in zip(df["date"], df.get("time", ""))
        ]
        df["_dayofweek"] = df["_datetime"].dt.dayofweek  # 0=Mon .. 6=Sun
        df["_hour"] = df["_datetime"].dt.hour
        return df.reset_index(drop=True)

    # ------------------------------------------------------------------
    # REASON — individual detectors
    # ------------------------------------------------------------------
    def _detect_duplicates(self, df: pd.DataFrame, window_days: int = 3) -> set:
        flagged = set()
        sorted_df = df.sort_values("_datetime")
        for (counterparty, amount), group in sorted_df.groupby(["counterparty", "amount"]):
            if len(group) < 2 or amount == 0:
                continue
            dates = group["_datetime"].tolist()
            idxs = group.index.tolist()
            for i in range(len(dates)):
                for j in range(i + 1, len(dates)):
                    if abs((dates[j] - dates[i]).days) <= window_days:
                        flagged.add(idxs[i])
                        flagged.add(idxs[j])
        return flagged

    def _detect_round_numbers(self, df: pd.DataFrame, materiality: float = 500.0) -> set:
        flagged = set()
        for idx, amt in df["amount"].items():
            if pd.isna(amt) or abs(amt) < materiality:
                continue
            if amt % 500 == 0 or amt % 1000 == 0:
                flagged.add(idx)
        return flagged

    def _detect_timing_anomalies(self, df: pd.DataFrame) -> set:
        flagged = set()
        for idx, row in df.iterrows():
            is_weekend = row["_dayofweek"] >= 5
            is_after_hours = (row["_hour"] < 7) or (row["_hour"] >= 19)
            if is_weekend or is_after_hours:
                flagged.add(idx)
        return flagged

    def _detect_statistical_outliers(self, df: pd.DataFrame, z_threshold: float = 2.5) -> set:
        flagged = set()
        for category, group in df.groupby("category"):
            amounts = group["amount"].dropna()
            if len(amounts) < 4:
                continue
            mean, std = amounts.mean(), amounts.std(ddof=0)
            if std == 0 or pd.isna(std):
                continue
            z = (amounts - mean) / std
            flagged.update(z[abs(z) > z_threshold].index.tolist())
        return flagged

    def _ml_anomaly_scores(self, df: pd.DataFrame) -> np.ndarray:
        """Isolation Forest over engineered numeric features. Returns a
        0-1 normalised 'anomalousness' score per row (higher = more
        anomalous)."""
        n = len(df)
        if n < 10:
            # Too few rows for a meaningful model — no ML contribution.
            return np.zeros(n)

        cat_freq = df["category"].map(df["category"].value_counts(normalize=True))
        cp_freq = df["counterparty"].map(df["counterparty"].value_counts(normalize=True))
        amount = df["amount"].fillna(0)
        log_amount = np.sign(amount) * np.log1p(np.abs(amount))

        features = pd.DataFrame({
            "amount": amount,
            "log_amount": log_amount,
            "dayofweek": df["_dayofweek"],
            "hour": df["_hour"],
            "category_freq": cat_freq,
            "counterparty_freq": cp_freq,
        }).fillna(0)

        model = IsolationForest(
            n_estimators=200,
            contamination=self.contamination,
            random_state=self.random_seed,
        )
        model.fit(features)
        # decision_function: lower (more negative) = more anomalous.
        raw = model.decision_function(features)
        # Normalise to 0-1, where 1 = most anomalous.
        raw_min, raw_max = raw.min(), raw.max()
        if raw_max - raw_min < 1e-9:
            return np.zeros(n)
        normalised = 1 - (raw - raw_min) / (raw_max - raw_min)
        return normalised

    # ------------------------------------------------------------------
    # DECIDE + ACT
    # ------------------------------------------------------------------
    def run(self, raw_df: pd.DataFrame) -> "AgentReport":
        df = self._prepare(raw_df)

        dup = self._detect_duplicates(df)
        round_num = self._detect_round_numbers(df)
        timing = self._detect_timing_anomalies(df)
        outlier = self._detect_statistical_outliers(df)
        ml_scores = self._ml_anomaly_scores(df)

        results = []
        for idx in df.index:
            triggers = []
            score = 0.0
            if idx in dup:
                triggers.append("duplicate_payment")
                score += RULE_WEIGHTS["duplicate_payment"]
            if idx in round_num:
                triggers.append("round_number")
                score += RULE_WEIGHTS["round_number"]
            if idx in timing:
                triggers.append("timing_anomaly")
                score += RULE_WEIGHTS["timing_anomaly"]
            if idx in outlier:
                triggers.append("statistical_outlier")
                score += RULE_WEIGHTS["statistical_outlier"]

            ml_contribution = float(ml_scores[idx]) * ML_WEIGHT
            score += ml_contribution
            if ml_scores[idx] > 0.75:
                triggers.append("ml_anomaly")

            score = min(score, 1.0)
            if score >= RISK_HIGH:
                level = "High"
            elif score >= RISK_MEDIUM:
                level = "Medium"
            else:
                level = "Low"

            if triggers:
                explanation = "; ".join(self._explain(t, df.loc[idx]) for t in triggers)
                action = " ".join(dict.fromkeys(RECOMMENDED_ACTIONS[t] for t in triggers))
            else:
                explanation = "No anomaly indicators triggered."
                action = "No action required."

            results.append(DetectionResult(
                index=idx,
                triggers=triggers,
                ml_score_raw=float(ml_scores[idx]),
                ml_contribution=ml_contribution,
                risk_score=round(score, 4),
                risk_level=level,
                explanation=explanation,
                recommended_action=action,
            ))

        return AgentReport(transactions=df, results=results)

    def _explain(self, trigger: str, row) -> str:
        if trigger == "duplicate_payment":
            return (f"Same counterparty ({row['counterparty']}) and amount "
                    f"({row['amount']:.2f}) as another transaction within 3 days")
        if trigger == "round_number":
            return f"Suspiciously round amount ({row['amount']:.2f})"
        if trigger == "timing_anomaly":
            return f"Posted outside normal business hours/days ({row['_datetime']})"
        if trigger == "statistical_outlier":
            return f"Amount ({row['amount']:.2f}) is a statistical outlier for category '{row['category']}'"
        if trigger == "ml_anomaly":
            return "Unusual combination of features per anomaly-detection model"
        return trigger


@dataclass
class AgentReport:
    transactions: pd.DataFrame
    results: list

    def to_dataframe(self) -> pd.DataFrame:
        rows = []
        for r in self.results:
            tx = self.transactions.loc[r.index]
            rows.append({
                "date": tx["date"],
                "time": tx.get("time", ""),
                "doc_no": tx["doc_no"],
                "account": tx["account"],
                "counterparty": tx["counterparty"],
                "category": tx["category"],
                "amount": tx["amount"],
                "description": tx["description"],
                "risk_score": r.risk_score,
                "risk_level": r.risk_level,
                "triggers": ", ".join(r.triggers) if r.triggers else "",
                "explanation": r.explanation,
                "recommended_action": r.recommended_action,
            })
        return pd.DataFrame(rows)

    def flagged(self, min_level: str = "Medium") -> pd.DataFrame:
        order = {"Low": 0, "Medium": 1, "High": 2}
        df = self.to_dataframe()
        return df[df["risk_level"].map(order) >= order[min_level]].sort_values(
            "risk_score", ascending=False
        )

    def summary(self) -> dict:
        df = self.to_dataframe()
        return {
            "total_transactions": len(df),
            "high_risk": int((df["risk_level"] == "High").sum()),
            "medium_risk": int((df["risk_level"] == "Medium").sum()),
            "low_risk": int((df["risk_level"] == "Low").sum()),
            "flagged_total": int((df["risk_level"] != "Low").sum()),
        }

    def evaluate(self, ground_truth_col: str = "is_planted_anomaly", min_level: str = "Medium") -> dict:
        """If the dataset carries a ground-truth label (used only for
        testing/evaluation, never for detection itself), compute
        precision/recall/F1 of the agent's flags against it."""
        if ground_truth_col not in self.transactions.columns:
            return {}
        order = {"Low": 0, "Medium": 1, "High": 2}
        df = self.to_dataframe()
        df["_truth"] = self.transactions[ground_truth_col].astype(bool).values
        predicted_positive = df["risk_level"].map(order) >= order[min_level]
        actual_positive = df["_truth"]

        tp = int((predicted_positive & actual_positive).sum())
        fp = int((predicted_positive & ~actual_positive).sum())
        fn = int((~predicted_positive & actual_positive).sum())
        tn = int((~predicted_positive & ~actual_positive).sum())

        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0

        return {
            "true_positives": tp, "false_positives": fp,
            "false_negatives": fn, "true_negatives": tn,
            "precision": round(precision, 3), "recall": round(recall, 3),
            "f1_score": round(f1, 3),
        }
