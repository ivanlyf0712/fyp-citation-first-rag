# Domain-adapted embedder

Trained on 1788 generated questions from 14 other English filings; Bohai questions never seen.

| set | n | base dense value-R@5 | adapted dense value-R@5 |
|---|---|---|---|
| concept | 14 | 0.57 | 0.79 |
| paraphrase A | 19 | 0.26 | 0.26 |
| paraphrase B | 10 | 0.70 | 0.50 |
| label-derived | 31 | 0.77 | 0.90 |

## Why the split

Generated questions are literally "What was the <label>?" — the adapted model
learns the filings' label vocabulary, so label-word questions improve (concept
+0.22, label-derived +0.13). Paraphrases use words the labels never contain
("what did it cost to run the business"), and nothing in the training set
teaches that mapping. The gap is vocabulary, not capacity.
