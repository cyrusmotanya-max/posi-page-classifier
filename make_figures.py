"""Draw the figures used on the webpage from the results of run_all.py."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

FIG = os.path.join(os.path.dirname(__file__), "figures")
INK, MUTE, GRID = "#1f2933", "#6b7785", "#e3e8ee"
C_MODEL, C_RULE, C_TRUST, C_ALT = "#0f9d8a", "#e0a030", "#9aa5b1", "#3b82c4"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": GRID, "axes.labelcolor": MUTE, "xtick.color": MUTE,
                     "ytick.color": MUTE, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150, "savefig.bbox": "tight"})


def short(t):
    return {"referral_or_attendance_letter": "referral / attendance", "lab_or_imaging_result": "lab / imaging", "order_or_prescription": "order / prescription",
            "insurance_or_claim": "insurance / claim", "pro_forma_estimate": "pro forma estimate", "payment_receipt": "payment receipt",
            "itemized_bill": "itemized bill", "discharge_summary": "discharge summary", "procedure_report": "procedure report",
            "visit_note": "visit note", "none": "not proof (none)"}.get(t, t)


def main(res, conf, per_class, by_capture, by_capture_n, abst, sel, primary):
    os.makedirs(FIG, exist_ok=True)
    # 1. headline comparison on held-out sets
    sets = ["Test (public)", "Test (synthetic, unseen layouts)", "Outside benchmark"]
    appr = [("Trust the uploader (no AI)", C_TRUST, "Trust the uploader (no AI)"), ("Keyword rules (no AI)", C_RULE, "Keyword rules (no AI)"), (primary, C_MODEL, "Machine learning (chosen model)")]
    fig, ax = plt.subplots(figsize=(8.6, 4.2)); w = 0.26
    for j, (a, c, lab) in enumerate(appr):
        v = [res[(res.eval_set == s) & (res.approach == a)].macro_f1.iloc[0] for s in sets]
        b = ax.bar(np.arange(3) + (j - 1) * w, v, w, color=c, label=lab)
        for x, y in zip(np.arange(3) + (j - 1) * w, v):
            ax.text(x, y + 0.012, f"{y:.2f}", ha="center", fontsize=9, color=INK)
    ax.set_xticks(range(3)); ax.set_xticklabels(["Public test\n(old scans, receipts)", "Synthetic test\n(layouts never seen)", "Outside benchmark\n(different kind of document)"])
    ax.set_ylabel("Macro-F1 (higher is better)"); ax.set_ylim(0, 1.05); ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="upper right", fontsize=9, bbox_to_anchor=(1.0, 1.18), ncol=3)
    fig.savefig(os.path.join(FIG, "fig1_headline.png")); plt.close(fig)

    # 2. candidate models on validation
    fig, ax = plt.subplots(figsize=(8.2, 2.9)); s2 = sorted(sel, key=lambda r: r["val_macro_f1"])
    cols = [C_MODEL if r["chosen"] else C_ALT for r in s2]
    ax.barh([r["model"] for r in s2], [r["val_macro_f1"] for r in s2], color=cols)
    for i, r in enumerate(s2):
        ax.text(r["val_macro_f1"] + 0.004, i, f"{r['val_macro_f1']:.3f}  ({r['train_seconds']:.0f}s to train)", va="center", fontsize=9, color=INK)
    lo = min(r["val_macro_f1"] for r in s2); ax.set_xlim(max(0, lo - 0.08), 1.0); ax.set_xlabel("Validation macro-F1")
    fig.savefig(os.path.join(FIG, "fig2_models.png")); plt.close(fig)

    # 3. confusion matrix (row-normalised)
    order = list(conf.index); m = conf.values.astype(float); rn = m / np.maximum(m.sum(1, keepdims=True), 1)
    fig, ax = plt.subplots(figsize=(7.4, 6.4)); im = ax.imshow(rn, cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(len(order))); ax.set_yticks(range(len(order)))
    ax.set_xticklabels([short(t) for t in order], rotation=45, ha="right", fontsize=9); ax.set_yticklabels([short(t) for t in order], fontsize=9)
    for i in range(len(order)):
        for j in range(len(order)):
            if m[i, j] > 0 and (i != j or rn[i, j] < 0.95):
                ax.text(j, i, int(m[i, j]), ha="center", va="center", fontsize=7, color="white" if rn[i, j] > 0.5 else INK)
    ax.set_xlabel("Predicted"); ax.set_ylabel("True type"); fig.colorbar(im, fraction=0.04, label="Share of true type")
    fig.savefig(os.path.join(FIG, "fig3_confusion.png")); plt.close(fig)

    # 4. by capture condition
    caps = ["clean", "scan", "photocopy", "photo"]; v = [by_capture.get(c, 0) for c in caps]
    fig, ax = plt.subplots(figsize=(6.4, 3.2)); ax.bar(caps, v, color=C_MODEL)
    for i, (c, y) in enumerate(zip(caps, v)):
        ax.text(i, y + 0.01, f"{y:.2f}\n(n={by_capture_n.get(c, 0)})", ha="center", fontsize=9, color=INK)
    ax.set_ylim(0, 1.12); ax.set_ylabel("Macro-F1"); ax.set_xlabel("How the synthetic page was captured"); ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
    fig.savefig(os.path.join(FIG, "fig4_capture.png")); plt.close(fig)

    # 5. abstention curve
    cv = [c for c in abst["curve"] if c["accuracy_on_answered"] is not None]
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    ax.plot([c["coverage"] for c in cv], [c["accuracy_on_answered"] for c in cv], color=C_MODEL, marker="o", ms=3)
    ax.scatter([abst["test_coverage"]], [abst["test_accuracy_on_answered"]], color="#d1495b", zorder=5, label=f"chosen threshold {abst['threshold_chosen_on_validation']:.2f}")
    ax.set_xlabel("Share of pages the model answers"); ax.set_ylabel("Accuracy on answered pages"); ax.yaxis.grid(True, color=GRID); ax.legend(frameon=False)
    fig.savefig(os.path.join(FIG, "fig5_abstain.png")); plt.close(fig)
    print("figures written")
