# Results

Generated from results.csv by src/evaluate.py. Do not edit by hand.

Test columns stay empty until week 7.

| rung | model | dataset | n | accuracy | macro_precision | macro_recall | macro_f1 | train_seconds | note |
|---|---|---|---|---|---|---|---|---|---|
| 0 | majority class | medical benchmark | 2860 | 0.623 | 0.208 | 0.333 | 0.256 |  |  |
| 1 | PỌSI rule (believes the dropdown) | medical benchmark | 2860 | 0.377 | 0.463 | 0.667 | 0.541 |  | claims simulated: honest for proof documents, random proof type for none |
| 2 | DistilBERT fine-tuned on OCR text | medical benchmark | 2860 | 0.390 | 0.394 | 0.226 | 0.257 |  | final test |
| 2 | TF-IDF + lasso logistic regression | medical benchmark | 2860 | 0.306 | 0.456 | 0.178 | 0.221 |  | final test |
| 2 | TF-IDF + logistic regression | medical benchmark | 2860 | 0.337 | 0.504 | 0.190 | 0.220 |  | final test |
| 2 | TF-IDF + neural network (1 hidden layer) | medical benchmark | 2860 | 0.377 | 0.589 | 0.205 | 0.217 |  | final test |
| 2 | TF-IDF + random forest | medical benchmark | 2860 | 0.169 | 0.347 | 0.114 | 0.171 |  | final test |
| 3 | ResNet-18 image model | medical benchmark | 2860 | 0.388 | 0.424 | 0.226 | 0.237 |  | final test |
| 3 | Vision transformer (DeiT-Small) | medical benchmark | 2860 | 0.192 | 0.340 | 0.161 | 0.217 |  | final test |
| 4 | Text + image, averaged | medical benchmark | 2860 | 0.431 | 0.575 | 0.238 | 0.232 |  | final test |
| 4 | Text + image, stacked (logistic regression) | medical benchmark | 2860 | 0.423 | 0.571 | 0.236 | 0.243 |  | final test |
| 0 | majority class | public test | 1620 | 0.429 | 0.143 | 0.333 | 0.200 |  |  |
| 1 | PỌSI rule (believes the dropdown) | public test | 1620 | 0.571 | 0.582 | 0.667 | 0.621 |  | claims simulated: honest for proof documents, random proof type for none |
| 2 | DistilBERT fine-tuned on OCR text | public test | 1620 | 0.951 | 0.948 | 0.956 | 0.952 |  | final test |
| 2 | TF-IDF + lasso logistic regression | public test | 1620 | 0.914 | 0.914 | 0.920 | 0.916 |  | final test |
| 2 | TF-IDF + logistic regression | public test | 1620 | 0.927 | 0.922 | 0.934 | 0.927 |  | final test |
| 2 | TF-IDF + neural network (1 hidden layer) | public test | 1620 | 0.924 | 0.918 | 0.928 | 0.923 |  | final test |
| 2 | TF-IDF + random forest | public test | 1620 | 0.895 | 0.889 | 0.907 | 0.895 |  | final test |
| 3 | ResNet-18 image model | public test | 1620 | 0.954 | 0.961 | 0.961 | 0.961 |  | final test |
| 3 | Vision transformer (DeiT-Small) | public test | 1620 | 0.951 | 0.958 | 0.959 | 0.958 |  | final test |
| 4 | Text + image, averaged | public test | 1620 | 0.970 | 0.974 | 0.975 | 0.975 |  | final test |
| 4 | Text + image, stacked (logistic regression) | public test | 1620 | 0.972 | 0.976 | 0.977 | 0.977 |  | final test |
| 0 | majority class | public validation | 1619 | 0.429 | 0.143 | 0.333 | 0.200 |  | always predicts none |
| 1 | PỌSI rule (believes the dropdown) | public validation | 1619 | 0.571 | 0.582 | 0.667 | 0.621 |  | claims simulated: honest for proof documents, random proof type for none |
| 2 | DistilBERT fine-tuned on OCR text | public validation | 1619 | 0.951 | 0.951 | 0.956 | 0.953 | 563.4 | distilbert-base-uncased, 256 tokens, 3 epochs |
| 2 | TF-IDF + lasso logistic regression | public validation | 1619 | 0.919 | 0.918 | 0.926 | 0.921 | 25.7 | {'clf__C': 10, 'tfidf__ngram_range': (1, 2)} |
| 2 | TF-IDF + logistic regression | public validation | 1619 | 0.937 | 0.933 | 0.942 | 0.938 | 3.2 | {'clf__C': 10, 'tfidf__ngram_range': (1, 2)} |
| 2 | TF-IDF + neural network (1 hidden layer) | public validation | 1619 | 0.934 | 0.933 | 0.937 | 0.935 | 13.6 | 256 hidden units, early stopping |
| 2 | TF-IDF + random forest | public validation | 1619 | 0.888 | 0.885 | 0.902 | 0.891 | 2.5 | {'clf__max_features': 0.05, 'clf__min_samples_leaf': 3, 'tfidf__ngram_range': (1, 2)} |
| 3 | ResNet-18 image model | public validation | 1619 | 0.945 | 0.954 | 0.953 | 0.954 | 321.5 | ImageNet pretrained, fine-tuned 2+8 epochs at 256px |
| 3 | Vision transformer (DeiT-Small) | public validation | 1619 | 0.941 | 0.949 | 0.952 | 0.950 | 651.3 | ImageNet pretrained, 2+8 epochs at 224px, lr 1e-4 |
| 4 | Text + image, averaged | public validation | 1619 | 0.966 | 0.971 | 0.971 | 0.971 |  | no training |
| 4 | Text + image, stacked (logistic regression) | public validation | 1619 | 0.966 | 0.971 | 0.972 | 0.971 |  | stacker trained on 5-fold out-of-fold predictions |
| 0 | majority class | synthetic test (held-out layouts) | 1100 | 0.091 | 0.008 | 0.091 | 0.015 |  |  |
| 1 | PỌSI rule (believes the dropdown) | synthetic test (held-out layouts) | 1100 | 0.909 | 0.827 | 0.909 | 0.866 |  | claims simulated: honest for proof documents, random proof type for none |
| 2 | DistilBERT fine-tuned on OCR text | synthetic test (held-out layouts) | 1100 | 0.926 | 0.938 | 0.926 | 0.929 |  | final test |
| 2 | TF-IDF + lasso logistic regression | synthetic test (held-out layouts) | 1100 | 0.924 | 0.938 | 0.924 | 0.927 |  | final test |
| 2 | TF-IDF + logistic regression | synthetic test (held-out layouts) | 1100 | 0.918 | 0.935 | 0.918 | 0.922 |  | final test |
| 2 | TF-IDF + neural network (1 hidden layer) | synthetic test (held-out layouts) | 1100 | 0.903 | 0.922 | 0.903 | 0.907 |  | final test |
| 2 | TF-IDF + random forest | synthetic test (held-out layouts) | 1100 | 0.913 | 0.929 | 0.913 | 0.917 |  | final test |
| 3 | ResNet-18 image model | synthetic test (held-out layouts) | 1100 | 0.780 | 0.786 | 0.780 | 0.745 |  | final test |
| 3 | Vision transformer (DeiT-Small) | synthetic test (held-out layouts) | 1100 | 0.781 | 0.800 | 0.781 | 0.767 |  | final test |
| 4 | Text + image, averaged | synthetic test (held-out layouts) | 1100 | 0.978 | 0.978 | 0.978 | 0.978 |  | final test |
| 4 | Text + image, stacked (logistic regression) | synthetic test (held-out layouts) | 1100 | 0.934 | 0.948 | 0.934 | 0.926 |  | final test |
| 2 | TF-IDF + logistic regression | synthetic test, Claude sample | 1092 | 0.919 | 0.935 | 0.919 | 0.923 |  | same pages Claude answered |
| 4 | Text + image, averaged | synthetic test, Claude sample | 1092 | 0.979 | 0.979 | 0.979 | 0.979 |  | same pages Claude answered |
| ref | Claude Opus 5, no training (reference) | synthetic test, Claude sample | 1092 | 0.988 | 0.988 | 0.988 | 0.988 |  | same pages Claude answered |
| 2 | TF-IDF + logistic regression, trained on kept layout parts | synthetic val, seen layout parts | 349 | 0.908 | 0.925 | 0.905 | 0.913 |  | layout check: diagnostic, not a headline result |
| 3 | ResNet-18, trained on kept layout parts | synthetic val, seen layout parts | 349 | 0.894 | 0.879 | 0.874 | 0.873 | 219.8 | layout check: diagnostic, not a headline result |
| 3 | Vision transformer (DeiT-Small), trained on kept layout parts | synthetic val, seen layout parts | 349 | 0.888 | 0.874 | 0.870 | 0.868 |  | layout check: diagnostic |
| 4 | Text + image, stacked, trained on kept layout parts | synthetic val, seen layout parts | 349 | 0.977 | 0.973 | 0.973 | 0.973 |  | layout check: diagnostic |
| 2 | TF-IDF + logistic regression, trained on kept layout parts | synthetic val, unseen layout parts | 246 | 0.886 | 0.927 | 0.886 | 0.902 |  | layout check: diagnostic, not a headline result |
| 3 | ResNet-18, trained on kept layout parts | synthetic val, unseen layout parts | 246 | 0.821 | 0.819 | 0.809 | 0.802 | 219.8 | layout check: diagnostic, not a headline result |
| 3 | Vision transformer (DeiT-Small), trained on kept layout parts | synthetic val, unseen layout parts | 246 | 0.801 | 0.787 | 0.775 | 0.766 |  | layout check: diagnostic |
| 4 | Text + image, stacked, trained on kept layout parts | synthetic val, unseen layout parts | 246 | 0.927 | 0.950 | 0.946 | 0.943 |  | layout check: diagnostic |
| 0 | majority class | synthetic validation | 917 | 0.088 | 0.008 | 0.091 | 0.015 |  | always predicts none |
| 1 | PỌSI rule (believes the dropdown) | synthetic validation | 917 | 0.912 | 0.828 | 0.909 | 0.866 |  | claims simulated: honest for proof documents, random proof type for none |
| 2 | DistilBERT fine-tuned on OCR text | synthetic validation | 917 | 0.942 | 0.954 | 0.941 | 0.945 | 563.4 | distilbert-base-uncased, 256 tokens, 3 epochs |
| 2 | TF-IDF + lasso logistic regression | synthetic validation | 917 | 0.942 | 0.956 | 0.941 | 0.946 | 25.7 | {'clf__C': 10, 'tfidf__ngram_range': (1, 2)} |
| 2 | TF-IDF + logistic regression | synthetic validation | 917 | 0.937 | 0.953 | 0.936 | 0.941 | 3.2 | {'clf__C': 10, 'tfidf__ngram_range': (1, 2)} |
| 2 | TF-IDF + neural network (1 hidden layer) | synthetic validation | 917 | 0.935 | 0.949 | 0.934 | 0.939 | 13.6 | 256 hidden units, early stopping |
| 2 | TF-IDF + random forest | synthetic validation | 917 | 0.924 | 0.940 | 0.923 | 0.928 | 2.5 | {'clf__max_features': 0.05, 'clf__min_samples_leaf': 3, 'tfidf__ngram_range': (1, 2)} |
| 3 | ResNet-18 image model | synthetic validation | 917 | 0.927 | 0.928 | 0.926 | 0.926 | 321.5 | ImageNet pretrained, fine-tuned 2+8 epochs at 256px |
| 3 | Vision transformer (DeiT-Small) | synthetic validation | 917 | 0.896 | 0.896 | 0.894 | 0.894 | 651.3 | ImageNet pretrained, 2+8 epochs at 224px, lr 1e-4 |
| 4 | Text + image, averaged | synthetic validation | 917 | 0.979 | 0.979 | 0.979 | 0.979 |  | no training |
| 4 | Text + image, stacked (logistic regression) | synthetic validation | 917 | 0.989 | 0.989 | 0.989 | 0.989 |  | stacker trained on 5-fold out-of-fold predictions |
