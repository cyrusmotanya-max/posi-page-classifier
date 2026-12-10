"""Use a trained model on one page, safely.

classify_page never raises on bad input. It returns one of the 11 types, or an abstention:
    "unreadable"   no usable text (empty, None, not a string, or fewer than MIN_WORDS words)
    "needs_review" the model's top probability is below the threshold
Both mean: send this page to a person.
"""
import numpy as np

MIN_WORDS = 3
MAX_CHARS = 20_000          # longer inputs are cut, not rejected


def classify_page(model, text, threshold=0.5):
    if not isinstance(text, str) or len(text.split()) < MIN_WORDS:
        return dict(label="unreadable", confidence=None, reason="no usable text")
    try:
        proba = model.predict_proba([" ".join(text[:MAX_CHARS].split())])[0]
    except Exception as e:                      # a broken model file or a bad feature must not stop the pipeline
        return dict(label="unreadable", confidence=None, reason=f"model error: {type(e).__name__}")
    i = int(np.argmax(proba))
    conf = float(proba[i])
    if conf < threshold:
        return dict(label="needs_review", confidence=conf, reason=f"low confidence (best guess {model.classes_[i]})")
    return dict(label=str(model.classes_[i]), confidence=conf, reason="ok")
