"""Generate the synthetic Nigerian document set.

    python synth/generate.py [--per-type 500] [--workers 6] [--seed 2026]

Writes data/synthetic/images/<split>/<doc_id>.jpg and data/synthetic/manifest.csv.
Every document is rebuilt from (seed, doc_id), so the whole set can be deleted
and regenerated identically.

Splits:
  test    layout variant "c" only, which never appears in train or val, and
          MTSamples notes reserved for test, so no note text crosses over
  train   variants "a" and "b", 80%
  val     variants "a" and "b", 20%
"""

import argparse
import hashlib
import io
import json
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import date, timedelta
import multiprocessing as mp

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

TYPES = ["itemized_bill", "pro_forma_estimate", "payment_receipt", "visit_note", "discharge_summary",
         "procedure_report", "lab_or_imaging_result", "order_or_prescription", "insurance_or_claim",
         "referral_or_attendance_letter", "none"]
TEST_SHARE = 0.2      # of each type, built from held-out layouts
VAL_SHARE = 0.2       # of the rest

# ---------------------------------------------------------------- planning


def note_split(key):
    """Fixed split for an MTSamples note: about 20% of notes are test-only."""
    return "test" if int(hashlib.md5(key.encode()).hexdigest(), 16) % 5 == 0 else "train"


def plan(per_type, seed):
    rng = random.Random(seed)
    jobs = []
    for t in TYPES:
        n_test = int(per_type * TEST_SHARE)
        for i in range(per_type):
            if i < n_test:
                variant, split = "c", "test"
            else:
                variant = rng.choice(["a", "b"])
                split = "val" if rng.random() < VAL_SHARE else "train"
            jobs.append(dict(doc_id=f"syn_{t}_{i:04d}", doc_type=t, variant=variant, split=split,
                             seed=rng.randint(0, 2**31)))
    return jobs


# ---------------------------------------------------------------- worker

_W = {}


def _init():
    import pandas as pd
    from playwright.sync_api import sync_playwright
    import label_map as L
    from clinical import note_sex
    notes = L.label_mtsamples(pd.read_csv(os.path.join(ROOT, "data", "raw", "mtsamples", "mtsamples.csv")))
    notes["split"] = [note_split(k) for k in notes.transcription.str.strip().str.lower()]
    notes["sex"] = [note_sex(t) for t in notes.transcription]
    _W["notes"] = notes
    _W["pw"] = sync_playwright().start()
    _W["browser"] = _W["pw"].chromium.launch(channel="chrome", headless=True)
    _W["page"] = _W["browser"].new_page(viewport={"width": 780, "height": 1010}, device_scale_factor=1.3)


def _pick_note(rng, label, split):
    n = _W["notes"]
    pool = n[(n.label == label) & (n.split == ("test" if split == "test" else "train"))]
    row = pool.iloc[rng.randrange(len(pool))]
    # A note whose sex is unclear has sex NaN, which is truthy; return None so
    # the caller draws one instead of printing 'nan'.
    return row.transcription, (row.sex if isinstance(row.sex, str) else None)


def build_one(job):
    import world as W
    import bills as B
    import clinical as C
    import admin as A

    rng = random.Random(job["seed"])
    t, v, split = job["doc_type"], job["variant"], job["split"]
    service_date = date(2026, 1, 1) + timedelta(days=rng.randint(0, 300))
    kind = rng.choices(["large_private", "small_clinic", "government"], [0.45, 0.35, 0.2])[0]
    doctor = W.clinician(rng)
    note, sex = None, None
    if t in ("visit_note", "discharge_summary", "procedure_report") or \
            (t == "lab_or_imaging_result" and rng.random() < 0.5) or \
            (t == "referral_or_attendance_letter" and rng.random() < 0.3):
        note, sex = _pick_note(rng, t, split)
    name, _ = W.person(rng)
    patient = dict(name=name, sex=sex or rng.choice("MF"), age=rng.randint(18, 82), phone=W.phone(rng))

    if t in ("itemized_bill", "pro_forma_estimate"):
        fams = B.FAMILIES if t == "itemized_bill" else [f for f in B.FAMILIES if f != "pharmacy"]
        fam = rng.choice(fams)
        f = W.facility(rng, "pharmacy" if fam == "pharmacy" else kind)
        html, truth = B.build(rng, f, patient, doctor, service_date, rng.choice(list(W.PACKAGES)), fam, v,
                              pro_forma=(t == "pro_forma_estimate"))
    else:
        f = W.facility(rng, kind)
        if t == "payment_receipt":
            html, truth = A.receipt(rng, f, patient, service_date, W.price(rng, 5000, 1500000), v)
        elif t == "lab_or_imaging_result" and note is None:
            html, truth = C.lab_result(rng, f, patient, doctor, service_date, v)
        elif t in ("visit_note", "discharge_summary", "procedure_report", "lab_or_imaging_result"):
            html, truth = C.narrative(rng, t, note, f, patient, doctor, service_date, v)
        elif t == "order_or_prescription":
            build = C.prescription if rng.random() < 0.5 else C.lab_request
            html, truth = build(rng, f, patient, doctor, service_date, v)
        elif t == "insurance_or_claim":
            html, truth = A.claim_form(rng, f, patient, doctor, service_date, 0, v)
        elif t == "referral_or_attendance_letter":
            sections = None
            if note is not None:
                sections = C.clean_note(note, rng, patient, doctor, service_date, lambda d: d.strftime("%d/%m/%Y"))
            html, truth = A.letter(rng, f, patient, doctor, service_date, v, mtsample=sections)
        else:
            html, truth = A.not_proof(rng, f, patient, service_date, v)

    import degrade as G
    from PIL import Image
    pg = _W["page"]
    pg.set_content(html)
    pg.wait_for_timeout(60)
    clean = Image.open(io.BytesIO(pg.screenshot(full_page=True)))
    img, mode, strength = G.degrade(clean, rng)

    rel = os.path.join("images", split, f"{job['doc_id']}.jpg")
    out = os.path.join(ROOT, "data", "synthetic", rel)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    img.save(out, "JPEG", quality=88)

    elements = truth.pop("elements")
    lay = truth.pop("layout")
    assert truth["doc_type"] == t, (truth["doc_type"], t)
    import layout as LY
    return {**job, "file": rel, "capture": mode, "capture_strength": strength,
            **{f"lay_{k}": lay[k] for k in LY.POOLS}, "check_group": LY.check_group(truth["family"], lay),
            **{k: truth.get(k) for k in ("family", "facility", "facility_kind", "patient", "date_of_service",
                                          "total", "signed", "stamped", "title")},
            **{f"has_{k}": v for k, v in elements.items()}, "width": img.width, "height": img.height}


def run_chunk(jobs):
    if not _W:
        _init()
    out = []
    for j in jobs:
        try:
            out.append(build_one(j))
        except Exception as e:  # record and continue
            out.append({**j, "error": repr(e)})
    return out


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-type", type=int, default=500)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--seed", type=int, default=2026)
    args = ap.parse_args()

    import pandas as pd
    jobs = plan(args.per_type, args.seed)
    chunks = [jobs[i::args.workers * 4] for i in range(args.workers * 4)]
    rows = []
    ctx = mp.get_context("spawn")
    with ProcessPoolExecutor(args.workers, mp_context=ctx) as pool:
        for k, fut in enumerate(as_completed([pool.submit(run_chunk, c) for c in chunks]), 1):
            rows += fut.result()
            print(f"  {len(rows)}/{len(jobs)} documents", flush=True)

    man = pd.DataFrame(rows).sort_values("doc_id")
    path = os.path.join(ROOT, "data", "synthetic", "manifest.csv")
    man.to_csv(path, index=False)
    errors = man["error"].notna().sum() if "error" in man else 0
    print(f"wrote {len(man)} rows to {path}; {errors} errors")
    print(man.groupby(["doc_type", "split"]).size().unstack(fill_value=0))


if __name__ == "__main__":
    main()
