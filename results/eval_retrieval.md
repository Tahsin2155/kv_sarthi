# Retrieval evaluation

Questions: 45  |  min score: 0.08

| Method | Top-1 | Top-3 |
|---|---|---|
| Old: hand-written keyword aliases | 37/45 (82%) | 38/45 (84%) |
| New: TF-IDF retrieval | 41/45 (91%) | 44/45 (98%) |

Misses (retrieval top-1):

- "how many classes are there in a day": expected Period duration, got Classes 9 and 10 subjects (keyword method: -)
- "how to get my answer sheet rechecked": expected Re-evaluation, got CBSE Board exams (keyword method: -)
- "what should i wear": expected Uniform, got Half-yearly exam (keyword method: -)
- "chemistry practical lab": expected Laboratories, got Practical exams and project marks (keyword method: Science stream subjects (Class 11-12))