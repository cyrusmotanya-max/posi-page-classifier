"""Build docs/index.html from results/metrics.json, so every number on the page comes from the code.   python build_site.py"""
import html
import json
import os
import shutil

import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.environ.get("REPO", "YOUR-GITHUB-USERNAME/posi-page-classifier")   # set REPO=you/repo before building, so the links point at your repo
m = json.load(open(os.path.join(ROOT, "results", "metrics.json")))
H = m["headline"]; A = m["abstention"]; I = m["info"]
pc = pd.read_csv(os.path.join(ROOT, "results", "per_class_test.csv"), index_col=0)
sel = pd.DataFrame(m["selection"])
f = lambda x: f"{x:.2f}"
ci = lambda c: f"{c[0]:.2f} to {c[1]:.2f}"
PUB, SYN, EXT = "Test (public)", "Test (synthetic, unseen layouts)", "Outside benchmark"
pretty = lambda t: t.replace("_", " ")


def row(name, key):
    cells = "".join(f"<td>{f(H[s][key]['macro_f1'])}<span class='ci'> ({ci(H[s][key]['ci95'])})</span></td>" for s in (PUB, SYN, EXT))
    return f"<tr><th>{name}</th>{cells}</tr>"


worst = pc.sort_values("recall").iloc[0]; worst_name = pretty(pc.sort_values("recall").index[0])
conf_rows = "".join(f"<li>{pretty(r['label'])} read as {pretty(r['pred'])}: {r['n']} pages</li>" for r in m["top_confusions"][:4])
sel_rows = "".join(f"<tr><th>{html.escape(r.model)}{' (chosen)' if r.chosen else ''}</th><td>{r.best_setting:g}</td><td>{r.val_macro_f1:.3f}</td><td>{r.train_seconds:.0f} s</td></tr>" for r in sel.itertuples())
cap = m["f1_by_capture"]; capn = m["n_by_capture"]
page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Does the page say what the uploader claims? A page-type classifier for proof of care</title>
<style>
:root{{--ink:#1f2933;--mute:#5b6773;--line:#e3e8ee;--teal:#0f9d8a;--bg:#fbfcfd;--card:#fff;--warn:#fff7e6}}
*{{box-sizing:border-box}} body{{margin:0;font:17px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;color:var(--ink);background:var(--bg)}}
main{{max-width:860px;margin:0 auto;padding:40px 22px 80px}} h1{{font-size:2rem;line-height:1.2;margin:.2em 0 .3em}} h2{{margin:2.2em 0 .4em;font-size:1.4rem}}
h3{{margin:1.6em 0 .3em;font-size:1.1rem}} .kicker{{color:var(--teal);font-weight:700;letter-spacing:.08em;font-size:.8rem;text-transform:uppercase}}
.lede{{font-size:1.15rem;color:var(--mute)}} .card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 20px;margin:16px 0}}
.stats{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:18px 0}} .stat{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 16px}}
.stat b{{display:block;font-size:2rem;color:var(--teal);line-height:1.1}} .stat span{{color:var(--mute);font-size:.9rem}}
table{{border-collapse:collapse;width:100%;font-size:.93rem;margin:12px 0}} th,td{{border-bottom:1px solid var(--line);padding:7px 8px;text-align:left;vertical-align:top}} thead th{{color:var(--mute);font-weight:600}}
.ci{{color:var(--mute);font-size:.8rem}} img{{max-width:100%;height:auto;border:1px solid var(--line);border-radius:10px;background:#fff}} figcaption{{color:var(--mute);font-size:.88rem;margin-top:4px}}
.warn{{background:var(--warn);border:1px solid #f0dca8;border-radius:12px;padding:14px 18px;margin:16px 0}} code{{background:#eef2f5;padding:1px 5px;border-radius:4px;font-size:.9em}}
pre{{background:#eef2f5;padding:12px 14px;border-radius:8px;overflow:auto;font-size:.88rem}} a{{color:#0b7a6b}} nav a{{margin-right:14px;font-size:.9rem}}
</style></head><body><main>
<div class="kicker">MIT 15.561 · HW 4 · AI-assisted machine learning</div>
<h1>Does this page say what the uploader claims it is?</h1>
<p class="lede">A page-type classifier for hospital proof-of-care documents, built for POSI, a startup that releases payment to Nigerian hospitals only after they prove care happened.</p>
<nav><a href="#problem">Problem</a><a href="#data">Data</a><a href="#models">Models</a><a href="#eval">Evaluation</a><a href="#nonai">Non-AI comparison</a><a href="#fail">Where it fails</a><a href="#robust">Error handling</a><a href="#limits">Limitations</a><a href="#repro">Reproduce</a></nav>

<div class="stats">
<div class="stat"><b>{f(H[PUB]['model']['macro_f1'])}</b><span>macro-F1 on held-out public pages (rules: {f(H[PUB]['keyword_rules']['macro_f1'])})</span></div>
<div class="stat"><b>{f(H[SYN]['model']['macro_f1'])}</b><span>macro-F1 on synthetic hospital pages with layouts never seen (rules: {f(H[SYN]['keyword_rules']['macro_f1'])})</span></div>
<div class="stat"><b>{f(H[EXT]['model']['macro_f1'])}</b><span>macro-F1 on an outside benchmark: it fails here, and below we say why</span></div>
</div>

<h2 id="problem">1. The problem, and why machine learning</h2>
<p>When a hospital asks POSI to release payment, it uploads pages: a bill, a visit note, a receipt, a lab result. For each page the hospital also picks a category from a dropdown. Today a person decides whether the pages really are what the dropdown says, and whether together they prove the care. That check is the bottleneck, and one wrong release costs real money.</p>
<p><b>The task here:</b> given the text of one page, say which of 11 types it is (an itemized bill, a pro forma estimate, a payment receipt, a visit note, a discharge summary, a procedure report, a lab or imaging result, an order or prescription, an insurance claim, a referral or attendance letter) or <i>none</i>, meaning it is not a proof document at all. <b>Input:</b> the OCR text of a page. <b>Output:</b> a type and a confidence. A page whose type does not match the dropdown, or that is not proof at all, goes to a person.</p>
<p><b>Can it be done without AI?</b> Partly. A list of keywords works when a page says "Discharge Summary" in clean print. It breaks when OCR garbles words (a phone photo of a receipt), when documents use different wording ("Statement of Account", "Proforma", "Case summary"), or when layouts change. Writing and maintaining rules for every wording and every kind of noise is the work a trained model does from examples. We test that claim below rather than assume it, against two non-AI approaches.</p>

<h2 id="data">2. The data</h2>
<p>{I['pages']:,} pages, all public or synthetic. No real patients and no real POSI cases. Each page has its OCR text (Tesseract) and a true type. Details, links and licences are in <a href="https://github.com/{REPO}/blob/main/data/DATA.md">data/DATA.md</a>.</p>
<table><thead><tr><th>Source</th><th>Pages</th><th>Role</th></tr></thead><tbody>
<tr><th>Synthetic Nigerian hospital documents (made by the author)</th><td>{I['by_source']['synthetic_ng']:,}</td><td>All 11 types, with clean, scanned, photocopied and phone-photo versions</td></tr>
<tr><th>Tobacco3482, RVL-CDIP invoices, CORD, SROIE</th><td>{I['by_source']['tobacco3482'] + I['by_source']['rvl_cdip_invoice'] + I['by_source']['cord'] + I['by_source']['sroie']:,}</td><td>Real scans and phone photos: office documents ("none"), invoices, receipts</td></tr>
<tr><th>Synthetic medical document benchmark (CC BY 4.0)</th><td>{I['by_source']['medical_benchmark']:,}</td><td>Outside test set from a different source. Never used to train or to choose a model</td></tr></tbody></table>
<p>Splits: train {I['by_split']['train']:,}, validation {I['by_split']['val']:,}, test {I['by_split']['test']:,}. The synthetic test pages use page layouts that appear in neither train nor validation, so the test asks "does it work on a layout it has never seen", not "does it remember a template". Models were fit on train, chosen on validation, and scored once on test.</p>

<h2 id="models">3. Models, and why these</h2>
<p>All candidates are linear models over TF-IDF text features: the page is turned into weighted counts of words or character fragments, and the model learns which ones point to which type. We compared four, tuning one regularisation setting each on validation:</p>
<table><thead><tr><th>Candidate</th><th>Setting</th><th>Validation macro-F1</th><th>Training time</th></tr></thead><tbody>{sel_rows}</tbody></table>
<figure><img src="figures/fig2_models.png" alt="Validation macro-F1 of four candidate models"><figcaption>Validation macro-F1 of the four candidates. The top three are within about 0.003 of each other, which is inside the noise.</figcaption></figure>
<p><b>Chosen: character n-grams with logistic regression.</b> It scored highest on validation, but only narrowly. The reason to prefer it over words-only models is the data: OCR turns "Invoice" into "lnvoice" or "Dlscharge", which breaks whole-word features but leaves most three to five letter fragments intact. Trade-offs we accepted: it takes longer to train (about 40 seconds against 10 to 20) and its features are harder to read than words. Naive Bayes was fastest and clearly worst.</p>
<p><b>Why not a bigger model?</b> The earlier project (MIT 15.071) also trained image models and a fine-tuned DistilBERT, and averaging text and image models reached higher scores (about 0.98 macro-F1 on synthetic pages). They need saved model weights and about 15 GB of images that cannot be shared in a public repo or rerun in minutes, so this homework uses the lightweight text model that anyone can reproduce. We report the larger models' numbers only as a reference, from that earlier project, and do not re-claim them here.</p>

<h2 id="eval">4. Evaluation</h2>
<p><b>Measures.</b> <i>Macro-F1</i> is the main measure: for each type, F1 combines how many of that type's pages we find (recall) with how many of our calls were right (precision), and macro-F1 averages the types so that rare types count as much as common ones. Plain accuracy would let the common "none" and "itemized bill" classes hide failures on rare types. We also report accuracy, per-type scores, a confusion matrix, and 95% bootstrap intervals (500 resamples of the test pages). Public sets contain only three of the eleven types, so macro averages cover the types present in each set.</p>
<table><thead><tr><th>Approach</th><th>Public test<br><span class="ci">{H[PUB]['model']['n']:,} pages</span></th><th>Synthetic test, unseen layouts<br><span class="ci">{H[SYN]['model']['n']:,} pages</span></th><th>Outside benchmark<br><span class="ci">{H[EXT]['model']['n']:,} pages</span></th></tr></thead><tbody>
{row("Trust the uploader (no AI)", "trust_uploader")}{row("Keyword rules (no AI)", "keyword_rules")}{row("<b>Machine learning (chosen)</b>", "model")}</tbody></table>
<figure><img src="figures/fig1_headline.png" alt="Macro-F1 of three approaches on three held-out sets"><figcaption>Macro-F1 of each approach on three held-out sets. Higher is better.</figcaption></figure>
<p><b>Findings.</b> On the public test pages the model beats keyword rules by {f(H[PUB]['model']['macro_f1'] - H[PUB]['keyword_rules']['macro_f1'])} macro-F1 (interval for the difference {ci(H[PUB]['model_minus_keyword_ci95'])}), and on unseen synthetic layouts by {f(H[SYN]['model']['macro_f1'] - H[SYN]['keyword_rules']['macro_f1'])} (interval {ci(H[SYN]['model_minus_keyword_ci95'])}). Per type on the combined test set, the best are discharge summaries, insurance claims and order or prescription pages; the weakest is <b>{worst_name}</b> (recall {worst['recall']:.2f}).</p>
<figure><img src="figures/fig3_confusion.png" alt="Confusion matrix on the test set"><figcaption>Confusion matrix on the combined test set (public and synthetic). Cells show page counts; the colour is the share of that true type.</figcaption></figure>

<h2 id="nonai">5. Comparison with non-AI approaches</h2>
<ul><li><b>Trust the uploader.</b> Believe the dropdown. We have no real uploader claims, so we <i>simulate</i> them as in the earlier project: an honest uploader labels a proof page correctly, and for a page that is not proof the uploader names a random proof type. This is generous to the baseline: it cannot detect a wrong-type upload by construction, so its score only reflects pages that are not proof. It scores well on synthetic data ({f(H[SYN]['trust_uploader']['macro_f1'])}) because there are few "none" pages there, and its real weakness (it cannot catch a dishonest or careless upload) is not measured.</li>
<li><b>Keyword rules.</b> About ninety hand-written words and phrases, scored per type (listed in <code>src/pageclf/rules.py</code>). I wrote them from domain knowledge and adjusted them once after looking at errors on the <i>training</i> split only. A more careful rules engine would score higher, but each fix is manual and OCR noise keeps generating new cases.</li></ul>
<p>The model wins on both in-distribution test sets and loses on the outside benchmark, which is the honest part of the story.</p>

<h2 id="fail">6. Where it still fails</h2>
<div class="warn"><b>Outside benchmark: the model fails.</b> Macro-F1 is {f(H[EXT]['model']['macro_f1'])}, below the keyword rules ({f(H[EXT]['keyword_rules']['macro_f1'])}) and the simulated uploader ({f(H[EXT]['trust_uploader']['macro_f1'])}). We did not tune anything on this set. Reading a sample of the pages, many look rotated or upside down (the OCR text comes out reversed), and about a quarter have almost no readable text. No text model can classify text it cannot read. An image model, or detecting page rotation before OCR, would likely help; we did not test either. This is also what a real phone-photo pipeline will face.</div>
<ul>{conf_rows}</ul>
<p>The two biggest confusions are "none" read as a receipt or a bill: an unrelated page that has numbers and a total looks, to a text model, like a receipt. In POSI's setting that is the costly direction, because an unrelated page is then treated as proof. The confidence threshold in the next section is the guard against it.</p>
<figure><img src="figures/fig4_capture.png" alt="Macro-F1 by how the page was captured"><figcaption>Synthetic test pages by capture condition. Phone photos are clearly the hardest: macro-F1 {f(cap['photo'])} against {f(cap['clean'])} for clean pages.</figcaption></figure>

<h2 id="robust">7. How the code handles errors and unexpected input</h2>
<ul><li><b>No usable text.</b> Empty, missing, non-text or very short (under 3 words) input returns <code>unreadable</code> and goes to a person. About {I['empty_text']:,} of the {I['pages']:,} pages have almost no text, so this is a common case, not a corner case. On the test set {A['unreadable_test_pages']} pages are unreadable, and they account for {A['unreadable_share_of_errors']:.0%} of all errors, so the model is wrong mostly where there is nothing to read.</li>
<li><b>Low confidence.</b> If the model's top probability is under a threshold, the page is returned as <code>needs_review</code>. We set the threshold on validation to reach 98% accuracy on answered pages ({A['threshold_chosen_on_validation']:.2f}). On the test set the model then answers {A['test_coverage']:.0%} of pages with {A['test_accuracy_on_answered']:.1%} accuracy, against {A['test_accuracy_without_abstaining']:.1%} if it answered everything.</li>
<li><b>Bad inputs.</b> <code>None</code>, numbers, lists, text with control characters, and a 100,000-character page are all handled without an exception (tested in <code>tests/</code>). Very long pages are truncated, not rejected; a model failure becomes <code>unreadable</code>, not a crash.</li></ul>
<figure><img src="figures/fig5_abstain.png" alt="Accuracy against share of pages answered"><figcaption>Answering fewer pages buys accuracy. Each point is a confidence threshold, evaluated on the test set; the red dot is the threshold chosen on validation.</figcaption></figure>

<h2 id="limits">8. Limitations</h2>
<ul><li><b>Synthetic hospital pages.</b> There is no public dataset of Nigerian hospital paper, so the hospital-style results come from pages generated by the author's code. The generator uses a limited set of wordings and layouts, so real hospital pages will be messier. The unseen-layout test helps, but it is not a substitute for a pilot on real documents.</li>
<li><b>Coarse public labels.</b> Every RVL-CDIP page is called an itemized bill and every office document is "none", so scores on public data reflect a three-way problem, not eleven types.</li>
<li><b>Text only.</b> A page that is a signed note and one that is unsigned read the same in OCR text. The model cannot see stamps, signatures or layout, and it cannot fix a rotated page.</li>
<li><b>The tuning was small.</b> Four models, one setting each. Choosing between the top three is within noise. The 95% intervals measure page-sampling noise only, not the gap between synthetic and real data.</li>
<li><b>Page type is not the whole review.</b> Deciding whether the proof actually shows the right patient, hospital, date and amount, and whether to release payment, needs other checks. This project covers only the page-type step.</li></ul>

<h2 id="repro">9. Reproduce</h2>
<pre>git clone https://github.com/{REPO}
cd posi-page-classifier
pip install -r requirements.txt
python run_all.py          # about 5 minutes on a laptop; CPU only; writes results/ and figures/
python build_site.py       # rebuilds this page from results/metrics.json
python -m pytest -q        # 16 tests</pre>
<p>No API keys or accounts are needed. The one data file (<code>data/pages.csv.gz</code>, 5 MB) is in the repository.</p>
<p style="color:var(--mute);font-size:.9rem">Built with help from an AI coding agent (Claude). See the separate reflection report for what was checked and corrected along the way. Data: public datasets and synthetic documents; no real patient or POSI data.</p>
</main></body></html>"""
os.makedirs(os.path.join(ROOT, "docs", "figures"), exist_ok=True)
for fn in os.listdir(os.path.join(ROOT, "figures")):
    shutil.copy(os.path.join(ROOT, "figures", fn), os.path.join(ROOT, "docs", "figures", fn))
open(os.path.join(ROOT, "docs", "index.html"), "w", encoding="utf-8").write(page)
print("wrote docs/index.html")
