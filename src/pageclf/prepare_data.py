"""Rebuild data/pages.csv.gz from Project 1's "light data bundle" (index.csv, OCR text, synthetic manifest).

Only needed if you want to regenerate the single data file that ships in this repo:

    python -m pageclf.prepare_data --bundle /path/to/proof-of-care-reviewer/data

Reading the OCR parquet files needs pandas with pyarrow (pip install pyarrow). Everyday use of this repo does not.
"""
import argparse
import os

import pandas as pd

SOURCES = ["cord", "medical_benchmark", "rvl_cdip_invoice", "sroie", "synthetic_ng", "tobacco3482"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", required=True, help="Project 1's data/ folder")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "..", "data", "pages.csv.gz"))
    a = ap.parse_args()
    idx = pd.read_csv(os.path.join(a.bundle, "index.csv"))
    parts = []
    for s in SOURCES:
        base = os.path.join(a.bundle, "processed", "ocr", s)
        ocr = (pd.read_parquet(base + ".parquet") if os.path.exists(base + ".parquet") else pd.read_csv(base + ".csv"))[["doc_id", "text"]]
        parts.append(idx[idx.source == s].merge(ocr, on="doc_id", how="left"))
    df = pd.concat(parts, ignore_index=True)
    man = pd.read_csv(os.path.join(a.bundle, "synthetic", "manifest.csv"))[["doc_id", "capture", "variant"]].rename(columns={"doc_id": "key"})
    df["key"] = df.file.map(lambda f: os.path.splitext(os.path.basename(str(f)))[0])
    df = df.merge(man, on="key", how="left").drop(columns="key")
    df["text"] = df.text.fillna("").map(lambda s: " ".join(str(s).split()))
    df = df[["doc_id", "source", "split", "label", "native_label", "capture", "variant", "text"]]
    df.to_csv(a.out, index=False, compression="gzip")
    print(f"wrote {a.out}: {len(df):,} pages")


if __name__ == "__main__":
    main()
