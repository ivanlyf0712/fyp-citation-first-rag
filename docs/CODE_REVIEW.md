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

---

# Final review — 2 January 2027

Fixed point `38016ca` (before the repository cleanup) → `d945e52` plus the
presentation branch. Two axes were reviewed in parallel (Standards and Spec),
against `docs/SPEC.md` and the project conventions.

## Standards

| finding | disposition |
|---|---|
| `prompts.py`, `lexicon.py` (created by the split) lacked `from __future__ import annotations`, unlike the rest of the package | fixed |
| the loop in `agent_rag.py` reached into `Tools` private state (`_by_id`, `_headers`, `_kg`) and forwarded them as a parameter clump | fixed: `Tools.verification_context()` |
| the aggregation switch existed twice, in `verify.py` (10 ops) and `Tools.aggregate` (5 ops) — already diverging | fixed: one shared `apply_operation()`; `Tools.aggregate` uses it and accepts the extended ops |
| the unseen-set generator kept only the LLM's gate verdict, discarded its reason, and silently continued on errors | fixed: every candidate and gate verdict/reason goes to `annotations/unseen30_build_log.jsonl`; the set is written only if 30 survive |
| row-label splitting (`quote.split(" | ")[0]`) and the topmost-row header heuristic recur across `tools.py`/scripts | deferred — cosmetic, touches many call sites; not a correctness issue |
| `score_outcome` takes both `accepted: bool` and `status: str` (two primitive encodings of one state) | deferred; reporting helper, values currently agree |
| the re-export block in `agent_rag.py` looks like a middle man | intentional, documented backward compatibility |

## Spec

| finding | disposition |
|---|---|
| the unseen-30 gold took the first number of the quote, so a label digit ("Tier 1") could be the gold and an answer could match it | fixed: gold is the row's 2024 column read through `column_map`; set regenerated (22/30; the 18/30 draft is superseded) |
| the SPEC/benchmark implied L4's benefit is measured; `sufficiency_bench.py`'s docstring listed a missing-operand condition E that was never built | corrected: L4's catch is not measured; only its refusal cost (9/65) is. Docstring and SPEC/QA/slides updated |
| SPEC claimed L2 skips are "reported as skipped"; `column_failures` silently returns and no skip count exists | corrected in SPEC and QA; counting skips is future work |
| SPEC was stale: v5 bank, three runs, mean 61.3 | updated to v6 bank, four frozen runs 59–63 mean 61.75, plus post-refactor controls; unseen-30 and FinanceBench captured |
| unseen-30 was not in the SPEC and the deck did not say it is automated | SPEC §8 added; deck says "automated, not the human blind set" |
| `score_agent.py` reported only the codebook count although FREEZE requires strict + codebook | fixed: both counts and per-row strict column |
| the Freeze hash table had versions never run (v5) and a stale v8 strict count (64; PB02 was accepted only via the alternative) | corrected: v8 strict 63; v5 unrun stated; Version 7 recorded with the v9 control 62/65 |
| FinanceBench numbers were quoted from a 200-character cached re-read while the report said a rerun was needed | rerun live (38 numeric items): 7/15/8/8; report, deck and QA updated; the old 94-item table and the 10/14/5/9 re-read are marked superseded |
| blind-30 still absent | open, human; protocol + template ready |
| FinanceBench scoring matches any number in the answer, unlike the frozen first-number rule | measured both: 7 correct vs 6 under the first-number rule (one item); recorded in the report |

Verification after the fixes: `ruff check --select F,E9` clean; `pytest -q` 75
passed; a control run of the frozen bank scored 62/65.
