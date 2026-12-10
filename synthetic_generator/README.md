# How the synthetic hospital pages were made (reference only)

Copied unchanged from the Project 1 repository (`synth/`). It invents Nigerian patients, clinicians, hospitals and price lists (none is real), renders each document type with different layouts, and degrades the page to look like a scan, photocopy or phone photo. `generate.py --seed 2026` builds the pages; layout variant `c` is reserved for the test split.

You do **not** need this folder to reproduce the results. The OCR text of the generated pages is already in `data/pages.csv.gz`. Rendering needs Playwright and Google Chrome, plus the handwriting fonts (Apache and OFL licensed) from the Project 1 `synth/fonts/` folder, which are not copied here.
