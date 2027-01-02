# Anticipated questions and short answers

Five minutes of Q&A is typically 3–4 questions. Answers below are deliberately
short; each ends with where the evidence lives. If you do not know, say
"not measured" and name what would measure it.

## Claim and novelty

**What is the contribution in one sentence?**
Deterministic post-hoc evidence-sufficiency contracts — every number, its year,
its statement/note scope, and (prototype) the obligations the question imposes —
plus a paired benchmark that measures false acceptance per class and the refusal
cost. Evidence: `docs/SPEC.md` §1, slide 4.

**How is this different from prior citation/attribution work?**
Prior work verifies values or cell-year attribution (Kaya 2026, FinGround,
FinRank, Citation Swaps, CiteVQA). Ours is an admission contract over obligations
with a paired perturbation benchmark that isolates each obligation and measures
the cost of refusing. Evidence: `docs/research/POSITIONING.md`,
`docs/research/LITERATURE.md`.

**Is this just an LLM judge in disguise?**
No. L1–L4 are deterministic; the LLM judge is a measuring instrument in one
ablation. With no reference answer the judge accepted 46/54 correct and 9/11
wrong natural answers — it cannot see wrong values. Evidence:
`reports/JUDGE_OBLIGATIONS*.md`.

**Is the LLM generating the answer a problem for "deterministic"?**
Generation is the LLM's job; admission is deterministic and reproducible. We
report what the verifier admits, not what a score says. Evidence: `docs/SPEC.md` §7.

**Can the verifier be gamed?**
Not by inventing numbers — every number must appear in a cited quote. It can be
over-inclusive: citing extra rows is not penalised, and L1 does not check that
the quote answers the question; L3/L4 partly mitigate, minimality is future work.
Say so; it is one of the limitations.

## Data and instrument

**Why only one filing?**
It is the controlled pilot: one 277-page HKEX report, everything auditable. The
main claim is method + measurement; second-filing evidence is BOC HK (10
questions, 0.60 on the older configuration) and FinanceBench (external).
Final-report item: BOC HK under the frozen configuration. `docs/SPEC.md` §8.

**Weren't the questions written by you?**
Yes, that is why there is an item audit, a codebook and an adjudication: 35/65
flagged, 24 accepted by the author as valid paraphrases, 11 resolved by rule;
41/65 clean. The blind-30 with a second annotator is still pending — the honest
gap. Evidence: `docs/ADJUDICATION.md`, `reports/AUDIT_QUESTION_BANK.md`.

**Why 65 questions and not hundreds?**
Each item needs a sourced gold (row, column, page) and a judgement; 65 is what
could be audited, frozen and reused. Statistical power is limited; the
per-set/per-item outcomes are reported. `reports/FROZEN_RESULTS.md`.

**Why is the headline a range (59–63/65)?**
Run-to-run variance from the API and decoding; the protocol says report the
range and per-item outcomes, not a best run. Frozen protocol mean 61.75; all
eight runs span 59–64 (mean 62.4), with post-refactor controls 62, 63, 64.
`docs/FREEZE.md`, `reports/FROZEN_RESULTS.md`.

**Why did the gold change (C11/C12/PA02…)? Score management?**
Five golds were corrected from sourced HKEX/IFRS definitions after the audit; the
codebook was applied before the frozen runs and is documented with sources; the
bank is frozen by hash. Caveat: 24 paraphrases were accepted by the author, a
judgement call. `docs/CODEBOOK_SOURCES.md`, `docs/FREEZE.md`.

**Are the questions fair / unambiguous?**
The clean subset is 41/65; one paraphrase was rewritten (PA19); the remaining
flags were adjudicated. On clean items the system scores 39/41 in the earlier
configuration. The unseen-30 shows the wording effect separately.

**What is the corpus?**
88 filings, 17,430 pages, 574,430 units (HKEX, EN + ZH); plus 63 parsed
FinanceBench 10-K/Q documents, 306,526 units, and TAT-QA (table arithmetic).
Evidence: `reports/CORPUS.md`, `docs/EXTERNAL_DATA.md`.

## Method

**How do you check the year (L2)?**
Reads the header row above the cited row, maps the asked year to a column, and
checks the number is in that cell; skipped (and counted separately) when the
header does not align, e.g. one-column prose. Computed aggregates are excluded
from the L2 check.

**How do you check scope (L3)?**
Each unit carries section, context and statement/note type; a segment or
related-party row requires a scope word in the question; an equity-statement
row requires equity evidence. This fixed a page cross-reference false positive
(page 269). Evidence: `finrag/kg.py`, `reports/ENFORCEMENT.md`.

**What exactly is L4?**
Successive obligations: year, two operands for comparison/ratio questions, and
metric naming overlap with the cited row. It is opt-in and prototype: 56/65
answers covered, 9/65 sufficient answers refused. The trade-off is the point.

**How is correctness scored?**
`score_answer`: correct / wrong / rejected / declined are separate. The claim is
the first number in the admitted answer, matched within 0.1% relative with
scale/sign tolerance; codebook alternatives are reported separately from strict
scoring. Evidence: `finrag/verify.py`.

**Is one API model a limitation?**
Yes: `deepseek-chat`, temperature 0. The verifier is model-agnostic; the
sensitivity to a stronger answer model is untested. Fine-tuning the answer model
is not the claim and would risk tuning to the bank.

**Why didn't you fine-tune the retriever/reranker?**
Tried: a paraphrase-trained reranker improved pair ranking but not end-to-end
answers; an adapted embedder helped concept recall but hurt paraphrase. Negative
results are documented (5,193 training pairs). Evidence:
`reports/RERANKER_PARAPHRASE.md`, `reports/ADAPTED_EMBED.md`.

**Why query rewriting and a reranker?**
BM25 + bge-small + RRF + bge-reranker-base is cheap and on-device; one rewrite
call plus deterministic finance synonyms. HyDE/label expansion was tried and
hurt on the 29-question set; it is off by default. `reports/RETRIEVAL_ARMS.md`.

## Results and statistics

**Why is the agent only 53/65 on the tables when the frozen bank is 59–63?**
Different question banks and configurations: the baseline comparison is the v2
bank (explicit periods, before the codebook corrections and the table-ranking
fixes); the frozen bank is v5/v6 with adjudication. Never quote them as one
number. Evidence: `reports/COMPARE_V2.md`, `docs/FREEZE.md`.

**Is the improvement over LlamaIndex significant?**
On the v2 bank, McNemar: LlamaIndex default 0.005, chunk 0.037,
CitationQueryEngine 0.002, CLIP <0.001. Checks-off vs agent: p=0.62 — the
guarantee came with ~no aggregate accuracy cost on that bank. On 65 items the
CIs are wide; the paired design is what makes the comparison meaningful.

**What does verification-off vs on show?**
Single run on v2: 55 vs 53 correct, but checks-off admits invented numbers and
wrong-year/scope claims; verification converts those into refusals. The paired
benchmark quantifies it: L1 0/65, L2 0/20, L3 0/25 admitted.

**What's the LLM judge for?**
To check that exact-match scoring is not the only operationalisation: agreement
168/175 on paired obligations after conventions; without a gold it cannot detect
wrong values. It is a check on the instrument, not the verifier.

**Where does the system still fail?**
Right row, wrong obligation; ambiguous questions; retrieval misses (declined);
US-filing conventions; complex tables. No unsupported number has been admitted as
correct in the paired benchmark; the residue is selection and sufficiency.

## Multimodal

**Is "multimodal" really covered?**
Three inputs: text, tables (as rows), figures/charts. Chart path: search the
labels printed inside each figure box, then read the crop with a vision model —
5/5 end to end; automatic localisation 4/5 top-1. Whole-page pixel retrieval is
still far below text (31/65 tiled CLIP vs 59–63 text). Evidence:
`reports/CHART_AGENT.md`, `reports/PAGE_IMAGE_ARM_TILED.md`.

**Why not ColPali?**
We tested the cheap version (tiled CLIP, same weights): 16→31/65, ceiling 35/65;
the gap is the generic image encoder, not resolution. A ColPali-style
page-patch retriever is the right upgrade; it needs training and is future work.

**Does the vision reader need an API?**
It supports an API or a local Qwen2.5-VL-3B reader. Local accuracy is
resolution-limited: 4/5 at 900 px, 1/5 at 512 px. `reports/CHART_AUTO.md`.

**How is a chart question localised?**
Figure-label BM25 index over labels printed inside figure boxes (5/5 gold figure
at top-1); captions are fallback. No oracle ids.

## Outside the bank

**What is the FinanceBench result?**
After filtering to the numeric-gold subset (38 items, 63 parsed US filings):
7 admitted correct, 15 correct but withheld, 8 wrong admitted, 8 wrong withheld
(final live run, full answers). The earlier 94-item table mixed qualitative
answers and must not be quoted; the 38-item cached re-read (10/14/5/9) is
superseded. Evidence: `reports/FINANCEBENCH.md`.

**Why are 15 correct answers withheld there?**
The codebook is HKEX-shaped: US 10-K scope conventions, derived quantities and
rounding. The verifier is conservative out of domain. Dense retrieval did not
change it; two parser bugs were fixed (`FY2018`, `$2,018 million`).

**Second filing status?**
BOC HK: 10 questions, 0.60 under the older configuration. That is the
generalisation evidence we have; a frozen run is next. TAT-QA was downloaded for
table arithmetic but is not yet used.

**Why did the unseen number change from 18/30 to 22/30?**
The first generated draft took the first number in the quote as gold, so a label
digit ("Tier 1") could become the gold; the fixed generator reads the 2024 column
through the parsed header and logs every gate verdict. The corrected set is
22/30; the 18/30 draft is superseded. Evidence: `reports/UNSEEN30.md`.

## Limitations, ethics, future

**Biggest weakness?**
Instrument + one filing: 65 author-written questions, unseen set falls to 0.60,
blind-30 still pending. That is why we report ranges and the unseen number.

**What would you do with two more months?**
Blind-30 with a second annotator; BOC HK frozen run; tighten L3/L4. No new
features unless they move one of those.

**What about data licences?**
FinanceBench is CC-BY-NC-4.0 (research use); TAT-QA CC-BY-4.0; HKEX filings are
public. Sources and licences are in `docs/EXTERNAL_DATA.md`.

**How do I reproduce a number?**
`bash scripts/reproduce.sh` (needs the API key); frozen hashes in
`docs/FREEZE.md`; 75 tests and ruff clean. Question set, gold, required units
and outcome per item are kept.

## If you do not know

Say: "That is not measured yet — the closest measurement is X, and the experiment
would be Y." Do not improvise a number. The most likely such questions are about
stronger answer models, human evaluation beyond the blind-30, and ColPali.
