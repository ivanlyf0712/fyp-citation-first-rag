# Positioning — the claim to defend

*2 January 2027. Re-audited against arXiv / ACL Anthology / Semantic Scholar /
GitHub / Zenodo. The full verified landscape and citations are in
[NOVELTY_AUDIT.md](NOVELTY_AUDIT.md). The 26 December version of this file was
too broad and is superseded.*

## The one defensible claim

> **Obligation-complete admission.** A generated numeric answer is admissible
> only when its cited evidence covers the question's typed obligations: the
> value (support), the asked period, and the asked **reporting scope** —
> enforced deterministically after the answer is written — and we measure, with
> paired perturbations at fixed retrieval, both false admission per obligation
> and refusal of sufficient evidence.

The novel *predicate* is reporting scope (Group/Bank vs notes vs segment /
related party vs equity statement) checked post hoc on the citation set. The
novel *measure* is the two-sided obligation profile. The project is not a new
phenomenon and not a better QA system.

## What is not new (do not claim it)

- **Correct answer, wrong evidence** — FinRank (2026), FinGround (ACL 2026
  Industry), Same-Number Citation Swaps (NeurIPS 2026 Agenthon), CiteVQA (2026).
- **Deterministic cell/quote verification** — Kaya's public study
  *Physical Cell Attribution* (Zenodo, Dec 2026), including a post-hoc RAG mode;
  0 false approvals on 1,497 controls.
- **Evidence sufficiency** — Sufficient Context (ICLR 2025), RINSE (2026),
  *Relevant Is Not Enough* (FinNLP 2026, expert decision-grade labels).
- **Typed evidence obligations, incl. accounting scope** — EON-RAG (ESWA 2026,
  retrieval-time planning); RePASs/RIRAG (model-based obligation coverage).
- **Paired citation swaps with valid-alternative controls** — Same-Number
  Citation Swaps (Jev, a probabilistic verifier).
- **Post-hoc citation checks on answer submission in finance** — Kaya's RAG
  mode; FinixDoc 2.0 (Dec 2026); claim verification — FinGround, FinDVer.
- **Obligations/refusal/receipts framing** — RePASs, NumGuard-Fin (MSc
  artefact), ComplianceGPT, *Clean Scores, Buried Evidence…* (2026).

Full table with links: [NOVELTY_AUDIT.md §3](NOVELTY_AUDIT.md).

## What is left

No verified work combines, on real annual-report tables:

1. **answer-level, post-hoc, all-or-nothing admission** of a written answer from
   its citation set;
2. **deterministic typed obligations including reporting scope** (prior work
   plans scope at retrieval, or judges support with a model);
3. a **paired perturbation benchmark reporting both directions per obligation**
   — false admission and refusal of sufficient evidence — with retrieval fixed.

The closest single work is FinGround; the closest measurement work is
Same-Number Citation Swaps; the closest deterministic check is Kaya. None has
all three.

## Evidence now

From [SUFFICIENCY_BENCH.md](../../reports/SUFFICIENCY_BENCH.md) and
[OBLIGATION_BENCH.md](../../reports/OBLIGATION_BENCH.md):

| condition | L1 | +L2 | +L3 | +L4 (prototype) |
|---|---|---|---|---|
| sufficient (65) | 65/65 | 65/65 | 65/65 | 56/65 |
| fabricated (65) | 0/65 | 0/65 | 0/65 | 0/65 |
| wrong year (20) | 20/20 | 0/20 | 0/20 | 0/20 |
| wrong scope (25) | 14/25 | 14/25 | 0/25 | 0/25 |
| wrong metric, easy (65) | 65/65 | 65/65 | 65/65 | 3/65 |
| wrong metric, hard (60) | 60/60 | 60/60 | 60/60 | 60/60 |

- L1–L3 close fabricated/wrong-year/wrong-scope at **zero** refusal cost on the
  sufficient cases.
- The L4 metric rule catches 62/65 wrong-metric cases that L1–L3 admit, misses
  the 60 hard cases (shared words), and refuses 9/65 sufficient answers. It is a
  lexical rule and a **trade-off**, not a sufficiency gate.
- Prompt approximations of the published verifiers on the same cases: a
  FinGround-style claim-support verifier rejects only 10/20 wrong-year and 0/25
  wrong-scope constructions (Jev-style 3/20 and 2/25), while the deterministic
  period/scope checks reject 20/20 and 25/25. A structured obligation judge is
  the real competitor (19/20, 23/25) and beats the L4 metric rule outright
  (3/65 sufficient refused, 65/65 easy, 56/60 hard vs 9/65, 62/65, 0/60). The
  deterministic case is auditability and the scope/period guarantee; L4 is a
  trade-off prototype, not the novelty. See
  [MODEL_VERIFIER_BENCH.md](../../reports/MODEL_VERIFIER_BENCH.md),
  [OBLIGATION_BENCH_JUDGE.md](../../reports/OBLIGATION_BENCH_JUDGE.md).

The main bank number: frozen v6 bank 59–63/65 across four frozen runs (all eight
runs 59–64); automated unseen-30 22/30; FinanceBench numeric 38: 7 admitted
correct / 15 withheld / 8 wrong admitted / 8 wrong withheld.

## What to do next (ranked)

1. **Head-to-head on the same paired cases**: our ladder vs a FinGround-style
   atomic claim verifier, a Jev/Sufficient-Context-style prompt judge, and
   Kaya's cell engine. Report false admission per obligation *and* refusal.
   Without this, the novelty is a definition, not a capability.
2. **Blind, second-annotator set** (protocol + template exist) and a **second
   filing** under the frozen gate.
3. **Generalise obligation extraction**: currently checks are driven by the
   question text/headers; there is no question→obligations parser; the L4
   operand rule is largely redundant with L1 + `computation`.
4. Finish the **L4** profile (wrong metric is measured; missing operand is not)
   or drop "sufficiency" from the claim and call it the frontier.
5. Do not chase new features (ColPali, permissions, GraphRAG) — they are not
   the contribution and the old slide plan did not get built.

## What not to claim

- that the phenomenon or cell-level verification is new;
- that the system is better than FinGround/Kaya/CiteVQA;
- that "evidence sufficiency" is solved (it is a prototype);
- that the multimodal/permission/GraphRAG stack from the old slides exists;
- any "first" without "as far as our search found (2 Jan 2027)".

## One-line pitch

> *A citation is admissible only when its evidence covers the question's
> obligations. The number and its year are cell-level; the new obligation is
> reporting scope; and the measure is how much the contract lets through versus
> how much it refuses.*
