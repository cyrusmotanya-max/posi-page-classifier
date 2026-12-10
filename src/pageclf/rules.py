"""The two non-AI approaches.

1. TrustTheUploader: believe the category the uploader picked in the dropdown. This is how a simple platform works today.
2. KeywordRules: a hand-written list of words per document type, scored by how many appear on the page.

KeywordRules was written from domain knowledge, then adjusted once after looking at errors on the TRAINING split only.
The validation and test splits were not used to write or change it.
"""
import re

import numpy as np

from .data import PROOF_TYPES, TYPES

KEYWORDS = {
    "pro_forma_estimate": ["pro forma", "proforma", "pro-forma", "estimate", "estimated", "quotation", "quote", "provisional"],
    "itemized_bill": ["invoice", "itemized", "itemised", "bill", "qty", "quantity", "unit price", "amount due", "subtotal",
                      "sub total", "balance due", "charges"],
    "payment_receipt": ["receipt", "payment received", "paid", "change", "cash", "thank you", "received from", "pos"],
    "discharge_summary": ["discharge", "discharged", "admission", "admitted", "length of stay"],
    "procedure_report": ["procedure", "operative", "operation", "surgeon", "anaesthesia", "anesthesia", "findings", "incision"],
    "lab_or_imaging_result": ["laboratory", "specimen", "reference range", "result", "x-ray", "xray", "ultrasound", "radiology",
                              "haemoglobin", "hemoglobin", "wbc", "mri", "ct scan", "imaging"],
    "order_or_prescription": ["prescription", "rx", "dispense", "tablet", "tablets", "capsule", "sig", "request form", "order"],
    "insurance_or_claim": ["claim", "insurer", "insurance", "policy", "hmo", "nhis", "member id", "beneficiary", "authorisation",
                           "authorization"],
    "referral_or_attendance_letter": ["referral", "referred", "refer", "attendance", "to whom it may concern", "attended",
                                      "excuse", "letter"],
    "visit_note": ["chief complaint", "history of present illness", "assessment", "plan", "consultation", "vitals", "soap",
                   "complaint", "examination", "diagnosis"],
}
ORDER = list(KEYWORDS)           # earlier types win ties


def _count(text, words):
    t = " " + re.sub(r"[^a-z0-9\- ]+", " ", text.lower()) + " "
    return sum(1 for w in words if f" {w} " in t or (len(w) > 4 and w in t))


class KeywordRules:
    name = "Keyword rules (no AI)"

    def predict(self, texts):
        out = []
        for t in texts:
            t = t if isinstance(t, str) else ""
            scores = [_count(t, KEYWORDS[k]) for k in ORDER]
            out.append("none" if max(scores) == 0 else ORDER[int(np.argmax(scores))])
        return np.array(out)


class TrustTheUploader:
    """Predict whatever the uploader claimed. We have no real claims for public data, so, as in Project 1, we simulate them:
    an honest uploader labels a proof document correctly; for a page that is not proof the uploader claims a random proof type."""
    name = "Trust the uploader (no AI)"

    def __init__(self, seed=0):
        self.seed = seed

    def predict_with_labels(self, labels):
        rng = np.random.default_rng(self.seed)
        return np.array([rng.choice(PROOF_TYPES) if y == "none" else y for y in labels])
