"""
Generates a simulated transaction ledger with deliberately planted
anomalies and a hidden ground-truth label, used for both the sample
dataset shipped with the app and for evaluating detection accuracy
(precision/recall/F1) in the capstone report.

Run: python3 generate_sample_data.py
Output: data/sample_transactions/sample_ledger_august_2026.csv
"""
import random
import pandas as pd

random.seed(42)

CATEGORIES = {
    "Office Supplies": (40, 15),
    "Travel": (350, 120),
    "Utilities": (600, 80),
    "Professional Fees": (900, 300),
    "Marketing": (450, 200),
    "IT Software": (250, 90),
    "Repairs & Maintenance": (300, 150),
    "Fuel": (80, 25),
}
VENDORS = [
    "Harare Stationers", "Zim Travel Co", "ZESA Holdings", "Chikwanha Legal Associates",
    "BrightAds Marketing", "CloudSoft Zimbabwe", "FixIt Maintenance", "Puma Energy",
    "Mutare Wholesalers", "PowerTech Solutions", "City Print Shop", "Delta Logistics",
]
ACCOUNTS = {
    "Office Supplies": "6010 - Office Expenses",
    "Travel": "6020 - Travel & Entertainment",
    "Utilities": "6030 - Utilities",
    "Professional Fees": "6040 - Professional Fees",
    "Marketing": "6050 - Marketing & Advertising",
    "IT Software": "6060 - IT & Software",
    "Repairs & Maintenance": "6070 - Repairs & Maintenance",
    "Fuel": "6080 - Fuel & Transport",
}

rows = []
doc_counter = 1000


def add_row(date, time, category, vendor, amount, note="", planted=False, anomaly_type=""):
    global doc_counter
    doc_counter += 1
    rows.append({
        "date": date, "time": time, "doc_no": f"PV-{doc_counter}",
        "account": ACCOUNTS[category], "counterparty": vendor, "category": category,
        "amount": round(amount, 2), "description": note or f"{category} - {vendor}",
        "is_planted_anomaly": planted, "anomaly_type": anomaly_type,
    })


# ---- Normal transactions: business days, business hours, realistic amounts ----
days_in_month = list(range(1, 29))  # August 2026 (28 days used for simplicity)
for _ in range(170):
    category = random.choice(list(CATEGORIES.keys()))
    mean, sd = CATEGORIES[category]
    vendor = random.choice(VENDORS)
    day = random.choice(days_in_month)
    hour = random.randint(8, 17)
    minute = random.choice([0, 15, 30, 45])
    amount = max(5, random.gauss(mean, sd))
    add_row(f"2026-08-{day:02d}", f"{hour:02d}:{minute:02d}", category, vendor, amount)

# ---- Planted anomaly 1: duplicate payments (5 pairs) ----
dup_specs = [
    ("Office Supplies", "Harare Stationers", 245.50, 3, 5),
    ("IT Software", "CloudSoft Zimbabwe", 1180.00, 10, 11),
    ("Travel", "Zim Travel Co", 620.75, 14, 16),
    ("Marketing", "BrightAds Marketing", 890.00, 20, 21),
    ("Repairs & Maintenance", "FixIt Maintenance", 410.25, 24, 25),
]
for category, vendor, amount, d1, d2 in dup_specs:
    add_row(f"2026-08-{d1:02d}", "10:30", category, vendor, amount,
            note="Payment (see also duplicate)", planted=True, anomaly_type="duplicate_payment")
    add_row(f"2026-08-{d2:02d}", "11:00", category, vendor, amount,
            note="Payment (duplicate of earlier invoice)", planted=True, anomaly_type="duplicate_payment")

# ---- Planted anomaly 2: round-number bias (4 rows) ----
round_specs = [
    ("Office Supplies", "Harare Stationers", 5000.00, 6),
    ("Professional Fees", "Chikwanha Legal Associates", 10000.00, 12),
    ("Marketing", "BrightAds Marketing", 3000.00, 18),
    ("Fuel", "Puma Energy", 1500.00, 22),
]
for category, vendor, amount, d in round_specs:
    add_row(f"2026-08-{d:02d}", "13:00", category, vendor, amount,
            note="Estimated amount pending final invoice", planted=True, anomaly_type="round_number")

# ---- Planted anomaly 3: timing anomalies (weekend/after-hours) (4 rows) ----
# August 2026: 1st is a Saturday, 2nd Sunday, 8th Saturday, 9th Sunday
timing_specs = [
    ("Professional Fees", "Chikwanha Legal Associates", 780.00, "2026-08-01", "14:20"),  # Saturday
    ("IT Software", "CloudSoft Zimbabwe", 320.00, "2026-08-09", "10:00"),                # Sunday
    ("Marketing", "BrightAds Marketing", 560.00, "2026-08-13", "23:40"),                 # after-hours weekday
    ("Repairs & Maintenance", "FixIt Maintenance", 275.00, "2026-08-15", "05:15"),        # after-hours weekday
]
for category, vendor, amount, date, time in timing_specs:
    add_row(date, time, category, vendor, amount, note="Manually posted entry",
            planted=True, anomaly_type="timing_anomaly")

# ---- Planted anomaly 4: statistical outliers (way above category norm) (4 rows) ----
outlier_specs = [
    ("Office Supplies", "Harare Stationers", 2200.00, 7),
    ("Fuel", "Puma Energy", 900.00, 11),
    ("Travel", "Zim Travel Co", 3800.00, 17),
    ("IT Software", "CloudSoft Zimbabwe", 2600.00, 23),
]
for category, vendor, amount, d in outlier_specs:
    add_row(f"2026-08-{d:02d}", "15:45", category, vendor, amount,
            note="Unusually large amount for this category", planted=True, anomaly_type="statistical_outlier")

# ---- Planted anomaly 5: multivariate anomalies only an ML model would catch ----
# Individually plausible amount/time, but a rare vendor-category-timing combination.
ml_specs = [
    ("Professional Fees", "Delta Logistics", 340.00, "2026-08-19", "16:50"),
    ("Utilities", "Mutare Wholesalers", 610.00, "2026-08-21", "09:10"),
    ("Marketing", "City Print Shop", 470.00, "2026-08-26", "16:00"),
]
for category, vendor, amount, date, time in ml_specs:
    add_row(date, time, category, vendor, amount,
            note="Unusual vendor for this expense category", planted=True, anomaly_type="ml_multivariate")

df = pd.DataFrame(rows)
df = df.sample(frac=1, random_state=42).reset_index(drop=True)  # shuffle rows
out_path = "data/sample_transactions/sample_ledger_august_2026.csv"
df.to_csv(out_path, index=False)
print(f"Wrote {len(df)} rows ({df['is_planted_anomaly'].sum()} planted anomalies) to {out_path}")
