# Anticipated questions and short answers

Five minutes of Q&A is typically 3–4 questions. Answers below are deliberately
short; each ends with where the evidence lives. If you do not know, say
"not measured" and name what would measure it.

## Claim and novelty

**What is the contribution in one sentence?**
Obligation-complete admission: a generated financial answer is admitted only if
its cited evidence covers the question's obligations — the number, its year, and
its **reporting scope** — checked deterministically after generation, with a
paired profile of false admission per obligation and refusal of sufficient
evidence. The new obligation is reporting scope; L4 sufficiency is a prototype.
Evidence: `docs/research/NOVELTY_AUDIT.md`, slide 9.

**How is this different from prior citation/attribution work?**
It is narrower than it sounds. Deterministic cell/quote checks exist (Kaya's
Evidence Citations, Dec 2026, with a post-hoc RAG mode); typed obligations
including accounting scope exist at retrieval (EON-RAG, ESWA 2026) and as a
model metric (RePASs/RIRAG); claim-level verification exists (FinGround, ACL
2026 Industry — HKU); sufficiency exists as a concept/autorater (Sufficient
Context, RINSE, decision-grade evidence, FinNLP 2026); paired citation swaps
exist for a probabilistic verifier (Same-Number Citation Swaps, 2026).
Unoccupied: answer-level, post-hoc, deterministic obligation admission that
includes reporting scope, measured on both sides. Evidence:
`docs/research/NOVELTY_AUDIT.md`, slide 9.

**What is the single thing that is new?**
Reporting scope as a post-hoc deterministic obligation (Group/Bank vs note vs
segment vs equity-statement) — plus the two-sided obligation profile. The
phenomenon, cell verification, sufficiency and obligations are prior art.

**Isn't FinGround (HKU, ACL 2026 Industry) the same?**
No. FinGround decomposes generated answers into six financial claim types and
classifies support with NLI/8B models; it reports hallucination rate and
table-cell citations. It does not check the cited set against the question's
obligations deterministically after generation, does not check reporting
scope, and does not report refusal cost. It is the closest work and the first
baseline to run.

**Kaya's Evidence Citations already verifies cells deterministically and post
hoc — what is left?**
Kaya verifies the claim as written against the cell, row and heading it names;
it cannot see the question's obligations. A 2023 value correctly cited as 2023
passes; a note row for a Group question passes. Our L2 compares to the
question's year; L3 to its scope. Kaya is the baseline for L1/L2.

**EON-RAG already uses typed evidence obligations including accounting scope.**
At retrieval time, to plan an evidence set; it does not verify a written
answer's citation set or report false admission and refusal. Ours is post-hoc
admission.

**Same-Number Citation Swaps already tests wrong-role vs valid citations in a
paired way.**
They evaluate a probabilistic verifier (Jev) on calculation traces; we define
a deterministic gate and add reporting scope and the refusal side. Their
paired controls are the closest measurement precedent — run Jev as a baseline.

**Sufficient Context / RINSE / Relevant Is Not Enough already measure
sufficiency.**
Conceptually yes; they use model autoraters or labels on generic/web evidence
and do not gate a written answer's citations. Our L4 is a prototype: it refuses
9/65 sufficient answers and catches 62/65 easy wrong-metric cases but misses
all 60 hard shared-word cases. We do not claim sufficiency is solved.

**So is your system better than these?**
No. On the 175 paired cases a structured judge matches the construction labels
168/175 (96%), and on the 190 metric-bench cases it beats the L4 metric rule
(3/65 sufficient refused, 65/65 easy wrong-metric, 56/60 hard, vs 9/65, 62/65,
0/60 for L4). The contribution is the contract and the measure (reporting
scope plus the two-sided profile) and its auditability; a capability claim
needs the actual FinGround/Jev/Kaya systems on the same cases, not just prompt
approximations.

**What do claim-level verifiers do on your paired cases?**
Prompt approximations of FinGround-style claim support and Jev-style source
support miss question-implied period and scope: on 20 wrong-year and 25
wrong-scope constructions, claim-support rejects 10 and 0, Jev-style 3 and 2,
while the deterministic L2/L3 reject 20 and 25. A structured obligation judge —
the fair strong competitor — reaches 19 and 23. These are prompt approximations
on `deepseek-chat`, not the published systems.

**So L4 is not your novelty?**
Correct. L4 (sufficiency) is a prototype and a measured trade-off; a model judge
is stronger on its metric rule. The novelty is reporting scope plus the
answer-level admission predicate and the paired two-sided measurement.

**What would falsify your claim?**
The actual FinGround/Jev/Kaya engines or a prompt judge matching the ladder's
false-admission and refusal profile on the same paired cases; reporting scope
adding nothing beyond a model reading section metadata; or blind labels
disagreeing. See `docs/research/NOVELTY_AUDIT.md` §6.

**Did you implement the multimodal / permission / GraphRAG solution from the
earlier slides?**
No. The repository is the citation-verification protocol: Docling/PyMuPDF
units, BM25 + bge-small, reranker, the scope graph, and the chart arm. It does
not implement ERNIE OCR, BGE-M3, DeepSeek V4 Flash as answerer, ColPali,
authorization-first retrieval, GraphRAG or a relational DB. That was the old
plan; see `docs/PROTOCOL_GAP_ANALYSIS.md`.

**Is this just an LLM judge in disguise?**
No — L1–L4 are deterministic. But a structured LLM judge shown the quotes,
headers and locations agrees with the construction labels 168/175, so the
deterministic gate's case is auditability, reproducibility and refusal
accounting, not detection superiority. An earlier judge without reference
answers could not see wrong values (46/54 correct accepted, 9/11 wrong
accepted). Evidence: `reports/JUDGE_OBLIGATIONS.md`.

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
questions, 7/10 under the current configuration) and FinanceBench (external).
The 10-question set is small and auto-mapped; a second filing at scale is a
final-report item. `docs/SPEC.md` §8.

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
BOC HK: 10 questions, 7/10 under the current configuration (6/10 on the older
one); small and auto-mapped, so it is a sanity check, not a generalisation
claim. FinanceBench gives the broader external check. TAT-QA was downloaded for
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
Head-to-head against the verified prior art on the same paired cases
(FinGround-style verifier, Jev-style judge, Kaya's cell engine); the blind-30
with a second annotator; BOC HK under the frozen configuration. Finish L4 or
drop sufficiency from the claim. No new features unless they move one of those.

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
