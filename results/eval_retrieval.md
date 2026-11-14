# Retrieval evaluation

Questions: 45  |  min score: 0.08

| Method | Top-1 | Top-3 |
|---|---|---|
| Old: hand-written keyword aliases | 35/45 (78%) | 36/45 (80%) |
| New: TF-IDF retrieval | 41/45 (91%) | 43/45 (96%) |

Misses (retrieval top-1):

- "how many classes are there in a day": expected Period duration, got Classes 9 and 10 subjects (keyword method: -)
- "how to get my answer sheet rechecked": expected Re-evaluation, got CBSE Board exams (keyword method: -)
- "what should i wear": expected Uniform, got Half-yearly exam (keyword method: -)
- "what if i get hurt": expected Medical room, got School start time (keyword method: -)