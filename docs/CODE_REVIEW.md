# Code review and repository cleanup — 30 December 2026

Scope: the repository as of the 29 Dec commits (frozen bank, chart/vision path,
FinanceBench external validation) with the aim of bringing the code and the file
layout to a state suitable for an FYP submission.

## Method

- `ruff check --select F,E9` (undefined names, unused imports/variables) on
  `finrag/`, `app.py`, `scripts/`, `tests/`.
- `pytest -q` (70 tests).
- Import-graph audit: who imports which `finrag` module, to find dead code from
  the archived synthetic-corpus / permission-aware direction.
- Markdown link checker over every `.md` after the file move.
- Manual read of the verification and scoring path (`verify_answer`,
  `score_answer`, `run`).

## Findings and fixes

| # | finding | fix |
|---|---|---|
| 1 | 52 ruff F-issues (unused imports/variables in scripts/tests/legacy) | fixed; `ruff --select F,E9` now clean |
| 2 | Nine modules of the archived synthetic-corpus direction (`citations`, `documents`, `estate`, `evaluate`, `facts`, `pipeline`, `probes`, `units`, `visual`) sat beside the live pipeline | moved to `finrag/legacy/` with a README; imports in scripts/tests rewritten; 70 tests still pass |
| 3 | 73 result/evidence markdown files at the repository root | moved to `reports/`; `reports/README.md` index written |
| 4 | 58 relative markdown links broken by the move | auto-repaired by resolving against `reports/`, `docs/`, `docs/archive/`; one manual fix (`scripts/multihop_eval.py` link) |
| 5 | Eight superseded specs (`PROJECT_SPEC`, `AGENT_SPEC`, `ACCURACY_SPEC`, `EVIDENCE_SPEC`, `METRICS`, `RETRIEVAL_SPEC`, `TABLE_CONTEXT_SPEC`, `VISUAL_SPEC`) mixed with current ones | moved to `docs/archive/` |
| 6 | `finrag/__init__.py` still described the archived "multimodal graph pipeline / Milestone 1" | rewritten to cite `docs/SPEC.md` and `finrag/legacy` |
| 7 | Scoring was half-wired: only `score_agent.py` passed acceptable alternatives to `score_answer` | every scorer passes `acceptable_alternatives`; unit test added |
| 8 | Transient API failures killed whole evaluation runs (SSL errors, empty content, non-JSON final answers) | client retries 4× with backoff and retries empty content; forced final answer retried; `score_agent` records a per-item `error` outcome instead of crashing |
| 9 | An optional `computation` block, if malformed, refused the answer | advisory: invalid computations add no allowed value but are not a failure |
| 10 | US filing conventions (`FY2018`, `Q2`, `3M`) read as claimed numbers | `answer_numbers` ignores them |

## Structure after the cleanup

```
app.py
finrag/           live modules
finrag/legacy/    archived synthetic-corpus modules (not imported by live code)
scripts/          current scripts + experiments + legacy scripts (scripts/README.md)
tests/            70 tests
docs/             current specs, protocols, CODE_REVIEW, FREEZE, DIRECTION
docs/archive/     superseded specs
docs/research/    literature, positioning, baseline scout
reports/          73 evidence documents (reports/README.md index)
```

**Verification:** `ruff check --select F,E9` clean; `pytest -q` → 70 passed.
No behavioural change was intended in the refactor; the tests and the frozen
hashes document that.

## Remaining debt (deliberately not changed now)

- ~~`finrag/agent_rag.py` is ~1,000 lines~~ **Done (30 Dec, Freeze v4)**:
  split into `prompts.py` (95 lines), `lexicon.py` (46), `tools.py` (454),
  `verify.py` (360) and `agent_rag.py` (116, the loop); all public names are
  re-exported from `agent_rag`; 70 tests pass and a frozen-bank rerun scored
  64/65 (no regression).
- `reports/` contains many one-off experiment write-ups; a curated summary is
  `RESULTS.md`. Some reports predate the audit/freeze and are historical.
- The blind 30-question set (human) and the FinanceBench over-strictness are
  research debts, not code debts.
