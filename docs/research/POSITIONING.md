# Positioning — the claim to defend

*26 December 2026. Grounded in [LITERATURE.md](LITERATURE.md).*

## The landscape in one paragraph

Citation support is measured at passage level (ALCE, Attributed QA, CiteEval);
sufficiency is measured with model autoraters (Sufficient Context, RINSE) or
planned at retrieval time (Feng et al., 2026); deterministic cell attribution now
has a precedent (Kaya's 2026 technical report, 0 false approvals on 1,497 controls;
not peer-reviewed); the phenomenon of "numerically correct, grounded in the wrong
evidence" is independently documented (FinRank, FinGround, Same-Number Citation
Swaps, CiteVQA). **Cell lookup is occupied. Scope-aware retrieval planning is
occupied. The phenomenon is not a discovery any more.**

## What is left, and what we will claim

**Claim.** For numeric questions over financial reports, answer admissibility can
be made a *deterministic, post-hoc contract*: parse the question into obligations
(metric, entity, period, unit, accounting scope, operands), and show the answer
only when the cited evidence set covers every obligation. The residue that L1
support cannot see — a real number, cited, from the wrong row, year or scope — is
exactly the set of violated obligations.

**What is new in that claim** (not the phenomena, the *predicate*):

1. obligations are checked **after** the model has written its answer, on the
   citation set, not at retrieval time and not by a second model;
2. the obligation classes are **typed** (period / scope / operands / metric), and
   each is closed by a separate deterministic check with its own failure mode;
3. the evaluation reports **both directions** — acceptance of insufficient
   evidence and refusal of sufficient evidence — as a risk–coverage curve.

No paper found in the scan does 1–3 for financial tables: Sufficient Context and
RINSE use learned autoraters over generic data; FinGround is model-based and
reports a "structure-aware alignment" gap as its residual; Feng et al. plan the
evidence set before answers exist; Kaya's engine stops at one cell; ALCE/CiteEval
are passage-level attribution.

## Evidence already in hand

| obligation class | check | result on 65 controlled cases |
|---|---|---|
| support | every number in a cited quote | fabrication 0/65 accepted (was 65/65 at L0) |
| period | cited row's column matches the asked year | wrong year 0/20 accepted (was 20/20) |
| scope | statement family / note topic matches the question | wrong scope 0/25 accepted (was 14/25) |
| sufficiency | operands, metric, year column for a computed answer | costs 9/65 sufficient answers (14%) |

Sources: [SUFFICIENCY_BENCH.md](../../reports/SUFFICIENCY_BENCH.md), [LADDER.md](../../reports/LADDER.md).
The graph behind scope has 7,048 nodes and 14,701 edges for the Bohai filing.

## Evidence at scale

Merging the five English filings (75,591 units) drops value-R@5 from ~0.9 to
**0.06** for the same questions without a company name: retrieval returns another
bank's row. Entity scope at the document level is the same failure as L3 one
scale up ([SCALE.md](../../reports/SCALE.md)). It adds a further obligation class —
*entity* — to the contract.

## A correction on model choice (26 Dec)

The earlier `deepseek-reasoner` paraphrase gain (0.76) was measured with the
700-token cap, which leaves reasoning models with empty visible content part of
the time. With the cap raised to 4,000: concept 0.64, paraphrase A 0.58,
paraphrase B 0.50 — no better than `deepseek-chat` (0.86 / 0.67 / 0.60), and more
rejections. **Changing the selection model is not an accuracy lever.** Records:
[IMPROVEMENTS.md](../../reports/IMPROVEMENTS.md).

## Experiments that would make it a paper

1. **Expand to 120–150 paired cases across three filings** (Bohai, BOC HK and a
   new English filing), 20 per condition: sufficient, missing operand, wrong
   period, wrong scope, wrong unit/scale, evidence removed. Double-annotate 30.
2. **Risk–coverage curves** for L1 → L1+L2 → +L3 → +L4, retrieval fixed. Report
   false acceptance per condition and false rejection of sufficient cases.
3. **Compare with a strong model verifier** (FinGround-style atomic claim check)
   and a Sufficient-Context-style prompt judge. If a judge matches the
   deterministic gate, the contribution is reduced; if it does not, that is the
   result.
4. **External check** on the public FinanceBench sample (150 open-book questions)
   and FinRank hard negatives for wrong-evidence detection.
5. **LLM-as-judge agreement** (already 0.93–0.95, kappa 0.81–0.87) as a secondary
   control, not the primary metric.

## What not to claim

- that the phenomenon is new (FinRank, FinGround, Citation Swaps, CiteVQA);
- that cell-level year checking is new (Kaya, 2026);
- that scope-aware retrieval is new (Feng et al., 2026; HC-RAG);
- any "multimodal graph pipeline" framing: charts were extracted once
  (0.60 accuracy) and page-image retrieval (CLIP) scored 3/14, 4/19.

## Three-month plan (to April 2027)

| weeks | work | output |
|---|---|---|
| 1–3 | freeze obligation schema; write 120 paired cases on 3 filings; double-annotate 30 | paired benchmark |
| 4–7 | deterministic obligation checks; bind claims to cells with geometry; scope via graph; sufficiency gate | revised verifier |
| 8–10 | ablations L1→L4, risk–coverage, model-verifier and prompt-judge baselines | main table and figure |
| 11–13 | external validation (FinanceBench sample, FinRank); error analysis; write-up | final report |

## One-line pitch

*Numbers survive verification because they are in the page; answers do not,
because the page may not be the right one. We check the obligations a citation
must cover — period, scope, operands, metric — and measure what it costs to
refuse the rest.*
