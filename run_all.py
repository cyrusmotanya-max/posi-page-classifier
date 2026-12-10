"""Reproduce every number and figure on the webpage.   python run_all.py     (about 3 to 6 minutes on a laptop, CPU only)

Order of work, so that the test split is touched exactly once:
  1. Develop on train, choose models and settings on validation.
  2. Freeze the choice.  3. Evaluate on test, and on the outside benchmark.  4. Error analysis and figures.
"""
import json
import os
import sys
import time

import joblib
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support  # noqa: E402

from pageclf import data as D, models as M, rules as R  # noqa: E402
from pageclf.predict import classify_page  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "results")
FIG = os.path.join(os.path.dirname(__file__), "figures")
os.makedirs(OUT, exist_ok=True); os.makedirs(FIG, exist_ok=True)
SEED = 0


def present(y):
    """Macro averages are taken over the classes that actually occur in the set being scored (the public sets have only three)."""
    return sorted(set(np.asarray(y)))


def scores(y, p):
    pr, rc, f1, _ = precision_recall_fscore_support(y, p, labels=present(y), average="macro", zero_division=0)
    return dict(n=int(len(y)), accuracy=float(accuracy_score(y, p)), macro_precision=float(pr), macro_recall=float(rc), macro_f1=float(f1))


def boot_ci(y, p, q=None, n=500, seed=SEED):
    """95% bootstrap interval for macro-F1 (or for the paired difference against predictions q)."""
    rng = np.random.default_rng(seed); y, p = np.asarray(y), np.asarray(p); m = len(y); out = []; L = present(y)
    for _ in range(n):
        i = rng.integers(0, m, m)
        f = f1_score(y[i], p[i], labels=L, average="macro", zero_division=0)
        if q is not None:
            f -= f1_score(y[i], np.asarray(q)[i], labels=L, average="macro", zero_division=0)
        out.append(f)
    return [float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))]


def main():
    t0 = time.time()
    df = D.load()
    tr_sets, va_sets, te_sets = D.eval_sets(df)
    tr, va, te, ext = tr_sets["all"], va_sets["all"], te_sets["all"], D.external(df)
    info = dict(pages=len(df), by_split=df.split.value_counts().to_dict(), by_source=df.source.value_counts().to_dict(),
                empty_text=int((df.text.str.split().str.len() < 3).sum()),
                labels=df.label.value_counts().to_dict())
    print(info)

    # ---- 1. choose on validation
    sel, fitted = [], {}
    for name, make in M.candidates().items():
        best = None
        for C in M.GRID[name]:
            t = time.time(); m = make(C); m.fit(tr.text, tr.label)
            f = f1_score(va.label, m.predict(va.text), average="macro")
            print(f"  {name}  C={C}: val macro-F1 {f:.3f}  ({time.time() - t:.0f}s)")
            if best is None or f > best[0]:
                best = (f, C, m, time.time() - t)
        sel.append(dict(model=name, best_setting=best[1], val_macro_f1=float(best[0]), train_seconds=float(best[3])))
        fitted[name] = best[2]
    primary = max(sel, key=lambda r: r["val_macro_f1"])["model"]
    for r in sel:
        r["chosen"] = r["model"] == primary
    pd.DataFrame(sel).to_csv(os.path.join(OUT, "model_selection_validation.csv"), index=False)
    print("chosen on validation:", primary)

    kw, trust = R.KeywordRules(), R.TrustTheUploader(seed=SEED)
    model = fitted[primary]
    joblib.dump(model, os.path.join(OUT, "model.joblib"))

    # ---- 2/3. final evaluation: every approach on every held-out set
    sets = {"Validation (public)": va_sets["public"], "Validation (synthetic)": va_sets["synthetic"],
            "Test (public)": te_sets["public"], "Test (synthetic, unseen layouts)": te_sets["synthetic"],
            "Outside benchmark": ext}
    rows, preds = [], {}
    for sname, d in sets.items():
        P = {kw.name: kw.predict(d.text), trust.name: trust.predict_with_labels(d.label)}
        for name, m in fitted.items():
            P[name] = m.predict(d.text)
        preds[sname] = P
        for aname, p in P.items():
            rows.append(dict(eval_set=sname, approach=aname, **scores(d.label, p)))
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(OUT, "all_results.csv"), index=False)

    headline = {}
    for sname in ("Test (public)", "Test (synthetic, unseen layouts)", "Outside benchmark"):
        d, P = sets[sname], preds[sname]
        headline[sname] = dict(
            model=dict(scores(d.label, P[primary]), ci95=boot_ci(d.label, P[primary])),
            keyword_rules=dict(scores(d.label, P[kw.name]), ci95=boot_ci(d.label, P[kw.name])),
            trust_uploader=dict(scores(d.label, P[trust.name]), ci95=boot_ci(d.label, P[trust.name])),
            model_minus_keyword_ci95=boot_ci(d.label, P[primary], P[kw.name]))

    # ---- 4. error analysis on test
    te_all = pd.concat([sets["Test (public)"], sets["Test (synthetic, unseen layouts)"]])
    te_all = te_all.assign(pred=np.concatenate([preds["Test (public)"][primary], preds["Test (synthetic, unseen layouts)"][primary]]),
                           kw=np.concatenate([preds["Test (public)"][kw.name], preds["Test (synthetic, unseen layouts)"][kw.name]]))
    te_all["wrong"] = te_all.label != te_all.pred
    per_class = pd.DataFrame(precision_recall_fscore_support(te_all.label, te_all.pred, labels=D.TYPES, zero_division=0),
                             index=["precision", "recall", "f1", "support"], columns=D.TYPES).T
    per_class.to_csv(os.path.join(OUT, "per_class_test.csv"))
    syn = te_all[te_all.source == "synthetic_ng"]
    by_capture = {c: float(f1_score(g.label, g.pred, labels=D.TYPES, average="macro", zero_division=0)) for c, g in syn.groupby("capture")}
    by_capture_n = syn.capture.value_counts().to_dict()
    conf = pd.crosstab(te_all.label, te_all.pred).reindex(index=D.TYPES, columns=D.TYPES, fill_value=0)
    conf.to_csv(os.path.join(OUT, "confusion_test.csv"))
    pairs = (te_all[te_all.wrong].groupby(["label", "pred"]).size().sort_values(ascending=False).head(8)).reset_index(name="n")
    pairs.to_csv(os.path.join(OUT, "top_confusions_test.csv"), index=False)
    wrong_ex = te_all[te_all.wrong].sample(min(12, int(te_all.wrong.sum())), random_state=SEED)[["source", "label", "pred", "text"]]
    wrong_ex["text"] = wrong_ex.text.str[:160]
    wrong_ex.to_csv(os.path.join(OUT, "example_errors_test.csv"), index=False)
    # which words push a page toward each type (model-level explanation)
    top_words = {}
    if primary.startswith("TF-IDF words + logistic"):
        feats = np.array(model.named_steps["f"].get_feature_names_out()); coef = model.named_steps["clf"].coef_
        for i, c in enumerate(model.named_steps["clf"].classes_):
            top_words[c] = feats[np.argsort(coef[i])[::-1][:6]].tolist()

    # ---- abstention and unreadable pages (error handling)
    proba = model.predict_proba(va.text); conf_va = proba.max(1); corr_va = model.classes_[proba.argmax(1)] == va.label.values
    thr = next((t for t in np.arange(0.30, 0.96, 0.01) if corr_va[conf_va >= t].mean() >= 0.98), 0.5)
    pt = model.predict_proba(te_all.text); ct = pt.max(1); okt = model.classes_[pt.argmax(1)] == te_all.label.values
    curve = [dict(threshold=float(t), coverage=float((ct >= t).mean()), accuracy_on_answered=float(okt[ct >= t].mean()) if (ct >= t).any() else None)
             for t in np.arange(0.0, 0.96, 0.05)]
    unreadable = te_all[te_all.text.str.split().str.len() < 3]
    abst = dict(threshold_chosen_on_validation=float(thr), target_accuracy_on_answered=0.98,
                test_coverage=float((ct >= thr).mean()), test_accuracy_on_answered=float(okt[ct >= thr].mean()),
                test_accuracy_without_abstaining=float(okt.mean()), curve=curve,
                unreadable_test_pages=int(len(unreadable)), unreadable_share_of_errors=float(len(unreadable[unreadable.wrong]) / max(1, te_all.wrong.sum())))
    # robustness: classify_page on awkward inputs must not raise
    awkward = [None, "", "   ", 12345, "ok", "x" * 100000, "invoice " * 5000, "\x00\x01 ??? ###", ["list"], float("nan")]
    safe = [classify_page(model, a, thr)["label"] for a in awkward]

    meta = dict(info=info, chosen=primary, selection=sel, headline=headline, per_class=per_class.round(3).to_dict(),
                f1_by_capture=by_capture, n_by_capture=by_capture_n, top_confusions=pairs.to_dict("records"),
                top_words=top_words, abstention=abst, awkward_inputs_results=safe,
                keywords={k: v for k, v in R.KEYWORDS.items()}, seconds=round(time.time() - t0, 1))
    json.dump(meta, open(os.path.join(OUT, "metrics.json"), "w"), indent=2)
    print(json.dumps(headline, indent=1)[:2500]); print("seconds", meta["seconds"])
    import make_figures
    make_figures.main(res, conf, per_class, by_capture, by_capture_n, abst, sel, primary)


if __name__ == "__main__":
    main()
