# Literature scan — citation verification for financial-report QA

*26 December 2026. Coverage 2023–2026, emphasis 2025–2026. Venue where known; arXiv-only items are preprints. All links checked 26 Dec 2026.*

## 2 January 2027 update (second scan)

A second scan was run for the final positioning. It confirms the 26 Dec picture
and adds four direct precedents:

- **Kaya's Evidence Citations** now ships a **post-hoc RAG verification mode**
  (deterministic cell/quote checks before an answer is shown): the deterministic
  cell level is occupied; see [NOVELTY_AUDIT.md](NOVELTY_AUDIT.md). The public
  package/study is Zenodo 10.5281/zenodo.24726819 (1 Dec 2026, not peer-reviewed).
- **EON-RAG** (Feng et al., *Expert Systems with Applications*, DOI
  10.1016/j.eswa.2026.135326) already represents a question as typed evidence
  obligations, **including accounting scope**, for retrieval-time set completion.
  Obligations are not ours; post-hoc admission still is.
- **FinixDoc 2.0** (arXiv:2612.47992, 30 Dec 2026) verifies citations on answer
  submission in an agentic financial-document framework (reviewer model).
- **Obligation coverage** is an existing RAG metric (`RePASs`, Gokhan et al.
  2024; RIRAG-2025) and **decision-grade evidence** is an existing financial
  fact-verification label (Park et al., FinNLP 2026, 750 expert-audited pairs).
  **CAST** (Liu et al., FinNLP 2026) gives answer-level evidence confidence.

The defensible remaining claim is therefore narrow: **answer-level, post-hoc,
deterministic obligation admission with reporting scope, and a paired two-sided
profile of false admission and refusal**. See
[NOVELTY_AUDIT.md](NOVELTY_AUDIT.md) for the verified table and the gaps.

## 1. Landscape

- **Citation support is now measured, but at passage level.** [ALCE](https://arxiv.org/abs/2305.14627) (Gao et al., EMNLP 2023) introduced automatic citation precision/recall; [Attributed QA](https://arxiv.org/abs/2212.08037) (Bohnet et al., Google Research, 2023) added human attribution judgments; [CiteEval](https://aclanthology.org/2025.acl-long.1574/) (Xu et al., ACL 2025) argues binary NLI is a weak proxy and scores citations against query and full retrieval context; an [ACL 2026 survey](https://arxiv.org/abs/2508.15396) (Schreieder et al.) catalogues 134 papers and 300 metrics. [CiteVQA](https://arxiv.org/abs/2605.12882) (Ma et al., 2026) extends attribution to element-level bounding boxes and documents "attribution hallucination": correct answers with wrong regions. None checks that a number has the right reporting role, year, unit or scope.
- **Financial claim verification is active and largely model-based.** [FinDVer](https://aclanthology.org/2024.emnlp-main.818/) (Zhao et al., EMNLP 2024) benchmarks claim entailment and explanation over long hybrid documents; [FinGround](https://arxiv.org/abs/2604.23588) (Guo, Wu and Yiu, ACL 2026 Industry) decomposes answers into six financial claim types, type-routes verification and grounds claims with table-cell citations (68% hallucination reduction under retrieval-equalised evaluation). FinGround reports its largest residual error on computational and table-dependent claims, "lacking structure-aware alignment".
- **The table failure has a name, and deterministic cell lookup now has a precedent.** [When LLMs Read Tables Carelessly](https://arxiv.org/abs/2606.32029) (Yang et al., ACL 2026) measures data-referencing errors and trains a critic; [Same-Number Citation Swaps](https://arxiv.org/abs/2610.08675) (Xu et al., NeurIPS 2026 Agenthon workshop) holds operands and arithmetic fixed, moves citations between equal-valued cells, and shows a probabilistic verifier both passes wrong-role citations and rejects valid alternatives. Kaya's 2026 public study [Physical Cell Attribution for Numerical Claim Verification in PDF Tables](https://doi.org/10.5281/zenodo.24726819) reports a deterministic PDF word-geometry cell binder with 0 false approvals on 1,497 controls and 80/114 FinTabNet positives approved and audited versus 24/114 with a Docling grid. It assumes templated claims and full-row quotations; I verified the Zenodo package/PyPI engine but found no peer-reviewed publication: treat it as concurrent technical work and direct prior art to L2.
- **Sufficiency and abstention are crowded, mostly at the model level.** [Sufficient Context](https://arxiv.org/abs/2411.06037) (Joren et al., ICLR 2025) defines context sufficiency, shows models often answer rather than abstain, and uses an autorater for selective generation; [RINSE](https://arxiv.org/abs/2609.37469) (Chen, Hua and Xiao, 2026) reports 12 generators answering 40.0–99.3% of insufficient-evidence questions even when instructed to abstain, and scores sufficiency from question plus evidence alone (0.837 vs a 0.784 frontier-API baseline); [GRACE](https://arxiv.org/abs/2601.04525) (Zhao et al., 2026) trains grounding and abstention with reinforcement learning. Closest to L3/L4, [Evidence obligation networks](https://doi.org/10.1016/j.eswa.2026.135326) (Feng et al., Expert Systems with Applications, online 2026) plan evidence-set completion over company, fiscal period, unit and consolidation scope—at retrieval time, not as a post-hoc check on a written answer.
- **Financial QA datasets supply reasoning/retrieval gold, not citation-verification labels.** [FinQA](https://arxiv.org/abs/2109.00122) (Chen et al., EMNLP 2021) and [TAT-QA](https://arxiv.org/abs/2105.07624) (Zhu et al., ACL 2021) provide expert numerical/hybrid table–text questions with gold programs/evidence; DocFinQA (Reddy et al., ACL 2024, [arXiv:2401.06915](https://arxiv.org/abs/2401.06915)) extends FinQA to full SEC reports; [FinDER](https://arxiv.org/abs/2504.15800) (Choi et al., ICAIF 2025) has 5,703 query–evidence–answer triplets; [FinanceBench](https://arxiv.org/abs/2311.11944) (Islam et al., 2023) supplies open-book numeric questions (150 public cases; 10,231 total); Multi-Doc-2025 (HC-RAG, 2026) has 2,327 cross-company/year/table QA; [FinRank](https://arxiv.org/abs/2608.07400) (Mansouri et al., 2026) has 1,185 questions, gold passages and 6,021 hard negatives and explicitly targets a "numerically correct" answer "grounded in the wrong evidence". None grades a generated answer's citations for row, year or scope.
- **Graph RAG improves evidence selection, not adjudication.** [GraphRAG](https://arxiv.org/abs/2404.16130) (Edge et al., Microsoft, 2024) builds entity/community summaries for global questions; [HC-RAG](https://arxiv.org/abs/2608.12335) (Chen et al., 2026) organises filings into typed document/section/text/table/metadata evidence graphs and releases Multi-Doc-2025; [EvidenceLens](https://arxiv.org/abs/2606.23724) (Gu et al., 2026) aligns atomic claims to passages, table cells and chart regions in a visual claim–evidence matrix, exposing support gaps and contradiction. These are strong retrieval/audit scaffolding, but none is an answer-level deterministic verifier of year, scope and sufficiency.
- **Multimodal and agentic retrieval is ahead of verification.** [ColPali/ViDoRe](https://arxiv.org/abs/2407.01449) (Faysse et al., ICLR 2025) and [ViDoRAG](https://arxiv.org/abs/2502.18017) (Wang et al., EMNLP 2025) make page-image retrieval and agentic visual search strong; [Self-RAG](https://arxiv.org/abs/2310.11511) (Asai et al., ICLR 2024) and [CRAG](https://arxiv.org/abs/2406.04744) (Yang et al., NeurIPS 2024) use model critiques/evaluators to trigger retrieval or abstention. [FinCriticalED](https://arxiv.org/abs/2511.14998) (He et al., 2025) shows OCR can corrupt numbers, dates, monetary units and entities. The project's CLIP baseline is dated, and its charts are caption-only (0.60 accuracy); CiteVQA's region-level errors show why "right answer, wrong region" survives.

**Positioning consequence.** The phenomenon is no longer novel by itself: FinRank, FinGround, Same-Number Citation Swaps and CiteVQA all document correct-answer/wrong-evidence failures. Cell lookup is occupied by Kaya's deterministic engine; scope-aware evidence-set completion is occupied at retrieval time by Feng et al., and FinRank/FinGround target related evidence-scope problems. The remaining defensible space is **answer-level, post-hoc, deterministic verification that treats reporting scope and evidence sufficiency as explicit obligations** — an integration/contract contribution, not a claim to have discovered the phenomenon or the cell check.

## 2. What each line verifies

| Work (venue/status) | What it verifies | Level | Gap relative to this project |
|---|---|---|---|
| [ALCE](https://arxiv.org/abs/2305.14627) (EMNLP 2023) | citation support, correctness, fluency | citation | Passage support via NLI; no numeric role/year/scope, no refusal gate |
| [Attributed QA](https://arxiv.org/abs/2212.08037) (2023) | attribution against human gold | citation | Generic; no table or numeric semantics |
| [CiteEval](https://aclanthology.org/2025.acl-long.1574/) (ACL 2025) | citation quality vs query/full context | citation | Passage-level; not a structured evidence check |
| [RAGChecker](https://arxiv.org/abs/2408.08067) (NeurIPS 2024) | claim entailment, precision/recall | sentence | LLM judge; no cells, role, year or scope |
| [Sufficient Context](https://arxiv.org/abs/2411.06037) (ICLR 2025) | context sufficiency and selective generation | sufficiency | Generic autorater; no citation units or table structure |
| [RINSE](https://arxiv.org/abs/2609.37469) (2026) | pre-generation evidence-gap detection | sufficiency | General datasets, learned signals; no financial tables |
| [FinDVer](https://aclanthology.org/2024.emnlp-main.818/) (EMNLP 2024) | claim entailment/explanation from hybrid documents | sentence | Static claims; no generated-answer citation gate, no scope |
| [FinGround](https://arxiv.org/abs/2604.23588) (ACL 2026 Industry) | atomic financial claims and table-cell citations | sentence/citation | Model-based; reports a structure-aware table alignment gap; no scope/sufficiency |
| [When LLMs Read Tables Carelessly](https://arxiv.org/abs/2606.32029) (ACL 2026) | table data-referencing errors | token/sentence | Within-table QA, not PDF provenance; critic, not a citation gate |
| [Same-Number Citation Swaps](https://arxiv.org/abs/2610.08675) (NeurIPS 2026 workshop) | role support under equal-valued citation swaps | sentence/citation | One probabilistic verifier; no deterministic scope/sufficiency |
| [Physical Cell Attribution](https://doi.org/10.5281/zenodo.24726819) (public study, 2026) | deterministic cell selection and value match | token/citation | Templated claims, cell-only; no answer-level scope/sufficiency; not peer-reviewed |
| [FinRank](https://arxiv.org/abs/2608.07400) (2026) | intended entity/period/context evidence | citation/evidence-scope | Retrieval benchmark; no answer or citation verification |
| [HC-RAG](https://arxiv.org/abs/2608.12335) (2026) | typed evidence-graph localisation | citation/evidence-scope | Retrieval; no claim verifier or refusal |
| [EvidenceLens](https://arxiv.org/abs/2606.23724) (2026) | claim–evidence support and contradiction | sentence/citation | Visual analytics prototype; model alignment, no deterministic numeric checks |
| [Feng et al.](https://doi.org/10.1016/j.eswa.2026.135326) (ESWA, online 2026) | evidence-set completion incl. consolidation scope | evidence-scope/sufficiency | Retrieval-time planning; no post-hoc answer gate |
| [CiteVQA](https://arxiv.org/abs/2605.12882) (2026) | answer plus bounding-box citation | citation | Region-level; no table row/year/accounting scope |

**L2 note.** Docling grids under-cover positive cells versus local word geometry in Kaya's panels; benchmark the current binder and allow abstention.

## 3. Three candidate selling points

### S1 — Evidence-set sufficiency as a checked contract (strongest)
- **Claim.** For numeric financial questions, answer admissibility can be made deterministic: parse the question into typed obligations (metric, entity, period, unit/scale, accounting scope, and operands needed for a change/ratio); admit an answer only if the cited set covers *every* obligation. This turns "the context looks relevant" into an auditable test and catches the residue L1 cannot: a real number in a real row, but with a missing second operand, wrong period or wrong scope.
- **Why new/credible.** Sufficient Context and RINSE establish that relevance is not sufficiency, but rely on LLM autoraters over generic datasets; FinGround's own residual is table structure; Feng et al. complete evidence sets at retrieval time; Kaya's cell binder stops at a cell. I found no deterministic, post-hoc, table-aware sufficiency gate for prose answers. High judge agreement on ordinary labels does not test role swaps (Same-Number), and the contract explains the measured 4/4 wrong-row/year residue.
- **Experiment.** Use two bank filings and 60–90 numeric questions, balanced across answerable, missing-operand, wrong-year, wrong-row and wrong-scope conditions. Build *paired* evidence sets that vary support while controlling word overlap and position (RINSE's discipline), and annotate 30 twice. Compare L1, L1+L2, +L3 and +L4; add RINSE/Sufficient Context-style judges and a FinGround-style model verifier. Report false acceptance, false rejection, coverage and risk–coverage/strict attributed accuracy.
- **Hardness.** **High.** Obligation extraction and avoiding over-refusal are the substance; the answer set must be large enough to estimate both error types.

### S2 — Reporting-scope verification (medium; best as an obligation class inside S1)
- **Claim.** Group/consolidated versus segment/note scope is a first-class, machine-checkable attribution dimension. A Group-level question answered from a note or segment can be rejected from section path, table caption and header even when the numeral, year and row look correct. L3 is a concrete instance of this.
- **Why new/credible.** Accounting-scope conflicts are named by Feng et al.; FinRank's intended entity/period/disclosure context and FinGround's claim types motivate the same concern, but these evaluate retrieval or model support, not post-hoc scope on a completed answer. I found no scope-labelled verification benchmark for annual reports. This is less occupied than cell lookup, but narrower than S1.
- **Experiment.** Build 30–50 Group-vs-note/segment cases where the same numeral appears in different scopes; check deterministic metadata against the question's scope; measure scope precision/recall, false rejects and end-to-end coverage on two filings. Include prior-year and unit swaps as controls.
- **Hardness.** **Medium.** Depends heavily on parse quality and section metadata; enterprise-group structures and GAAP/IFRS presentation vary.

### S3 — A public counterfactual citation benchmark (weakest)
- **Claim.** Financial reports repeat numerals, so a controlled perturbation suite—same-number swaps, row/year/unit/scope swaps, and evidence removal—is needed to measure false acceptance of citation verifiers and can be released with the questions and sources.
- **Why new/credible.** The phenomenon is documented (FinRank; Same-Number Citation Swaps; CiteVQA), and Kaya's controls and the swap study are partial precedents. I found no public *answer-level* benchmark with human-audited labels across all of these perturbation types.
- **Experiment.** 100–150 controlled cases across two filings, double annotation, evaluating L1–L4 and two model baselines; report per-perturbation false-accept, abstention and strict attributed accuracy.
- **Hardness.** **Low–medium.** It is mostly measurement/data and the least novel of the three; use it to support the paper, not as the paper.

## 4. Strongest direction and three-month programme

**Recommendation: make S1 the depth, with S2 as one obligation class and S3 as the evaluation.** The dissertation's claim should be: *deterministic, answer-level evidence-sufficiency contracts for financial table QA catch the residue that number matching and cell lookup miss, while quantifying the cost in unnecessary refusals.* More defensible than scope alone (Feng et al. already plan scope) or cell lookup (Kaya), it makes L4 operational. Position against FinGround (model-based; table-structure gap), FinRank (retrieval, not verification), RINSE/Sufficient Context (generic learned sufficiency), and Feng et al. (retrieval-time completion). Adopt FinGround's retrieval-equalised protocol and RINSE's paired controls.

Three months, concrete:

1. **Weeks 1–3: contract and paired benchmark.** Freeze the obligation schema; write 80 questions (20 answerable, 20 missing operand, 20 wrong period/row, 20 wrong scope) on the existing Bohai report plus a second bank filing. Generate paired sufficient/insufficient evidence, preserve real layout, and double-annotate 30 cases. Record answerability and admissible-evidence-set labels separately from "is the answer correct".
2. **Weeks 4–7: implement.** Add section hierarchy, table title, column headers and unit metadata to the units. Bind one numeric claim to a cell with a deterministic geometry-based check (benchmark against Kaya's engine); add L3 scope equality and L4 obligation coverage. Require the agent to cite every operand and return page/bbox; on failure, withhold or request more evidence.
3. **Weeks 8–10: ablations and strong baselines.** L1 → L1+L2 → +L3 → +L4; RINSE/Sufficient Context-style prompt judge; FinGround-style atomic claim verifier; retrieval-only scope-aware retrieval; retrieval-equalised evaluation. Report false accepts by perturbation *and* false rejects/coverage; include a risk–coverage curve and a small human audit of judge errors.
4. **Weeks 11–13: external validation and write-up.** FinDVer for claim-level support; FinRank for wrong-role evidence; Multi-Doc-2025 for cross-year/company scope; the 150 public FinanceBench cases for realistic numeric questions; CiteVQA's finance subset for bbox citation sanity checks. Add the second filing and error analysis. Do not make charts the core: with caption-only figures and 0.60 chart accuracy, a vision extension would mostly measure OCR/VLM noise; CiteVQA already owns region-level attribution. "Multimodal" should be scoped honestly to text+tables, with charts as future work.

The highest-value result is a **risk–coverage curve with retrieval fixed**: L3/L4 should reject designed insufficient evidence while retaining most sufficient evidence; otherwise report a negative finding about deterministic gates.

## 5. Datasets for external validation

No public benchmark labels answer-level numeric citation verification at the row/year/scope level; they supply answer, claim or evidence labels. All below can be evaluated offline after download; model calls still need an API or local LLM.

| Dataset | Content | Best use here | Offline / caveat |
|---|---|---|---|
| [FinanceBench](https://huggingface.co/datasets/PatronusAI/financebench) | 10,231 open-book numeric QA total; public HF sample of 150 with evidence; filing PDFs linked from GitHub | Realistic numeric questions; period/entity probes | Public sample downloadable; full set by request; PDFs via GitHub |
| [FinDER](https://huggingface.co/datasets/Linq-AI-Research/FinDER) | 5,703 query–evidence–answer triplets; 10-K ZIP | Evidence retrieval with acronym-heavy queries | HF; CC BY-NC 4.0; full corpus ZIP |
| [FinDVer](https://github.com/yilunzhao/FinDVer) | Claim verification with entailment labels, explanations and relevant context; reports included | Claim-level support/refusal tests | Public repo; at access 2,400 claims (test+testmini; paper: 4,000) |
| [Multi-Doc-2025](https://huggingface.co/datasets/Anonymous-Team-HC-RAG/Multi-doc-2025) | 2,327 QA over 179 10-Ks, 87 companies, cross-company/year/table | Cross-year and cross-entity scope tests | HF, CC BY 4.0; full docs included |
| [FinRank](https://github.com/datanxt/FinRank) | 1,185 QA, gold passages and 6,021 hard negatives; 22 companies | Right-entity/period/role evidence, wrong-evidence controls | Public JSONL, annotations CC BY 4.0; passages only, not full filings |
| FinQA / TAT-QA / [DocFinQA](https://huggingface.co/datasets/kensho/DocFinQA) | Expert numerical/hybrid QA with gold programs/evidence; DocFinQA extends to full reports | Operand and arithmetic unit tests; long-context retrieval | Public GitHub/HF; DocFinQA ~4.7 GB |
| [CiteVQA](https://huggingface.co/datasets/opendatalab/CiteVQA) | 1,897 questions over 711 PDFs in seven domains (including finance); element-level bbox citations | Bounding-box attribution and multimodal sanity checks | Public HF/GitHub; finance slice may be small |
| [FinCriticalED](https://huggingface.co/datasets/TheFinAI/FinCriticalED) | 859 pages, 9,481 expert facts: numeric, temporal, monetary unit, reporting entity, concept | OCR/extraction fidelity before blaming verification | HF gated; access request required |

**Bottom line.** Use FinDVer and FinRank to validate claim support and wrong-evidence detection; use Multi-Doc-2025 and FinanceBench for scope/period external tests; use CiteVQA only for page/bbox citation checks. Build the answer-level sufficiency set yourself—that gap is the project's opportunity.
