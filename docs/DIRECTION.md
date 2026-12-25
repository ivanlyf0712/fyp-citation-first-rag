# Direction — what a citation can establish

*Authoritative statement as of 26 December 2026. Derived from the CAES9542 full
progress report (30 November 2026), which is the current statement of the
project's research question. Superseded directions are in
`9-Archive/Superseded-Directions/`.*

## The question

**What can a citation establish?** A citation demonstrates that information has
been located and accessed. It does not confirm that the cited text answers the
question. The project treats a citation-led QA pipeline as the instrument for
that question, not as an end in itself.

## The four verification levels

| level | what it establishes | status |
|---|---|---|
| **L1 · support** | every number in the answer appears in a cited quote (scale- and sign-tolerant) | built, measured |
| **L2 · column** | the cited row holds that number in the year the question names | built, measured |
| **L3 · scope** | the row belongs to the entity/scope the question asks about (Group vs note, Bank vs segment) | **in development** — the graph is the instrument |
| **L4 · sufficiency** | the visible evidence is enough to answer at all | not yet built; needs a judge, affects auditability |

## What is measured today

- L1 removes every invented number (4/4 in the evidence-removed test) but passes
  every faithful-but-wrong answer (4/4): a real number from the wrong row, year
  or entity.
- Accuracy: 0.94 label-derived, 0.90 concept-first (12.7/14), 0.65 fair
  paraphrases (29 questions), 0.60 second filing, 0.47 Chinese filing, 0.60
  chart questions.
- The failure is selection and vocabulary, not retrieval: the right figure is in
  the top 5 for 80–90% of questions.
- Baselines: chunk RAG, page-image retrieval (CLIP), verification-off variant;
  all weaker except on the easiest questions. LLM judge agrees 0.93–0.95
  (kappa 0.81–0.87).

## The direction (per the progress report)

1. **L3 scope check over headers, sections and entities** — compare a cited row's
   section, entity and statement with what the question asks. A "Group total"
   question may not be answered from a note or a segment row.
2. **Blind set of 30 questions**, written with a second annotator, to test
   whether accuracy depends on the author's own knowledge.
3. **Chart reading at query time** (today figures are extracted once, at parse
   time) and a **page-image retrieval arm**.
4. Then final report and presentation (April 2027).

## Why the graph is now the instrument for L3

A row called `Operating expenses` exists on the primary statement (Group) and
again in the notes (segment). The text is identical; only the structure differs.
L1 and L2 cannot see structure. The graph (units linked by label, table, section,
document, entity) is what turns "which section, whose statement" into a queryable
fact, so L3 can be a deterministic check rather than another model guess.

## The selling point we can defend

**A ladder, not a score.** The field measures retrieval and attribution at the
response level; it does not say what a citation *proves*. The project (i)
defines four levels from support to sufficiency, (ii) measures where state-of-
the-art pipelines stop on real filings, and (iii) shows that the last step
cannot be closed by a larger model, only by structure (scope) or judgement
(sufficiency). The contribution is the ladder plus the measurement, and the
finding that the residue is dominated by scope, not fabrication.

## Out of scope / superseded

- Permission-aware multi-user operation (the earlier topic) — archived.
- Aggregate completeness over a synthetic corpus — archived.
- Multi-agent orchestration, fine-tuning, any "graph pipeline" claim beyond the
  scope instrument.
