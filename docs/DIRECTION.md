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
| **L3 · scope** | the row belongs to the entity/scope the question asks about (Group vs note, Bank vs segment) | **built** — typed graph (7,048 nodes / 14,701 edges), closes 25/25 scope cases |
| **L4 · sufficiency** | the visible evidence is enough to answer at all | **prototype** — obligation checks (period, operands, metric); costs 9/65 sufficient answers |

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

## What changed since the progress report (26 December)

- **L3 is built**: a typed knowledge graph (documents, statements, notes, tables,
  units, metrics) with section families and note topics; a scope check rejects
  segment/related-party evidence for questions that do not ask about it, and
  statement-of-changes-in-equity rows for questions that are not about equity.
- **L4 prototype**: obligation coverage (year column, two operands for a computed
  ratio, metric naming). On 65 controlled questions it rejects 0 fabricated, all
  wrong-year and wrong-scope cases; it costs 9/65 sufficient answers.
- **External baselines**: LlamaIndex default RAG (8/14, 8/19), chunk RAG, CLIP
  page-image, verification-off variant.
- **Corpus**: parsed filings enlarged (see CORPUS.md).

## The direction now (per the literature, Dec 2026)

1. **Selling point (re-audited 2 Jan 2027): obligation-complete admission.**
   Admit a written answer only when its cited evidence covers the question's
   typed obligations — support, period, **reporting scope** (measured), with
   sufficiency as the open frontier (L4 prototype). The verified prior art
   (FinGround, Kaya, Same-Number Citation Swaps, EON-RAG, Sufficient Context /
   RINSE) occupies the phenomenon, cell verification, sufficiency as a concept
   and obligations at retrieval; the answer-level predicate with reporting
   scope and the two-sided obligation profile are the remaining gap. See
   [research/NOVELTY_AUDIT.md](research/NOVELTY_AUDIT.md).
2. **Risk–coverage evaluation**: false acceptance by perturbation *and* false
   rejection of sufficient answers, with retrieval fixed.
3. **A paired perturbation benchmark** (same-number swaps, wrong year, wrong
   scope, evidence removal) — our SUFFICIENCY_BENCH is a first version.
4. Blind 30-question set with a second annotator; charts at query time only if
   time remains (see [research/LITERATURE.md](research/LITERATURE.md)).

## Why the graph is now the instrument for L3

A row called `Operating expenses` exists on the primary statement (Group) and
again in the notes (segment). The text is identical; only the structure differs.
L1 and L2 cannot see structure. The graph (units linked by label, table, section,
document, entity) is what turns "which section, whose statement" into a queryable
fact, so L3 can be a deterministic check rather than another model guess.

## The selling point we can defend

**A ladder, not a score.** The field measures retrieval and attribution at the
response level; it does not say what a citation *proves*. The project defines
four levels from support to sufficiency; L1–L3 are measured, L4 is a prototype.
The demonstrably new obligation is **reporting scope**; the demonstrably new
measure is the paired profile of false admission per obligation and refusal of
sufficient evidence. The contribution is the contract plus that measurement,
not a new phenomenon, not a better retriever, and not a solved sufficiency
gate. Details and citations: [research/NOVELTY_AUDIT.md](research/NOVELTY_AUDIT.md).

## Out of scope / superseded

- Permission-aware multi-user operation (the earlier topic) — archived.
- Aggregate completeness over a synthetic corpus — archived.
- Multi-agent orchestration, fine-tuning, any "graph pipeline" claim beyond the
  scope instrument.
