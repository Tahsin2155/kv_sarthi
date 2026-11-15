# Cross-validation on the teammates' questions

202 questions, 6 folds (about 67% train / 17% validation / 17% test per round). Every question is tested exactly once. Numbers are mean ± standard deviation over the folds.

| Training data | Intent correct | Answer correct (offline) |
|---|---|---|
| A: starter set only | 78.3% ± 2.5% | 90.6% ± 3.1% |
| B: starter + synthetic | 79.7% ± 3.1% | 90.8% ± 3.6% |
| C: starter + synthetic + teammates (final) | 94.5% ± 3.5% | 97.0% ± 3.4% |
| C + tuned thresholds | 94.5% ± 3.5% | 97.0% ± 3.4% |

## Tuning on the validation fold

| Fold | Test n | Chosen confidence threshold | Chosen follow-up confidence | Test intent (default / tuned) | Test answer (default / tuned) |
|---|---|---|---|---|---|
| 0 | 40 | 0.3 | 0.6 | 95.0% / 95.0% | 100.0% / 100.0% |
| 1 | 36 | 0.3 | 0.6 | 94.4% / 94.4% | 91.7% / 91.7% |
| 2 | 34 | 0.4 | 0.6 | 97.1% / 97.1% | 100.0% / 100.0% |
| 3 | 31 | 0.3 | 0.6 | 87.1% / 87.1% | 93.5% / 93.5% |
| 4 | 31 | 0.3 | 0.6 | 96.8% / 96.8% | 100.0% / 100.0% |
| 5 | 30 | 0.3 | 0.6 | 96.7% / 96.7% | 96.7% / 96.7% |

Defaults in config.py: confidence threshold 0.3, follow-up confidence 0.6.

## Per topic (final design, all folds together)

| Topic | n | Intent | Answer |
|---|---|---|---|
| 1. Saying hi to the bot | 6 | 6/6 (100%) | 6/6 (100%) |
| 2. Saying bye | 9 | 8/9 (89%) | 8/9 (89%) |
| 3. Saying thanks | 7 | 6/7 (86%) | 6/7 (86%) |
| 4. Asking what the bot can do | 9 | 9/9 (100%) | 9/9 (100%) |
| 5. School start/end time (summer, winter, Saturday) | 14 | 14/14 (100%) | 14/14 (100%) |
| 6. Assembly, lunch break, period length | 13 | 12/13 (92%) | 12/13 (92%) |
| 7. Holidays and vacations | 13 | 10/13 (77%) | 13/13 (100%) |
| 8. Office hours, school phone/email/address | 9 | 9/9 (100%) | 9/9 (100%) |
| 9. Subjects in class 9 and 10 | 12 | 12/12 (100%) | 12/12 (100%) |
| 10. Streams and subjects in class 11 and 12 | 14 | 14/14 (100%) | 14/14 (100%) |
| 11. Exam dates (unit tests, pre-boards, boards) | 12 | 12/12 (100%) | 10/12 (83%) |
| 12. Exam pattern, marks split, passing marks | 12 | 12/12 (100%) | 12/12 (100%) |
| 13. Results, report cards, PTM, re-evaluation | 13 | 13/13 (100%) | 13/13 (100%) |
| 14. Library | 12 | 10/12 (83%) | 12/12 (100%) |
| 15. Labs (science and computer) | 12 | 11/12 (92%) | 12/12 (100%) |
| 16. Sports and playground | 11 | 10/11 (91%) | 10/11 (91%) |
| 17. School bus / transport | 12 | 12/12 (100%) | 12/12 (100%) |
| 18. Medical room / first aid | 12 | 11/12 (92%) | 12/12 (100%) |

## Questions the final design got wrong (intent or answer)

- topic 14: "how many books can i borrow" -> intent unknown (intent wrong, answer ok)
- topic 15: "does our school have separate physics, chemistry and biology labs?" -> intent subjects (intent wrong, answer ok)
- topic 2: "byee, thank you!" -> intent thanks (intent wrong, answer wrong)
- topic 3: "thank you for your help" -> intent about_bot (intent wrong, answer wrong)
- topic 11: "when does the next exam start" -> intent exams (intent ok, answer wrong)
- topic 7: "is school closed tomorrow" -> intent unknown (intent wrong, answer ok)
- topic 6: "what is the duration of each class" -> intent contact (intent wrong, answer wrong)
- topic 7: "tell me about school holidays" -> intent unknown (intent wrong, answer ok)
- topic 14: "library kitne baje band hoti hai" -> intent timings (intent wrong, answer ok)
- topic 16: "sports period kab hota hai" -> intent timings (intent wrong, answer wrong)
- topic 7: "school ki chutti kab hai" -> intent exams (intent wrong, answer ok)
- topic 11: "exam schedule kya hai" -> intent exams (intent ok, answer wrong)
- topic 18: "what should i do if i feel sick at school" -> intent unknown (intent wrong, answer ok)