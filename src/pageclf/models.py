"""The machine-learning candidates. All are linear models on text features, so each trains in seconds to a minute on a laptop."""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC
from sklearn.calibration import CalibratedClassifierCV


def word_tfidf():
    return TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True, max_features=200_000)


def char_tfidf():
    # Character n-grams survive OCR typos ("lnvoice", "Dlscharge") that break whole-word features.
    return TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=3, sublinear_tf=True, max_features=300_000)


def candidates():
    """name -> (pipeline factory, short description). The first is the primary model."""
    return {
        "TF-IDF words + logistic regression": lambda C=10: Pipeline([("f", word_tfidf()), ("clf", LogisticRegression(C=C, max_iter=2000))]),
        "TF-IDF characters + logistic regression": lambda C=10: Pipeline([("f", char_tfidf()), ("clf", LogisticRegression(C=C, max_iter=2000))]),
        "TF-IDF words + linear SVM": lambda C=1: Pipeline([("f", word_tfidf()), ("clf", CalibratedClassifierCV(LinearSVC(C=C), cv=3))]),
        "TF-IDF words + naive Bayes": lambda C=0.3: Pipeline([("f", word_tfidf()), ("clf", ComplementNB(alpha=C))]),
    }


GRID = {  # the only tuning: one regularisation value per model, picked on the validation split
    "TF-IDF words + logistic regression": [1, 10, 100],
    "TF-IDF characters + logistic regression": [1, 10, 100],
    "TF-IDF words + linear SVM": [0.1, 1, 10],
    "TF-IDF words + naive Bayes": [0.1, 0.3, 1.0],
}
