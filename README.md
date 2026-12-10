# POSI page-type classifier

MIT 15.561 HW 4: an AI-assisted machine learning project. Given the OCR text of a hospital proof-of-care page, predict which of 11 document types it is (or `none`, not a proof document), with a confidence, and send unreadable or low-confidence pages to a person. Built for POSI, a startup that releases payment to hospitals only after they prove care happened.

**Webpage:** `docs/index.html` (publish it with GitHub Pages, see below). It presents the problem, data, model choice, evaluation, comparison with non-AI approaches, failures and limitations.

## Results in one table (macro-F1, held-out data)

| Approach | Public test | Synthetic test, unseen layouts | Outside benchmark |
|---|---|---|---|
| Trust the uploader (no AI, simulated) | 0.62 | 0.87 | 0.54 |
| Keyword rules (no AI) | 0.46 | 0.65 | 0.44 |
| **TF-IDF characters + logistic regression** | **0.95** | **0.91** | 0.34 |

The model fails on the outside benchmark (rotated pages and unreadable OCR). That is reported, not hidden. Full numbers, intervals and figures are in `results/` and on the webpage.

## Reproduce

```
pip install -r requirements.txt        # numpy, pandas, scikit-learn, matplotlib, joblib, pytest
python run_all.py                      # about 5 minutes on a laptop, CPU only
python build_site.py                   # rebuilds docs/index.html from results/metrics.json
python -m pytest -q                    # 16 tests
```

`run_all.py` writes every number and figure on the webpage: `results/metrics.json`, `results/*.csv`, `figures/*.png`. The split between train (fit), validation (choose the model and one setting) and test (scored once) is fixed in `data/pages.csv.gz`. Random seed: 0. No API keys, accounts or downloads are needed.

## Layout

```
data/pages.csv.gz     the one data file: 16,457 pages of OCR text with label, split, source
data/DATA.md          where each source came from, licences, how splits and labels work
src/pageclf/          data.py (load, splits), rules.py (non-AI baselines), models.py (candidates), predict.py (safe single-page use), prepare_data.py
run_all.py            train, choose on validation, evaluate on test, error analysis, figures
make_figures.py       draws the figures
build_site.py         builds the webpage from the results
tests/                16 tests: data splits, baselines, bad-input handling
results/, figures/    outputs of run_all.py
docs/                 the webpage (index.html + figures)
reflection/           the separate 1-2 page reflection report
```

## Using the trained model on one page

```python
import joblib, sys; sys.path.insert(0, "src")
from pageclf.predict import classify_page
model = joblib.load("results/model.joblib")          # created by run_all.py (25 MB, not stored in git)
classify_page(model, "Olive Crest Hospital DISCHARGE SUMMARY Patient Amina Bello admitted 02 March 2026 discharged 05 March 2026 Diagnosis malaria Plan review in two weeks", threshold=0.62)
# {'label': 'discharge_summary', 'confidence': 0.99..., 'reason': 'ok'}
classify_page(model, "")
# {'label': 'unreadable', 'confidence': None, 'reason': 'no usable text'}
```

`classify_page` never raises. Empty, missing, non-text or very short input returns `unreadable`; a top probability under the threshold returns `needs_review`.

## Publishing the webpage (GitHub Pages)

1. Create a **public** GitHub repo and push this folder.
2. Settings > Pages > Build from branch `main`, folder `/docs`.
3. Rebuild the page once with your repo name so its links are right: `REPO=your-username/your-repo python build_site.py`, commit, push.
4. Open the Pages URL in a private/incognito window before submitting it on Canvas.

## Honest limits

Hospital-style pages are synthetic (no public Nigerian hospital dataset exists). Public data has three types only. The model reads text, so it cannot see signatures or fix a rotated page. Page type is one step of the review, not the whole decision. See the webpage, section 8.

Code is MIT-licensed (see `LICENSE`). Data sources keep their own licences (`data/DATA.md`).
