"""Load the one data file and define the evaluation sets."""
import os

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.abspath(os.path.join(HERE, "..", "..", "data", "pages.csv.gz"))

TYPES = ["itemized_bill", "pro_forma_estimate", "payment_receipt", "visit_note", "discharge_summary", "procedure_report",
         "lab_or_imaging_result", "order_or_prescription", "insurance_or_claim", "referral_or_attendance_letter", "none"]
PROOF_TYPES = [t for t in TYPES if t != "none"]


def load(path=DATA):
    """Return the pages table. Missing or non-text OCR becomes an empty string, never an error."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"{path} not found. See README.md: the data file ships in the repo's data/ folder.")
    df = pd.read_csv(path, keep_default_na=False, dtype={"text": str})
    df["text"] = df.text.fillna("").astype(str)
    bad = set(df.label) - set(TYPES)
    if bad:
        raise ValueError(f"unexpected labels in data: {sorted(bad)}")
    return df


def eval_sets(df):
    """Name -> table, for one split. The same definitions are used for validation and test."""
    def sets(split):
        d = df[df.split == split]
        return {
            "public": d[d.source != "synthetic_ng"],
            "synthetic": d[d.source == "synthetic_ng"],
            "all": d,
        }
    return sets("train"), sets("val"), sets("test")


def external(df):
    """An outside check set: Project 1's synthetic medical benchmark. Never used for training or choosing models."""
    return df[df.split == "benchmark"]
