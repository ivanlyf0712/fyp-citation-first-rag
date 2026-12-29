# Chart arm — automatic localisation

Questions: 5; retrieval: `Tools.search_figures` (BM25 over labels printed inside each figure, from the PDF text layer); reader: Qwen2.5-VL-3B (local, pixels only); scoring: within 11% relative.

| qid | question | retrieved figure | gold figure rank | value | gold | basis | correct |
|---|---|---|---|---|---|---|---|
| V01 | What share of the board is male? | U:03c89c9525 | 1 | 80 | 80.0 | Gender | yes |
| V02 | What share of directors are independent non-executive directors? | U:03c89c9525 | 1 | 7 | 70.0 | Total number of directors | no |
| V03 | What percentage of directors fall in the 56-65 age group? | U:03c89c9525 | 1 | 4 | 40.0 | Age group | no |
| V04 | What percentage of directors had a 100% attendance rate at board meetings in 2024? | U:03c89c9525 | 1 | 9 | 90.0 | Attendance rate at Board meetings in 2024 | no |
| V05 | What percentage of directors are located in Hong Kong, China? | U:4a9c9dfd18 | 2 | 100 | 80.0 | Annual report | no |

Correct: 1/5

Localisation: gold figure top-1 4/5, top-2 5/5 (no oracle unit id).

