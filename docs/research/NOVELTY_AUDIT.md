# Novelty audit — what is actually new, and what is not

*2 January 2027. A second literature check, run specifically because the FYP
should rest on one defensible original claim. Citations were checked against
arXiv, the ACL Anthology, Semantic Scholar, publisher pages, GitHub and Zenodo
on this date; the log is at the end. Companion document:
[PROTOCOL_GAP_ANALYSIS.md](../PROTOCOL_GAP_ANALYSIS.md), which checks the
CAES9542 slide proposal against what the repository actually implements.*

## 1. Bottom line

There is **no defensible "better than all previous systems" claim**. No
head-to-head against the closest 2026 systems has been run, and the evidence
that does exist does not show superiority: on the 175 paired cases a structured
`deepseek-chat` judge agrees with the construction labels 168/175 (96%), about
as often as the deterministic checks (see [JUDGE_OBLIGATIONS.md](../../reports/JUDGE_OBLIGATIONS.md)).
The 65-question bank is small; the blind set does not exist yet.

The **one defensible new thing** is narrow but real:

> **Obligation-complete admission for financial citation verification.**
> A generated numeric answer is admissible only when its cited evidence covers
> the question's typed obligations — the value (support), the asked period, and
> the asked **reporting scope** — enforced deterministically *after* the answer
> is written. The new obligation is reporting scope; the new measure is the
> paired profile of **false admission per obligation class and refusal of
> sufficient evidence** at fixed retrieval.

The measured core is L1–L3. The *sufficiency* leg (L4) is a prototype: its
metric obligation now has one measurement (62/65 wrong-metric cases refused,
9/65 sufficient questions refused), but its semantic claims and
missing-operand condition are not substantiated. Do not sell "evidence
sufficiency" as the established result; sell the contract, with scope as the
original obligation, and label the rest **frontier**.

## 2. The claim in one sentence

For a numeric question $q$, generated answer $a$ and citation set $C$:

> $a$ is **admitted** iff the evidence in $C$ covers every obligation of $q$:
> L1 the claimed number occurs in a cited quote; L2 the cited row holds it in
> the period $q$ names; L3 the row's statement/note **scope** matches $q$; and
> (prototype) L4 the cited set covers the metric and operands $q$ requires.

The contribution is not any one check. It is (i) the **predicate** (all-or-
nothing admission of the written answer, on its citation set), (ii) the
**reporting-scope obligation** as a first-class deterministic post-hoc check,
and (iii) the **two-sided paired measurement** of false admission per obligation
and refusal of sufficient evidence. (i) and (iii) are a *measurement/contract*
contribution; (ii) is the one new *predicate* that the literature check did not
find anywhere else.

## 3. What the verified literature already occupies

| work (status, 2 Jan 2027) | what it already does | what it does not do |
|---|---|---|
| **FinGround** — Guo, Wu, Yiu, *ACL 2026 Industry Track*, arXiv:2604.23588 | verify-then-ground pipeline; decomposes generated answers into six financial claim types (numerical, temporal, entity-attribute, comparative, regulatory, computational); type-routed verification incl. formula reconstruction; table-cell citations; retrieval-equalised evaluation; 68–78% hallucination reduction | verdicts from NLI/8B classifiers, not a deterministic admission predicate; no reporting-scope (Group/Bank vs note vs segment) obligation; no refusal-cost / false-admission profile per obligation; no paired scope/year perturbations |
| **Physical Cell Attribution / Evidence Citations** — Kaya, public study + package, Zenodo 10.5281/zenodo.24726819, 1 Dec 2026 (not peer-reviewed) | deterministic post-hoc verification of a numerical claim against the printed PDF cell: row, heading, quotation; zero LLM; 0 false approvals on 1,497 controls; 80/114 FinTabNet positives vs 24/114 with a Docling grid; a **RAG mode** that checks an LLM answer's table numbers against cited cells before showing it | checks the claim **as written** (the cited value/heading); no question-implied period/scope obligations, no obligation coverage, no refusal-cost measurement, no scope-perturbation benchmark; its blind panels measured cell attribution for supplied claims, not end-to-end answer admissibility |
| **Same-Number Citation Swaps** — Xu et al., NeurIPS 2026 Agenthon workshop, arXiv:2610.08675 | paired counterfactual citation swaps (hold operands/arithmetic fixed; move citations between same-number cells) with equivalent-fact controls; evaluates the probabilistic verifier Jev on 96 FinQA questions (192 traces) plus 15 contrasts and 36 fresh pages; shows wrong-role citations pass and valid alternatives are withheld | evaluates one probabilistic verifier, not a deterministic gate; single-operation FinQA traces; no statement/note scope; no all-or-nothing answer admission; no full obligation profile |
| **EON-RAG** — Feng et al., *Expert Systems with Applications* (2026), DOI 10.1016/j.eswa.2026.135326 | question as a dependency graph of typed evidence obligations (company, period, metric, unit, **accounting scope**); graph-constrained evidence-set inference at **retrieval time**; predicts requirement/conflict coverage and missing roles | plans the evidence set before generation; not a post-hoc verifier of the written answer's citation set; no deterministic admission or refusal profile |
| **RePASs / RIRAG** — Gokhan et al. 2024; RIRAG-2025 shared task | reference-free, model-based obligation-coverage metric for regulatory QA: obligations = important sentences extracted from retrieved passages; entailment/contradiction scoring | model-based; obligations extracted from passages; regulatory, not financial tables; not an admission gate |
| **Sufficient Context** — Joren et al., ICLR 2025, arXiv:2411.06037 | context-sufficiency definition, LLM autorater, selective generation; models answer rather than abstain | generic; no citations, table cells or typed obligations; model-based |
| **RINSE** — arXiv:2609.37469 (2026) | evidence-gap detection *before* generation from three signals (question coverage, answerability, sufficiency); 0.837 vs 0.784 | pre-generation, general datasets, learned signals; no financial table scope, no deterministic gate |
| **Relevant Is Not Enough** — Park et al., FinNLP 2026 (ACL 2026.finnlp-1.32) | labels **decision-grade evidence** (credible, temporally valid, claim-matched, independently sufficient) on 750 expert-audited claim–passage pairs for 150 financial claims; 66.5% of relevant pairs are insufficient | web evidence for fact verification; no generated answer or citation gate; no deterministic checks; no tables |
| **FinRank** — Mansouri et al., arXiv:2608.07400 (2026) | 1,185 QA / 22 companies / 10-K-Q; gold evidence + 6,021 hard negatives across entities, periods and disclosure contexts; evidence retrieval benchmark | retrieval/reranking benchmark; no answer-level admission or refusal measurement |
| **CiteVQA** — Ma et al., arXiv:2605.12882 (2026) | 1,897 questions / 711 PDFs / 7 domains; element-level bounding-box citations; Strict Attributed Accuracy; attribution hallucination across 20 MLLMs | region-level attribution, not obligation coverage (period/scope/sufficiency); general documents |
| **FinDVer** — Zhao et al., EMNLP 2024 | 4,000 expert-annotated explainable claim-verification examples over long hybrid financial documents | static claims; no generated-answer admission; no scope/sufficiency obligations |
| **FinixDoc 2.0** — arXiv:2612.47992 (30 Dec 2026) | agentic financial document understanding; links every cited passage/number to its source location and **verifies citations on answer submission** | citation correspondence/audit within an agentic system (incl. a reviewer model); not question-obligation coverage, scope or sufficiency |
| **CAST** — Liu et al., FinNLP 2026 | Bayesian-inspired answer-level confidence via answer-support testing and a competing alternative; 1,286 financial questions; human-in-loop tool | confidence, not admission; no obligations; model-based |
| **ComplianceGPT** — Wang et al., KEOD 2026 | "citation-contract answerer" for compliance QA: deterministic identifier resolution, citation contract validation | compliance domain; clause/identifier level; not financial tables or reporting scope |
| **NumGuard-Fin** — Balisetty, MSc project (public GitHub) | certified **provenance-constrained decoding**; typed Evidence Ledger, bounded proof lattice, answer-level admissibility invariant, refusal; FinQA | decoding-time, not post-hoc verification of arbitrary answers; numeric certificates only; student artefact, not peer-reviewed |
| **HC-RAG** — arXiv:2608.12335 (2026) | evidence-centric RAG over filings; document-section-unit paths; typed evidence graph; Multi-Doc-2025 | retrieval; no post-hoc verification or refusal profile |
| **When LLMs Read Tables Carelessly** — ACL 2026 (Oral), arXiv:2606.32029 | measures and reduces data-referencing errors inside tables | table reading, not citation admission |
| **FinCriticalED** — arXiv:2511.14998 | OCR/vision fact-preservation benchmark (859 pages, 9,481 facts) | parsing fidelity, not verification |
| **Clean Scores, Buried Evidence…** — arXiv:2609.15319 | audit of agentic QA in financial due diligence; claim-level receipts, condition-aware scoring, human-adversarial verification | an evaluation/audit critique; not a deterministic admission contract |
| **EvidenceLens** (2606.23724), **GRACE** (2601.04525), **ChronoRAG-G** (Zenodo 22116070) | claim–evidence audit matrix; RL grounding+abstention; ordered evidence obligations for temporal retrieval | adjacent; none is a post-hoc deterministic obligation gate on financial answer citations |

**What this removes from the claim (do not claim it is new):** the
correct-answer/wrong-evidence failure (FinRank, FinGround, Same-Number,
CiteVQA); deterministic cell/quote verification (Kaya); sufficiency as a
concept (Sufficient Context, RINSE, Relevant Is Not Enough); typed
obligations including accounting scope *at retrieval* (EON-RAG); obligation
coverage as a metric (RePASs/RIRAG); paired citation swaps with
valid-alternative controls (Same-Number); post-hoc citation checks on answer
submission in financial documents (Kaya's RAG mode; FinixDoc 2.0); the term
"citation contract" (ComplianceGPT); answer-level admissibility/proof
obligations (NumGuard-Fin).

## 4. The remaining gap (what the search did **not** find)

As of the 2 Jan 2027 check, no work combines:

1. **answer-level, post-hoc, all-or-nothing admission** of a generated answer
   based on its cited set (not claim verdicts, not confidence, not retrieval);
2. **typed question obligations checked deterministically**, with **reporting
   scope** (primary statement vs notes vs segment/related party vs equity
   statement) as one of them;
3. **a paired perturbation benchmark that reports both directions for each
   obligation class** — false admission of a designed violation *and* refusal of
   sufficient evidence — with retrieval fixed and cases built from real annual
   report rows.

The nearest single work is FinGround (typed financial claims + table-cell
citations + retrieval-equalised evaluation) and the nearest measurement work is
Same-Number Citation Swaps (role swaps with controls). Neither checks
reporting scope post hoc, and neither reports a per-obligation admission/refusal
profile. Kaya's deterministic engine is the closest on support, but stops at the
claim's own cell. EON-RAG owns "obligations including accounting scope" at
retrieval time.

The project is therefore best described as **a new admission predicate plus a
new measurement protocol**, not a new phenomenon and not a better QA system.

## 5. Evidence the project already has (and does not have)

Measurements, from [SUFFICIENCY_BENCH.md](../../reports/SUFFICIENCY_BENCH.md) and
[OBLIGATION_BENCH.md](../../reports/OBLIGATION_BENCH.md):

| condition | L1 | +L2 | +L3 | +L4 (prototype) |
|---|---|---|---|---|
| sufficient (65) | 65/65 | 65/65 | 65/65 | 56/65 |
| fabricated (65) | 0/65 | 0/65 | 0/65 | 0/65 |
| wrong year (20) | 20/20 | 0/20 | 0/20 | 0/20 |
| wrong scope (25) | 14/25 | 14/25 | 0/25 | 0/25 |
| wrong metric, easy (65) | 65/65 | 65/65 | 65/65 | 3/65 |
| wrong metric, hard (60) | 60/60 | 60/60 | 60/60 | 60/60 |

- L1–L3 cost **zero** refusals on the 65 sufficient cases and close the
  fabricated / wrong-year / wrong-scope classes.
- L4's metric obligation catches 62/65 **easy** wrong-metric cases that L1–L3
  admit, but misses all 60 **hard** cases (which share a word such as "net" or
  "income" with the question) and refuses 9/65 sufficient answers. This is a
  **trade-off**, not a solved sufficiency gate; its rule is lexical.
- A structured `deepseek-chat` judge (shown question, answer, quotes, headers,
  locations) agrees with construction labels 168/175 (96%). The deterministic
  layer's case is auditability, reproducibility and the refusal accounting, not
  superior detection accuracy.

### Prompt-approximation model baselines (3 Jan 2027)

[reports/MODEL_VERIFIER_BENCH.md](../../reports/MODEL_VERIFIER_BENCH.md) runs two
prompt approximations of the published verifiers on the same paired cases:
`claim_support` (FinGround-style: claims supported by the cited evidence, not
whether the evidence answers the question) and `jev_style` (Same-Number/Jev-style
question-aware source support). Both use `deepseek-chat`, temperature 0.

On the **175-case ladder bench** (rejected counts; sufficient should be
*accepted*):

| condition | n | claim_support | jev_style | structured judge | det L1–L3 |
|---|---|---|---|---|---|
| sufficient | 65 | 3 | 6 | 4 | 2 |
| fabricated | 65 | 65 | 65 | 65 | 65 |
| wrong year | 20 | 10 | 3 | 19 | 20 |
| wrong scope | 25 | 0 | 2 | 23 | 25 |

On the **190-case metric bench** (rejected; sufficient should be *accepted*):

| condition | n | claim_support | jev_style | structured judge | det L3 | det L4 |
|---|---|---|---|---|---|---|
| sufficient | 65 | 1 | 5 | 3 | 0 | 9 |
| wrong metric, easy | 65 | 64 | 65 | 65 | 0 | 62 |
| wrong metric, hard | 60 | 53 | 56 | 56 | 0 | 0 |

Reading: claim-level and source-support verifiers **miss question-implied
period and scope** — 10/20 and 0/25 for claim_support, 3/20 and 2/25 for
jev_style — while the deterministic L2/L3 checks reject all 20/20 and 25/25.
A structured obligation judge is the real competitor: it reaches 19/20 and
23/25 on period/scope, and beats the prototype L4 metric rule. These are prompt
approximations of FinGround/Jev on `deepseek-chat`, not their published systems;
the actual engines were not run. The deterministic case is auditability and
consistency on the period/scope obligations, not superiority over a strong
obligation judge.

### Head-to-head with the structured judge (2 Jan 2027)

- **175 four-condition cases** ([JUDGE_OBLIGATIONS.md](../../reports/JUDGE_OBLIGATIONS.md)):
  judge inadmissible 4/65 sufficient, 65/65 fabricated, 19/20 wrong-year,
  23/25 wrong-scope; deterministic rejects 2/65, 65/65, 20/20, 25/25. The two
  are close on L1–L3; the deterministic side is slightly stronger on period
  and scope, the judge slightly more cautious on sufficient.
- **190 metric-bench cases** ([OBLIGATION_BENCH_JUDGE.md](../../reports/OBLIGATION_BENCH_JUDGE.md)):
  the judge rejects **3/65** sufficient, **65/65** easy wrong-metric and
  **56/60** hard wrong-metric; the deterministic L4 metric rule rejects
  **9/65**, **62/65** and **0/60**. On the metric obligation the judge is
  clearly stronger than L4. **L4 cannot be the novelty.** The contribution has
  to rest on the contract, the reporting-scope obligation and the two-sided
  measurement (and on auditability/reproducibility), not on ad hoc accuracy.

Missing, before the claim is safe:

- **the actual systems**: prompt approximations of FinGround-style claim support
  and Jev-style source support, plus a structured obligation judge, now exist on
  both paired benches (tables above); the real FinGround, Jev and Kaya engines
  and a geometry cell binder still have to be run on the same cases;
- a **human blind set** (protocol, template and a validator exist; not
  collected) and a **second filing at scale**: BOC HK has 10 auto-mapped
  questions, now **7/10** under the current configuration — too small for the
  generalisation claim;
- **obligation extraction** is now explicit code (`Obligations`,
  `extract_obligations`) but remains lexical: L1–L3 are header/graph checks, L4
  is heuristic; it is not a semantic parser of arbitrary questions;
- L4's **missing-operand** condition is not measured (the operand rule is
  largely redundant once L1 plus `computation` requires the operands to be
  cited); call it open rather than done;
- the scope benchmark is 25 cases on **one** filing.

## 6. What would falsify the claim

1. A strong model verifier (FinGround-style, or a structured prompt judge)
   matches the ladder's **false-admission and refusal profile** on the same
   paired cases; then the contribution is at most a reproducible definition, not
   a capability.
2. Reporting scope adds no value once a judge/model reads the section metadata;
   or the 0/25 scope result is an artefact of the 25 constructions.
3. L4's metric obligation cannot be made to work beyond lexically disjoint
   distractors (already true for the hard cases).
4. Blind human adjudication shows the "insufficient" cases were not actually
   insufficient, or the "sufficient" cases were ambiguous.

## 7. The shortest safe version of the thesis claim

> We formalise financial citation verification as a deterministic post-hoc
> **admission contract**: a generated answer is shown only when its cited
> evidence covers the question's obligations — the number, its year, and its
> reporting scope — and we measure, with paired perturbations, both what the
> contract admits wrongly and what it refuses though sufficient. The new
> obligation is reporting scope; support and period extend deterministic cell
> attribution, and a prototype metric obligation exposes the refusal-cost
> trade-off that the fourth level must solve.

One-line pitch (use this in the viva):

> *A citation is admissible only when its evidence covers the question's
> obligations. The number and its year are cell-level; the new obligation is
> **reporting scope**; and the measure is how much the contract lets through
> versus how much it refuses.*

Do **not** say: "we are the first to verify citations/financial claims/evidence
sufficiency", "we solve hallucination", "our deterministic checks beat LLM
judges", or "we implemented the multimodal + permission + GraphRAG pipeline".
The first two are false as novelty claims; the third is not supported by
[JUDGE_OBLIGATIONS.md](../../reports/JUDGE_OBLIGATIONS.md); the last is false —
see [PROTOCOL_GAP_ANALYSIS.md](../PROTOCOL_GAP_ANALYSIS.md).

## 8. Cited sources checked on 2 January 2027

- FinGround: [arXiv:2604.23588](https://arxiv.org/abs/2604.23588) (ar5iv HTML),
  ACL 2026 Industry Track (confirmed by arXiv comments / citation record).
- Evidence Citations / Physical Cell Attribution:
  [GitHub](https://github.com/kayaturkay1-ctrl/evidence-citations),
  [study deposit](https://doi.org/10.5281/zenodo.24726819),
  [public data](https://doi.org/10.5281/zenodo.24731971) — package v0.9.0,
  1 Dec 2026; no peer-reviewed publication found.
- Same-Number Citation Swaps: [arXiv:2610.08675](https://arxiv.org/abs/2610.08675)
  (NeurIPS 2026 Agenthon workshop; arXiv comments).
- FinRank: [arXiv:2608.07400](https://arxiv.org/abs/2608.07400).
- CiteVQA: [arXiv:2605.12882](https://arxiv.org/abs/2605.12882).
- EON-RAG: [DOI 10.1016/j.eswa.2026.135326](https://doi.org/10.1016/j.eswa.2026.135326)
  (Semantic Scholar metadata; publisher abstract).
- RePASs / RIRAG: [RIRAG-2025 systems paper, arXiv:2412.11567](https://arxiv.org/abs/2412.11567)
  and ACL 2025.regnlp-1.8.
- Sufficient Context: [arXiv:2411.06037](https://arxiv.org/abs/2411.06037),
  [Google Research blog](https://research.google/blog/deeper-insights-into-retrieval-augmented-generation-the-role-of-sufficient-context/).
- RINSE: [arXiv:2609.37469](https://arxiv.org/abs/2609.37469).
- Relevant Is Not Enough: [ACL Anthology 2026.finnlp-1.32](https://aclanthology.org/2026.finnlp-1.32/).
- CAST: [ACL Anthology 2026.finnlp-1.26](https://aclanthology.org/2026.finnlp-1.26/).
- FinDVer: [ACL Anthology 2024.emnlp-main.818](https://aclanthology.org/2024.emnlp-main.818/).
- FinixDoc 2.0: [arXiv:2612.47992](https://arxiv.org/abs/2612.47992).
- ComplianceGPT: [SCITEPRESS 2026](https://www.scitepress.org/Papers/2026/153102/153102.pdf).
- NumGuard-Fin: [GitHub](https://github.com/Prash2712/16262865_NumGuard-Fin-Implementation).
- When LLMs Read Tables Carelessly: [arXiv:2606.32029](https://arxiv.org/abs/2606.32029)
  (ACL 2026 Oral).
- FinCriticalED: [arXiv:2511.14998](https://arxiv.org/abs/2511.14998).
- EvidenceLens: [arXiv:2606.23724](https://arxiv.org/abs/2606.23724).
- GRACE: [arXiv:2601.04525](https://arxiv.org/abs/2601.04525).
- ChronoRAG-G: [Zenodo 22116070](https://zenodo.org/records/22116070).
- HC-RAG: [arXiv:2608.12335](https://arxiv.org/abs/2608.12335).
- Clean Scores, Buried Evidence, and Confident Wrong:
  [arXiv:2609.15319](https://arxiv.org/abs/2609.15319).
