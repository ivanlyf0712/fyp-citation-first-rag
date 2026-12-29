# Chart arm — automatic localisation

Questions: 5; retrieval: `Tools.search_figures` (BM25 over labels printed inside each figure, from the PDF text layer); reader: Qwen2.5-VL-3B (local, pixels only, crops <= 900 px); scoring: within 11% relative.

| qid | question | retrieved figure | gold figure rank | value | gold | basis | correct |
|---|---|---|---|---|---|---|---|
| V01 | What share of the board is male? | U:03c89c9525 | 1 | 80 | 80.0 | Total number of directors | yes |
| V02 | What share of directors are independent non-executive directors? | U:03c89c9525 | 1 | 70 | 70.0 | Total number of directors | yes |
| V03 | What percentage of directors fall in the 56-65 age group? | U:03c89c9525 | 1 | 40 | 40.0 | Age group | yes |
| V04 | What percentage of directors had a 100% attendance rate at board meetings in 2024? | U:03c89c9525 | 1 | 90 | 90.0 | Attendance rate at Board meetings in 2024 | yes |
| V05 | What percentage of directors are located in Hong Kong, China? | U:4a9c9dfd18 | 2 | 100 | 80.0 | Annual report | no |

Correct: 4/5

Localisation: gold figure top-1 4/5, top-2 5/5 (no oracle unit id).

## Reading

- The gold figure is in the top-2 for every question. The top-1 miss (V05) is the company logo on page 1: it matches "Hong Kong" and "China" in its short label while the board chart's long label list is length-normalised down. The agent run in [CHART_AGENT.md](CHART_AGENT.md) sees the ranked list and picks the board figure: 5/5 end-to-end.
- The local reader needs the crop at ~900 px. At 512 px the same model reads the counts (7, 4, 9) instead of the percentages (70, 40, 90) and scores 1/5; at 900 px it scores 4/5. The gateway reader scored 5/5 on the oracle crop ([CHART_QUERY.md](CHART_QUERY.md)).
- Label search uses the PDF text layer, not OCR; the chart's values come from the pixels through the vision model.
