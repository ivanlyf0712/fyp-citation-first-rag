# Scripts

Current-pipeline scripts first; experiments and legacy last. All run with the
project venv (`.venv314/bin/python`).

## Corpus build / maintenance
`build_unit_corpus.py` (PDF → units), `parse_extras.py`, `parse_financebench.py`,
`merge_corpus.py`, `corpus_stats.py`, `fetch_filings.py` (HKEX annual reports),
`fetch_financebench_pdfs.py`, `build_financebench_vectors.py`, `build_graph.py`,
`build_corpus_auto_questions.py`, `clean_bank.py`, `recode_bank.py`, `audit_bank.py`.

## Main evaluation
`score_agent.py` — the agent on a question set (the main number);
`compare_systems.py` — agent + baselines; `compare_v2_report.py`, `stats_report.py`
(CIs, McNemar); `judge_obligations.py`, `judge_natural.py`, `judge_big.py`;
`sufficiency_bench.py`, `ladder_eval.py` (L1–L4 pairs); `obligation_bench.py`
(metric obligation, wrong-metric easy/hard); `judge_metric_bench.py`
(structured-judge head-to-head on those cases); `model_verifier_bench.py`
(FinGround-style / Jev-style prompt baselines on both benches); `ops_eval.py`, `multihop_eval.py`;
`restriction_eval.py`, `enforcement_eval.py`;
`entity_scope_eval.py`, `scale_eval.py`, `eval_corpus_auto.py`,
`financebench_eval.py`, `retry_failed_items.py`.

## Baselines
`baseline_chunk_rag.py`, `baseline_llamaindex.py`, `baseline_llamaindex_citation.py`,
`baseline_no_check.py`, `baseline_page_image.py`, `page_image_arm.py`,
`page_image_arm_tiled.py`, `page_pixel_eval.py`, `figure_pixel_eval.py`.

## Charts / vision
`chart_agent_eval.py`, `chart_auto_eval.py`, `chart_query_eval.py`,
`build_figures.py`, `read_figures.py`, `apply_figures.py`.

## Selection experiments (mostly negative results)
`consistency_eval.py`, `fewshot_eval.py`, `select_eval.py`,
`select_reasoner_eval.py`, `selection_baselines.py`, `ranker_train.py`,
`finetune_reranker.py`, `reranker_compare.py`, `train_paraphrase_reranker.py`,
`make_paraphrase_training.py`, `adapt_embedder.py`, `hyde_label_eval.py`.

## Retrieval experiments
`retrieval_refine.py` (the four arms), `retrieval_arms.py`, `vector_eval.py`.

## Demo / utility
`demo.sh`, `demo_cli.py`, `ask.py`, `smoke_doc.py`, `new_filing.py`,
`validate_ingest.py`, `validate_blind_set.py` (blind sheet → question file),
`reproduce.sh`.

## Legacy (archived synthetic-corpus direction, kept for provenance)
`build_corpus.py`, `run_eval.py`, `retrieval_eval.py`, `ocr_degradation.py`,
`visual_eval.py` — these import `finrag.legacy.*`.
