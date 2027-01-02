# Blind 30 — protocol for the second annotator

Purpose: a test set the system's author has not seen. It is the only set that
can support "the baseline improved on unseen questions".

1. The annotator works **only from the report**, not from any system output or
   the existing question lists.
2. Choose 30 items covering: primary statements, notes, a chart/figure, and one
   multi-step question. For each, record **first** the row/cell (page, label,
   column) and its value, **then** write the question that identifies it.
3. Rules from the codebook apply: no-year means the current period; say gross or
   net when both exist; a Group/Bank question must not be answered from a note.
4. Return a CSV/JSONL with: `qid, question, page, row label, column (2024/2023),
   value, currency/unit, multi-hop (y/n), chart (y/n), ambiguity flag, notes`.
5. The author of the system does not edit the questions; ambiguous items are
   adjudicated by a third person or dropped.
6. Freeze the file and its hash before running any system.

Template columns: `qid,question,page,row_label,column,value,unit,doc_type,multi_hop,chart,ambiguity,notes`

Validation before running: `.venv314/bin/python scripts/validate_blind_set.py --csv <filled.csv>`.
It checks all 30 rows, pages, label/value/column against the parsed units, refuses
to write on any problem, and writes `annotations/questions_blind30.jsonl` in the
same shape as the other question sets.
