# Classifier evaluation

Test questions: 72  |  threshold: 0.3
Accuracy: 0.944

```
              precision    recall  f1-score   support

   about_bot       1.00      1.00      1.00         5
     contact       0.83      1.00      0.91        10
       exams       1.00      1.00      1.00         8
  facilities       1.00      0.88      0.93         8
    greeting       1.00      1.00      1.00         5
out_of_scope       1.00      1.00      1.00         8
       rules       1.00      1.00      1.00         8
    subjects       1.00      0.86      0.92         7
  thanks_bye       1.00      1.00      1.00         5
     timings       1.00      0.75      0.86         8
     unknown       0.00      0.00      0.00         0

    accuracy                           0.94        72
   macro avg       0.89      0.86      0.87        72
weighted avg       0.98      0.94      0.96        72

```

Confusion matrix (rows = true, cols = predicted):

```
labels: about_bot, contact, exams, facilities, greeting, out_of_scope, rules, subjects, thanks_bye, timings, unknown
 5  0  0  0  0  0  0  0  0  0  0
 0 10  0  0  0  0  0  0  0  0  0
 0  0  8  0  0  0  0  0  0  0  0
 0  0  0  7  0  0  0  0  0  0  1
 0  0  0  0  5  0  0  0  0  0  0
 0  0  0  0  0  8  0  0  0  0  0
 0  0  0  0  0  0  8  0  0  0  0
 0  0  0  0  0  0  0  6  0  0  1
 0  0  0  0  0  0  0  0  5  0  0
 0  2  0  0  0  0  0  0  0  6  0
 0  0  0  0  0  0  0  0  0  0  0
```

Misclassified:

- "when does the school get over": expected timings, got contact (0.36)
- "school ka time kya hai": expected timings, got contact (0.48)
- "what electives are there": expected subjects, got unknown (0.30)
- "what games can we play at school": expected facilities, got unknown (0.25)