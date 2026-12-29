# External labelled data (29 December 2026; FinanceBench scoring corrected 30 December)

Free/open labelled financial-QA sets downloaded from HuggingFace (Kaggle needs an
account token; none was available, so no Kaggle data was used).

## 1. FinanceBench — open-source subset

- **Source:** HuggingFace `PatronusAI/financebench` (file `financebench_merged.jsonl`),
  [paper arXiv:2311.11944](https://arxiv.org/abs/2311.11944). Licence **CC BY-NC 4.0**
  (research use, attribution) — not for redistribution.
- **Size:** 150 questions, 84 source documents (10-K, 10-Q, 8-K, earnings), with
  verbatim evidence strings and evidence page numbers; question types
  metrics-generated / domain-relevant / novel-generated (50 each).
- **Downloaded:** 63 of 84 PDFs (21 links returned 403); 8,888 pages; parsed with
  the same build_unit_corpus (OCR off) into `annotations/corpus/financebench/`
  (63 docs parsed; one parse timeout).
- **Use:** external validation set (`scripts/financebench_eval.py`). Of the 150
  answers, **52 are a single numeric quantity** and 98 are prose; 38 of the 52
  have a parsed document. The first evaluator instead took the first number
  anywhere in an answer, so it scored 94 items, 56 of them qualitative. Re-read
  on the numeric subset only: 10 admitted correct, 5 admitted wrong, 14 correct
  withheld, 9 wrong withheld (cached run; see FINANCEBENCH.md and
  FINANCEBENCH_RESCORE.md). The evaluator was fixed on 30 Dec: numeric-gold
  filter, full answers, shown/withheld outcomes, and money-like years
  (`$2,018 million`) are no longer dropped as years. Rerun for the final number.
- **Caveat:** US 10-K/10-Q formatting (dollars in millions, "Table of Contents"
  pages), different from HK annual reports; our question bank is unaffected.

## 2. TAT-QA (dev)

- **Source:** HuggingFace `next-tat/TAT-QA`, file `tatqa_dataset_dev.json`,
  [paper arXiv:2105.07624](https://arxiv.org/abs/2105.07624). Licence CC BY 4.0.
- **Size:** 274 documents, **1,644 questions**: 706 arithmetic, 690 span,
  216 multi-span, 32 count; table 752, table+text 513, text 379; each with
  derivation/answer.
- **Use:** secondary corpus for arithmetic/aggregation question types and
  derivations — the planned "sum/rank/find-all" extension. Tables are JSON,
  not PDFs, so it is not fed to the PDF pipeline; it informs question design and
  the arithmetic toolkit.
- **Not yet run** through our pipeline.

## Why these

- Both are labelled, free, and widely cited; together they cover single-document
  numerical QA (FinanceBench) and table arithmetic (TAT-QA).
- The HKEX corpus (88 filings, 574,430 units) remains the main evaluation corpus.
