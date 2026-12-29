# Query-time chart arm

Vision model: `deepseek-flash`; the chart crop is read per question (no offline extraction). Scoring: within 11% relative (chart labels are rounded).

| qid | answer | gold | correct | basis |
|---|---|---|---|---|
| V01 | 80 | 80.0 | yes | Gender chart shows Male (8) at 80% of the board. |
| V02 | 70 | 70.0 | yes | Designation chart shows Independent Non-executive Director (7) at 70% |
| V03 | 40 | 40.0 | yes | Age group donut chart shows 56-65 (green segment) at 40% |
| V04 | 90 | 90.0 | yes | Bottom-right chart 'Attendance rate at Board meetings in 2024' shows 90% (9 directors) wit |
| V05 | 80 | 80.0 | yes | Geographical location chart shows Hong Kong, China at 80% (8 directors) |

Correct: 5/5

## Caveat

This run located the crop from the known figure unit (oracle localisation, page 86).
Automatic localisation is measured separately in [CHART_AUTO.md](CHART_AUTO.md):
`search_figures` ranks figures by the labels printed inside them, and the gold
figure was found at top-1 for 4/5 questions and top-2 for 5/5 without the oracle id.
