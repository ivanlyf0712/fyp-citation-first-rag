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

The crop was located from the known figure unit (oracle figure localisation, page 86);
the missing piece for deployment is retrieving which figure answers the question —
the board chart has no caption text. In the app this would come from the section
heading ("Corporate Governance Report") plus a figure shortlist, not from oracle ids.
