# Question-bank protocol (adopted 28 December 2026)

The 65-question bank is a measurement instrument, not a Q&A list. This is the
protocol it must follow; the first audit shows why.

## Item record

`annotations/questions_bohai_65_audit.jsonl` adds, per item:

| field | meaning |
|---|---|
| `label` | the gold row's line-item label |
| `verdict` | LLM item auditor: well_posed, problems, acceptable_alternatives, suggested_rewrite |
| `local.year_named` | does the question name a period |
| `local.header_years` | does the header row carry years |
| `local.measure_words` | gross / net / before / after / total words in question or label |
| `local.same_label_twins` | other rows with the same label and a different value |

## Codebook (the rules an annotator applies)

1. **Period**: if the question names no year, the current reporting period (first
   numeric column) is intended and the answer must quote that column. State
   "in 2024" unless the template intentionally omits it.
2. **Measure**: "after provisions" means net loans; "gross" and "net" are
   different answers; "provision coverage" may be written "allowance coverage".
   If the intended measure is not stated, the item is ambiguous.
3. **Scope**: a Group/Bank/total question may not be answered from a segment,
   related-party note or the statement of changes in equity.
4. **Tolerance**: accepted if within 0.1% relative, after allowing unit scaling;
   integer rounding of a displayed unit (77 million for 77,215 thousand) is
   listed as an acceptable alternative, not silently accepted.

## Authoring

Evidence-first: choose the row/cell → record gold → write the question. A second
annotator writes the **blind 30** the same way (see `docs/BLIND_PROTOCOL.md`),
before seeing any system output. LLM-generated items are candidates only.

## Audit trail (28 Dec)

- LLM item auditor (`scripts/audit_bank.py`) flagged **35/65** items:
  - ambiguous_period 31, ambiguous_measure 24, ambiguous_scope 3.
- Most period flags are the intentional no-year style; the codebook says the
  current period is intended — the fix is to state it or accept the default
  explicitly.
- Measure flags are real: e.g. C07 "provision coverage ratio" vs the row
  "Allowance coverage ratio"; P08 "lent out after provisions" vs a gross-loans
  gold; PA02 "pay for funding" vs "Changes in interest expense".
- The auditor **never sets gold**; humans adjudicate flags.

## Statistics (65-item comparison, deterministic scoring)

95% bootstrap CI: citation-first 0.83 [0.73, 0.91]; LlamaIndex 0.74 [0.63, 0.85];
chunk 0.68 [0.57, 0.78]; CLIP 0.29 [0.18, 0.40].

McNemar (paired): agent vs LlamaIndex p = 0.307, vs chunk 0.055, vs CLIP <0.001,
vs verification-off 0.617. **The advantage over the strongest open-source
baseline is not statistically significant at n = 65.** That is the honest
reading and the reason the pairwise benchmark (not the 65 questions) is the
primary evidence.

## Multi-filing breadth (528 auto questions, 88 filings)

280 correct (53%), 95 wrong, 90 rejected, 63 declined. Auto questions are
label-vocabulary questions — a scale/coverage check, not a paraphrase test.
