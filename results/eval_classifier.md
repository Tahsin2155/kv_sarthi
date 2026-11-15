# Classifier evaluation

Test questions: 67  |  threshold: 0.3
Accuracy: 0.940

```
              precision    recall  f1-score   support

   about_bot       1.00      1.00      1.00         5
     contact       0.75      0.86      0.80         7
       exams       1.00      1.00      1.00         8
  facilities       0.80      1.00      0.89         8
     goodbye       1.00      1.00      1.00         2
    greeting       1.00      1.00      1.00         4
out_of_scope       1.00      0.75      0.86         8
       rules       1.00      1.00      1.00         8
    subjects       1.00      0.86      0.92         7
      thanks       1.00      1.00      1.00         3
     timings       1.00      1.00      1.00         7

    accuracy                           0.94        67
   macro avg       0.96      0.95      0.95        67
weighted avg       0.95      0.94      0.94        67

```

Confusion matrix (rows = true, cols = predicted):

```
labels: about_bot, contact, exams, facilities, goodbye, greeting, out_of_scope, rules, subjects, thanks, timings
 5  0  0  0  0  0  0  0  0  0  0
 0  6  0  1  0  0  0  0  0  0  0
 0  0  8  0  0  0  0  0  0  0  0
 0  0  0  8  0  0  0  0  0  0  0
 0  0  0  0  2  0  0  0  0  0  0
 0  0  0  0  0  4  0  0  0  0  0
 0  2  0  0  0  0  6  0  0  0  0
 0  0  0  0  0  0  0  8  0  0  0
 0  0  0  1  0  0  0  0  6  0  0
 0  0  0  0  0  0  0  0  0  3  0
 0  0  0  0  0  0  0  0  0  0  7
```

Misclassified:

- "what electives are there": expected subjects, got facilities (0.34)
- "where is the school": expected contact, got facilities (0.46)
- "who is the president of america": expected out_of_scope, got contact (0.45)
- "what is the price of gold": expected out_of_scope, got contact (0.42)