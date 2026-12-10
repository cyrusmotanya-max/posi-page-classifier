# Reflection report: working with an AI coding agent on the POSI page-type classifier

**Draft for Cyrus to edit.** Items in [YOU: ...] are things only you can answer. I wrote everything else from what happened in the work. Delete this line and the bracketed prompts before submitting; keep it to two pages.

## How my approach evolved

I started this homework with a project I already had: the first project in MIT 15.071, which classifies hospital proof-of-care pages for POSI. My first idea was to reuse it as it was. Working with the agent changed that in three steps.

1. **From the strongest model to a reproducible one.** The best models from that project (an image model plus DistilBERT, about 0.98 F1) need saved weights and about 15 GB of images. A grader cannot rerun that from a public repo. The agent proposed making a lightweight text model the main solution, with the heavy models cited as reference numbers only. I agreed, because the homework asks for results someone else can reproduce.
2. **From one model to a fair comparison.** The agent set up four candidates and two non-AI baselines (trust the dropdown, and keyword rules), so the question became "does ML beat a reasonable rule-based approach", not "does ML work".
3. **From a good score to an honest one.** The final page leads with a failure: on the outside benchmark the model scores 0.34 macro-F1, below the keyword rules. We kept it on the page and explained it rather than tuning until it looked better.

## What I checked before trusting the results

- **Numbers against a source I already trusted.** The agent's first run reported a macro-F1 of 0.26 on the public test pages, while my earlier project had reported about 0.93 for the same kind of model. The agent traced the gap: the public sets contain only 3 of the 11 types, and the average had counted the 8 absent types as zeros. It changed the average to cover only the types present, and the score became 0.95. [YOU: say whether you noticed the gap yourself or reviewed the explanation, and how you checked it, for example by recomputing one score by hand.]
- **That test data stayed untouched.** The test split is scored once, after the model and its one setting are chosen on validation. The keyword rules were written and adjusted on training data only. The outside benchmark was never used for any choice. There are automated tests that check the splits do not share pages and that the synthetic test layouts never appear in training. [YOU: add anything you opened and read yourself, such as the splits, the baseline rules or the results files.]
- **That the baselines are fair, not strawmen.** The "trust the uploader" baseline assumes an honest uploader, which flatters it, and the page now says so. The keyword rules are a real attempt (about ninety terms), not an empty list. [YOU: say whether you reviewed the baselines, and what you looked at.]
- **Reproduction.** [YOU: say whether you ran `python run_all.py` from a clean copy and got the same numbers, and the date.]

## Where I pushed back or corrected the agent

These are real moments from the work on this project; the first two shaped how the model is judged.

- **Setting the evaluation criterion.** When the agent asked what to optimise, I said what hurts more at pilot scale is letting one bad case through, not asking for extra review. That is why this project adds a confidence threshold that sends doubtful pages to a person, and why, in the related agent, the target is zero false releases. It changed which numbers we treat as the headline.
- **Challenging the dependency.** When the agent said it needed the trained weights and image caches, I asked why. That led to the decision to build the lightweight model first and let a teammate plug the stronger models in later, which is also what made this homework reproducible.
- **Pushing for scope.** When the agent proposed leaving out the upfront payment stage, I asked why it could not be built and made it removable instead of dropped.
- **Pushing on jargon.** The agent kept saying "shortcuts" and "both are off by default" in a summary for my teammate. I said it was unclear and asked for plain wording that explained why those options exist, and the text was rewritten.
- [YOU: add one pushback specific to this homework's evaluation if you have one, for example "I rejected the agent's first headline number" or "I asked it to add the outside benchmark failure to the page". This is the instance the assignment asks for most.]

## What I learned

About the project: a text model beats keyword rules clearly on in-distribution pages (0.95 against 0.46 on public test pages, 0.91 against 0.65 on unseen synthetic layouts) and then loses when the input is unreadable. About a third of the remaining test errors come from pages with almost no readable text, so the next improvement is reading the page better (rotation, images), not a smarter text model.

About working with an agent: it writes working code and polished pages quickly, so the risk is not slowness but plausible output nobody checked. The best habit was comparing every new number with one I already trusted, and asking "what would make this score look better than it is" (a generous baseline, an average over absent classes, tuning on the test set). I also learned to ask for the failure first: it made the page more honest and, I think, more convincing.

**Appendix (optional):** screenshot of the 0.26 vs 0.95 correction; the chat excerpt where I asked why the weights were needed.
