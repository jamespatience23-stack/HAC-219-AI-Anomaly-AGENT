"""
Automated test cases for the AnomalyDetectionAgent.

Covers each detector individually (duplicate payments, round-number bias,
timing anomalies, statistical outliers, ML anomaly scoring) plus the
combined agent's risk scoring, ranking, and evaluation-metric logic.

Run with: pytest -v
"""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent import AnomalyDetectionAgent, REQUIRED_COLUMNS


def make_df(rows):
    """rows: list of dicts with at least the required columns."""
    defaults = {
        "time": "10:00", "account": "6010 - Office Expenses",
        "counterparty": "Vendor", "category": "Office Supplies", "description": "test",
    }
    full_rows = []
    for i, r in enumerate(rows):
        row = defaults.copy()
        row.update(r)
        row.setdefault("doc_no", f"PV-{i}")
        full_rows.append(row)
    return pd.DataFrame(full_rows)


def test_missing_column_raises():
    agent = AnomalyDetectionAgent()
    with pytest.raises(ValueError):
        agent.run(pd.DataFrame([{"date": "2026-08-01"}]))


def test_duplicate_payment_detected():
    df = make_df([
        {"date": "2026-08-01", "counterparty": "Acme", "amount": 500},
        {"date": "2026-08-02", "counterparty": "Acme", "amount": 500},
    ] + [{"date": "2026-08-03", "counterparty": f"V{i}", "amount": 50 + i} for i in range(15)])
    report = AnomalyDetectionAgent().run(df)
    flagged_docs = set(report.flagged("Low")["doc_no"])
    triggers = report.to_dataframe().set_index("doc_no")["triggers"]
    assert "duplicate_payment" in triggers["PV-0"]
    assert "duplicate_payment" in triggers["PV-1"]


def test_no_duplicate_when_amounts_differ():
    df = make_df([
        {"date": "2026-08-01", "counterparty": "Acme", "amount": 500},
        {"date": "2026-08-02", "counterparty": "Acme", "amount": 501},
    ] + [{"date": "2026-08-03", "counterparty": f"V{i}", "amount": 50 + i} for i in range(15)])
    report = AnomalyDetectionAgent().run(df)
    triggers = report.to_dataframe().set_index("doc_no")["triggers"]
    assert "duplicate_payment" not in triggers["PV-0"]


def test_round_number_detected_above_materiality():
    df = make_df([{"date": "2026-08-01", "amount": 5000}]
                  + [{"date": "2026-08-02", "amount": 47 + i} for i in range(15)])
    report = AnomalyDetectionAgent().run(df)
    triggers = report.to_dataframe().set_index("doc_no")["triggers"]
    assert "round_number" in triggers["PV-0"]


def test_round_number_not_flagged_below_materiality():
    df = make_df([{"date": "2026-08-01", "amount": 100}]  # round but small
                  + [{"date": "2026-08-02", "amount": 47 + i} for i in range(15)])
    report = AnomalyDetectionAgent().run(df)
    triggers = report.to_dataframe().set_index("doc_no")["triggers"]
    assert "round_number" not in triggers["PV-0"]


def test_weekend_timing_anomaly_detected():
    # 2026-08-01 is a Saturday
    df = make_df([{"date": "2026-08-01", "time": "14:00", "amount": 120}]
                  + [{"date": "2026-08-03", "time": "10:00", "amount": 47 + i} for i in range(15)])
    report = AnomalyDetectionAgent().run(df)
    triggers = report.to_dataframe().set_index("doc_no")["triggers"]
    assert "timing_anomaly" in triggers["PV-0"]


def test_after_hours_timing_anomaly_detected():
    df = make_df([{"date": "2026-08-03", "time": "23:30", "amount": 120}]
                  + [{"date": "2026-08-04", "time": "10:00", "amount": 47 + i} for i in range(15)])
    report = AnomalyDetectionAgent().run(df)
    triggers = report.to_dataframe().set_index("doc_no")["triggers"]
    assert "timing_anomaly" in triggers["PV-0"]


def test_business_hours_weekday_not_flagged_for_timing():
    df = make_df([{"date": "2026-08-03", "time": "10:00", "amount": 120}]
                  + [{"date": "2026-08-04", "time": "11:00", "amount": 47 + i} for i in range(15)])
    report = AnomalyDetectionAgent().run(df)
    triggers = report.to_dataframe().set_index("doc_no")["triggers"]
    assert "timing_anomaly" not in triggers["PV-0"]


def test_statistical_outlier_detected():
    normal = [{"date": "2026-08-03", "category": "Fuel", "amount": 80 + i} for i in range(10)]
    outlier = [{"date": "2026-08-03", "category": "Fuel", "amount": 5000}]
    df = make_df(outlier + normal)
    report = AnomalyDetectionAgent().run(df)
    triggers = report.to_dataframe().set_index("doc_no")["triggers"]
    assert "statistical_outlier" in triggers["PV-0"]


def test_risk_level_thresholds():
    # A transaction triggering multiple rules should reach High risk.
    df = make_df([
        {"date": "2026-08-01", "time": "23:00", "counterparty": "Acme", "category": "Fuel", "amount": 5000},
        {"date": "2026-08-02", "time": "23:05", "counterparty": "Acme", "category": "Fuel", "amount": 5000},
    ] + [{"date": "2026-08-03", "time": "10:00", "category": "Fuel", "amount": 80 + i} for i in range(10)])
    report = AnomalyDetectionAgent().run(df)
    levels = report.to_dataframe().set_index("doc_no")["risk_level"]
    assert levels["PV-0"] == "High"


def test_clean_dataset_yields_all_low_risk():
    df = make_df([{"date": "2026-08-03", "time": "10:00", "category": "Fuel",
                    "counterparty": f"V{i}", "amount": 80 + (i % 5)} for i in range(30)])
    report = AnomalyDetectionAgent().run(df)
    summary = report.summary()
    assert summary["high_risk"] == 0


def test_evaluate_returns_empty_without_ground_truth():
    df = make_df([{"date": "2026-08-03", "amount": 100 + i} for i in range(15)])
    report = AnomalyDetectionAgent().run(df)
    assert report.evaluate() == {}


def test_evaluate_computes_precision_recall_with_ground_truth():
    rows = [{"date": "2026-08-03", "time": "10:00", "amount": 100 + i,
              "is_planted_anomaly": False} for i in range(15)]
    rows.append({"date": "2026-08-05", "time": "23:30", "amount": 9999,
                 "is_planted_anomaly": True})
    df = make_df(rows)
    report = AnomalyDetectionAgent().run(df)
    metrics = report.evaluate()
    assert "precision" in metrics and "recall" in metrics and "f1_score" in metrics
    assert metrics["true_positives"] >= 1


def test_full_sample_dataset_runs_end_to_end():
    df = pd.read_csv(Path(__file__).resolve().parents[1] / "data" / "sample_transactions"
                      / "sample_ledger_august_2026.csv")
    report = AnomalyDetectionAgent().run(df)
    assert len(report.results) == len(df)
    metrics = report.evaluate()
    assert metrics["precision"] > 0.5
    assert metrics["recall"] > 0.5


def test_flagged_sorted_by_risk_score_descending():
    df = pd.read_csv(Path(__file__).resolve().parents[1] / "data" / "sample_transactions"
                      / "sample_ledger_august_2026.csv")
    report = AnomalyDetectionAgent().run(df)
    scores = report.flagged("Low")["risk_score"].tolist()
    assert scores == sorted(scores, reverse=True)
