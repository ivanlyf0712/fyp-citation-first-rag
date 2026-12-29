# Reranker: base vs paraphrase-trained (29 paraphrase questions)

Candidates: BM25 top-20 + dense top-20, RRF top-20; reranked by each model.

| metric | base | paraphrase-trained |
|---|---|---|
| top-1 value correct | 5/29 | 7/29 |
| value in top-5 | 9/29 | 11/29 |
