# How well does question matching work?

The Exam Evidence Map makes two decisions without AI:

1. Which syllabus topic does a question belong to?
2. Do two questions from different papers ask the same thing?

## Result

Measured on 50 questions about Operating Systems and Database Systems.

| Measure | Result |
| --- | --- |
| Question linked to the right topic, or rightly to none | **42 of 50 (84%)** |
| Reworded pairs found | **10 of 10** |
| Joined pairs that really ask the same thing | **10 of 10** |

Seven of the eight topic mistakes are questions left without a topic. The app lists those separately, so nobody is misled. One question was linked to a wrong topic.

Run it yourself from the project folder:

```powershell
.\venv\Scripts\python.exe -m tests.evaluate_matching
```

It also prints every mistake. The test suite fails if the result gets worse.

## How it was measured

- The matcher was designed on the Machine Learning sample files only. The 50 questions cover two other subjects and were written before the matcher was run on them.
- The first run joined 14 pairs, and 4 of them were wrong. The cause was a bug: the number "Q1" was counted as a subject word. After that one fix, all 10 joined pairs were right.
- The other mistakes were not used to adjust the matcher, because that would make the score look better than it is.

## Limits of this result

- The set is small, and the questions are short and clearly worded. Real papers will be harder.
- Claude, the AI assistant used to build the project, wrote and labelled the questions. They are not from real exams. A fair next step is for a student or teacher to label 50 questions from real papers.
- Matching uses shared words. It cannot link "How does a database recover from a crash?" to "log-based recovery", or "ER diagram" to "Entity Relationship" unless a document explains the short form.
- Notes coverage ("In notes", "Only mentioned", "Not found") has been checked only on the sample files.

Gemini embeddings could match by meaning. This score is the baseline they need to beat.

## How it works

1. Remove everyday words and exam words such as "explain", and reduce the rest to their roots.
2. Learn short forms that the documents explain, such as "Principal Component Analysis (PCA)".
3. Link a question to the topic that shares its most distinctive words. Leave it unlinked when the topic explains less than 30% of the question's key words.
4. Join questions from different papers when they share at least half of their key words.

Code: [text_match.py](../services/text_match.py), [evidence_map.py](../services/evidence_map.py), [pyq_engine.py](../services/pyq_engine.py). Data: [matching_evaluation.json](../tests/data/matching_evaluation.json).
