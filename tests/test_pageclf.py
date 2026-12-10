"""Run:  python -m pytest -q      (takes a few seconds; trains only a tiny model)"""
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from pageclf import data as D, models as M, rules as R  # noqa: E402
from pageclf.predict import classify_page  # noqa: E402


@pytest.fixture(scope="module")
def df():
    return D.load()


def test_data_shape_and_labels(df):
    assert len(df) == 16457
    assert set(df.label) <= set(D.TYPES)
    assert df.text.map(lambda s: isinstance(s, str)).all()


def test_splits_do_not_share_pages(df):
    ids = {s: set(df[df.split == s].doc_id) for s in df.split.unique()}
    for a in ids:
        for b in ids:
            if a < b:
                assert not ids[a] & ids[b]


def test_synthetic_test_uses_layouts_never_trained_on(df):
    syn = df[df.source == "synthetic_ng"]
    assert set(syn[syn.split == "test"].variant) == {"c"}
    assert "c" not in set(syn[syn.split.isin(["train", "val"])].variant)


def test_benchmark_is_never_in_training(df):
    assert set(df[df.source == "medical_benchmark"].split) == {"benchmark"}


def test_keyword_rules_basic_and_safe():
    k = R.KeywordRules()
    out = k.predict(["INVOICE no 12 qty unit price subtotal", "Discharge summary: patient discharged after admission", "", None, "zzz"])
    assert out[0] == "itemized_bill" and out[1] == "discharge_summary" and out[2] == "none" and out[3] == "none" and out[4] == "none"


def test_trust_the_uploader_is_right_for_proof_and_random_for_none():
    t = R.TrustTheUploader(seed=1)
    p = t.predict_with_labels(["visit_note", "none", "none", "payment_receipt"])
    assert p[0] == "visit_note" and p[3] == "payment_receipt" and "none" not in set(p)


@pytest.fixture(scope="module")
def tiny(df):
    d = df[(df.split == "train") & (df.source == "synthetic_ng")].sample(600, random_state=0)
    m = M.candidates()["TF-IDF words + logistic regression"](10)
    m.fit(d.text, d.label)
    return m


@pytest.mark.parametrize("bad", [None, "", "   ", 12345, ["a list"], float("nan"), "ok"])
def test_classify_page_never_raises_and_abstains_on_unusable_input(tiny, bad):
    r = classify_page(tiny, bad)
    assert r["label"] == "unreadable"


def test_classify_page_handles_huge_and_garbage_text(tiny):
    assert classify_page(tiny, "invoice " * 50000)["label"] != ""
    assert classify_page(tiny, "\x00\x01 ??? ### !!!")["label"] in set(D.TYPES) | {"needs_review", "unreadable"}


def test_low_confidence_is_sent_to_review(tiny):
    r = classify_page(tiny, "alpha beta gamma delta epsilon", threshold=0.999)
    assert r["label"] == "needs_review"


def test_clear_page_is_classified(tiny):
    r = classify_page(tiny, "Discharge Summary. Patient was admitted and discharged home in stable condition. Diagnosis and plan below.", 0.3)
    assert r["label"] in {"discharge_summary", "needs_review"}
