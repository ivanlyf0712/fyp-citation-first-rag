# External labelled data (29 December 2026)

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
- **Use:** external validation set (`scripts/financebench_eval.py`). 126 of 150
  answers contain a number (24 are qualitative); 117 questions have a parsed doc;
  97 numeric questions have a document — result: 6 admitted correct, 39 correct
  but withheld, 46 wrong, 6 declined (see FINANCEBENCH.md).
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
