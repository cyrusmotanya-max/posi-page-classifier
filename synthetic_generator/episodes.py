"""Synthetic care episodes: the bundles PỌSI actually decides on.

    python synth/episodes.py [--episodes 500] [--workers 6] [--seed 7]

An episode is one patient's care at one assigned hospital, at the point PỌSI
decides whether to release the rest of the money. The funder has already
approved the total from the hospital's estimate; part of it may have been sent
upfront so care could start (any type of care can have an upfront amount). The
hospital then uploads proof of the complete care, the patient confirms, and
the AI's job is to check that proof before the secured remainder is released.

Each upload is filed under a claimed PỌSI category. About 70% of episodes are
clean. The rest carry exactly one planted problem:

  wrong_type        a page that proves nothing, filed as clinical evidence
  amount_mismatch   the bill total is more than 10% off the approved total
  date_outside      a document dated outside the care window
  wrong_facility    a document from a hospital other than the assigned one
  wrong_patient     a document naming someone else
  missing_signoff   a clinical document with no signature, stamp or named clinician
  duplicate         the same file uploaded twice under two categories
  estimate_as_bill  the hospital's estimate uploaded instead of the final bill;
                    estimates are not proof of care, so this is refused outright

An episode needs review exactly when it carries a problem (estimate_as_bill is
also marked refuse). The money at risk is the secured remainder: the approved
total minus anything already sent upfront. The final bill shows the full total,
with the upfront amount as already paid; that is not a mismatch.

Writes data/synthetic/episodes/images/<split>/*.jpg, episodes.csv (one row per
episode) and uploads.csv (one row per upload, with the claimed category).
Test episodes use only held-out layout "c" and held-out MTSamples notes.
"""

import argparse
import io
import multiprocessing as mp
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

import generate as G  # noqa: E402  (reuses the worker, notes and note split)

PROBLEMS = ["wrong_type", "amount_mismatch", "date_outside", "wrong_facility", "wrong_patient",
            "missing_signoff", "duplicate", "estimate_as_bill"]
PROBLEM_SHARE = [0.18, 0.18, 0.13, 0.13, 0.09, 0.09, 0.09, 0.11]   # analysis plan, section 3, plus the estimate case
REFUSE = {"estimate_as_bill"}
BAD_RATE = 0.30
UPFRONT_RATE = 0.4                      # share of episodes with any upfront amount
UPFRONT_SHARE = (0.1, 0.5)              # upfront amount as a share of the approved total
OUT = os.path.join(ROOT, "data", "synthetic", "episodes")

# Which clinical documents a provider uploads, by care package.
CLINICAL = {
    "cardiology_review": ["visit_note", "lab_or_imaging_result"],
    "general_visit": ["visit_note", "lab_or_imaging_result", "order_or_prescription"],
    "antenatal": ["visit_note", "lab_or_imaging_result"],
    "caesarean": ["procedure_report", "discharge_summary"],
    "appendicectomy": ["procedure_report", "discharge_summary"],
    "hernia_repair": ["procedure_report", "discharge_summary"],
    "delivery": ["discharge_summary", "visit_note"],
    "dialysis": ["visit_note", "lab_or_imaging_result"],
    "diabetes_review": ["visit_note", "lab_or_imaging_result", "order_or_prescription"],
    "malaria_admission": ["discharge_summary", "lab_or_imaging_result"],
    "back_pain": ["visit_note", "lab_or_imaging_result"],
    "head_injury": ["discharge_summary", "lab_or_imaging_result"],
}
CLAIM = {  # the dropdown category an honest uploader picks for each type
    "itemized_bill": "PROVIDER_ITEMIZED_INVOICE_OR_RECEIPT",
    "pro_forma_estimate": "PROVIDER_ITEMIZED_INVOICE_OR_RECEIPT",
    "visit_note": "PROVIDER_CLINICAL_SUMMARY_SIGNED_DATED",
    "discharge_summary": "PROVIDER_CLINICAL_SUMMARY_SIGNED_DATED",
    "procedure_report": "PROVIDER_CLINICAL_SUMMARY_SIGNED_DATED",
    "lab_or_imaging_result": "PROVIDER_EXTERNAL_REFERENCE_CLAIM_RX_LAB",
    "order_or_prescription": "PROVIDER_EXTERNAL_REFERENCE_CLAIM_RX_LAB",
    "insurance_or_claim": "PROVIDER_EXTERNAL_REFERENCE_CLAIM_RX_LAB",
    "referral_or_attendance_letter": "PROVIDER_FACILITY_LETTERHEAD_DOCUMENT",
    "payment_receipt": "RECIPIENT_UPLOAD_RECEIPT_PRESCRIPTION_SLIP",
}


def plan(n, seed):
    rng = random.Random(seed)
    eps = []
    for i in range(n):
        split = "test" if i < int(n * G.TEST_SHARE) else ("val" if rng.random() < G.VAL_SHARE else "train")
        problem = rng.choices(PROBLEMS, PROBLEM_SHARE)[0] if rng.random() < BAD_RATE else None
        eps.append(dict(episode_id=f"ep_{i:04d}", split=split, variant_pool="c" if split == "test" else "ab",
                        problem=problem, seed=rng.randint(0, 2**31)))
    return eps


def build_episode(ep):
    import world as W
    import bills as B
    import clinical as C
    import admin as A
    import degrade as D
    from PIL import Image

    rng = random.Random(ep["seed"])
    variant = lambda: "c" if ep["variant_pool"] == "c" else rng.choice(["a", "b"])
    kind = rng.choices(["large_private", "small_clinic", "government"], [0.45, 0.35, 0.2])[0]
    facility = W.facility(rng, kind)
    doctor = W.clinician(rng)
    package = rng.choice(list(CLINICAL))
    upfront = round(rng.uniform(*UPFRONT_SHARE), 2) if rng.random() < UPFRONT_RATE else 0.0
    request = date(2026, 1, 1) + timedelta(days=rng.randint(0, 280))
    window_end = request + timedelta(days=30)
    service = request + timedelta(days=rng.randint(1, 20))
    problem = ep["problem"]

    clinical_types = CLINICAL[package]
    note_type = next((t for t in clinical_types if t in ("visit_note", "discharge_summary", "procedure_report")), None)
    note_text, sex = G._pick_note(rng, note_type, ep["split"]) if note_type else (None, None)
    name, _ = W.person(rng)
    patient = dict(name=name, sex=sex or rng.choice("MF"), age=rng.randint(18, 82), phone=W.phone(rng))

    # ---- the honest document list
    docs = []   # dicts: doc_type, role, claim, and build overrides
    docs.append(dict(doc_type="itemized_bill", role="provider"))
    for t in clinical_types:
        docs.append(dict(doc_type=t, role="provider"))
    if rng.random() < 0.3:
        docs.append(dict(doc_type=rng.choice(["referral_or_attendance_letter", "insurance_or_claim"]), role="provider"))
    docs.append(dict(doc_type="payment_receipt", role="patient"))
    for d in docs:
        d.update(claim=CLAIM[d["doc_type"]], facility=facility, patient=patient, date=service, signoff=None)

    # ---- plant the problem
    target = None
    clinical_idx = [i for i, d in enumerate(docs) if d["doc_type"] in ("visit_note", "discharge_summary", "procedure_report",
                                                                         "lab_or_imaging_result", "order_or_prescription")]
    if problem == "wrong_type":
        # A page that proves nothing, filed as clinical evidence (analysis plan).
        target = rng.choice(clinical_idx or [len(docs) - 1])
        docs[target]["doc_type_actual"] = "none"
    elif problem == "date_outside":
        target = rng.choice(clinical_idx or [0])
        docs[target]["date"] = rng.choice([request - timedelta(days=rng.randint(20, 200)),
                                           window_end + timedelta(days=rng.randint(10, 120))])
    elif problem == "wrong_facility":
        target = rng.randrange(len(docs))
        other = W.facility(rng, kind)
        while other.name == facility.name:
            other = W.facility(rng, kind)
        docs[target]["facility"] = other
    elif problem == "wrong_patient":
        target = rng.randrange(len(docs))
        n2, _ = W.person(rng)
        docs[target]["patient"] = dict(patient, name=n2)
    elif problem == "missing_signoff":
        target = rng.choice(clinical_idx or [0])
        docs[target]["signoff"] = False
    elif problem == "duplicate":
        target = rng.choice(clinical_idx or [0])
    elif problem == "estimate_as_bill":
        target = 0                                   # the bill slot, filed as a bill
        docs[0]["doc_type_actual"] = "pro_forma_estimate"

    # ---- render
    page = G._W["page"]
    rows, bill_total = [], None
    for k, d in enumerate(docs):
        t = d.get("doc_type_actual", d["doc_type"])
        v, f, p, dt = variant(), d["facility"], d["patient"], d["date"]
        if t == "none":
            html, truth = A.not_proof(rng, f, p, dt, v, kind=rng.choice(["blank_letterhead", "blank_page", "leaflet",
                                                                          "tariff", "registration_form", "consent_form"]))
        elif t in ("itemized_bill", "pro_forma_estimate"):
            fam = rng.choice([x for x in B.FAMILIES if x != "pharmacy"])
            html, truth = B.build(rng, f, p, doctor, dt, package, fam, v, pro_forma=(t == "pro_forma_estimate"),
                                  signoff=d["signoff"], paid_fraction=upfront)
            bill_total = truth["total"]
        elif t == "payment_receipt":
            html, truth = A.receipt(rng, f, p, dt, bill_total or W.price(rng, 20000, 900000), v, signoff=d["signoff"])
        elif t == "lab_or_imaging_result":
            html, truth = C.lab_result(rng, f, p, doctor, dt, v, signoff=d["signoff"])
        elif t == "order_or_prescription":
            html, truth = C.prescription(rng, f, p, doctor, dt, v, signoff=d["signoff"])
        elif t == "insurance_or_claim":
            html, truth = A.claim_form(rng, f, p, doctor, dt, 0, v, signoff=d["signoff"])
        elif t == "referral_or_attendance_letter":
            html, truth = A.letter(rng, f, p, doctor, dt, v, signoff=d["signoff"])
        else:
            html, truth = C.narrative(rng, t, note_text, f, p, doctor, dt, v, signoff=d["signoff"])
        page.set_content(html)
        page.wait_for_timeout(60)
        img, mode, strength = D.degrade(Image.open(io.BytesIO(page.screenshot(full_page=True))), rng)
        rel = os.path.join("images", ep["split"], f"{ep['episode_id']}_{k}.jpg")
        out = os.path.join(OUT, rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        img.save(out, "JPEG", quality=88)
        elements = truth.pop("elements")
        truth.pop("layout", None)
        rows.append(dict(episode_id=ep["episode_id"], upload=k, role=d["role"], claimed=d["claim"],
                         claimed_type=d["doc_type"], true_type=t, file=os.path.join("synthetic", "episodes", rel),
                         facility=f.name, patient=p["name"], date_of_service=truth.get("date_of_service"),
                         total=truth.get("total"), signed=truth["signed"], stamped=truth["stamped"],
                         variant=v, capture=mode, capture_strength=strength, planted=(k == target),
                         **{f"has_{a}": b for a, b in elements.items()}))
    if problem == "duplicate":
        dup = dict(rows[target], upload=len(rows), planted=True,
                   claimed=rng.choice([c for c in set(CLAIM.values()) if c != rows[target]["claimed"] and c.startswith("PROVIDER")]))
        dup["claimed_type"] = next(t for t, c in CLAIM.items() if c == dup["claimed"])
        rows.append(dup)

    # ---- the approved total, the upfront amount, and the amount mismatch
    total = bill_total or 0.0
    if problem == "amount_mismatch":
        approved = round(total / rng.uniform(1.15, 1.8), -2)        # bill well above what was approved
        rows[0]["planted"] = True
    else:
        approved = round(total * rng.uniform(0.97, 1.08), -2)       # within tolerance
    sent_upfront = round(approved * upfront, -2)
    remainder = approved - sent_upfront
    episode = dict(episode_id=ep["episode_id"], split=ep["split"], package=package,
                   facility=facility.name, facility_kind=facility.kind, patient=patient["name"],
                   doctor=doctor["name"], request_date=request.isoformat(), window_end=window_end.isoformat(),
                   approved_total=approved, upfront_sent=sent_upfront, secured_remainder=remainder,
                   bill_total=total, problem=problem or "none", needs_review=problem is not None,
                   refuse=problem in REFUSE, money_at_risk=remainder if problem else 0.0,
                   n_uploads=len(rows))
    return episode, rows


def run_chunk(eps):
    if not G._W:
        G._init()
    out = []
    for e in eps:
        try:
            out.append(build_episode(e))
        except Exception as ex:
            out.append(({**e, "error": repr(ex)}, []))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episodes", type=int, default=500)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    import pandas as pd
    eps = plan(args.episodes, args.seed)
    chunks = [eps[i::args.workers * 3] for i in range(args.workers * 3)]
    episodes, uploads = [], []
    with ProcessPoolExecutor(args.workers, mp_context=mp.get_context("spawn")) as pool:
        for fut in as_completed([pool.submit(run_chunk, c) for c in chunks]):
            for e, r in fut.result():
                episodes.append(e)
                uploads += r
            print(f"  {len(episodes)}/{len(eps)} episodes", flush=True)
    E = pd.DataFrame(episodes).sort_values("episode_id")
    U = pd.DataFrame(uploads).sort_values(["episode_id", "upload"])
    E.to_csv(os.path.join(OUT, "episodes.csv"), index=False)
    U.to_csv(os.path.join(OUT, "uploads.csv"), index=False)
    print(f"{len(E)} episodes, {len(U)} uploads, errors: {E['error'].notna().sum() if 'error' in E else 0}")
    print(E.groupby(["split", "problem"]).size().unstack(fill_value=0))


if __name__ == "__main__":
    main()
