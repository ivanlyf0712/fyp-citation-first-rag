# Presentation notes — 11 January 2027 (15 min + 5 min Q&A)

Deck: [presentation.html](presentation.html) — open in a browser, ←/→ to move,
click left/right half. 14 slides. Target: 13:30 speaking, ~1:30 buffer.

## Timing and what to say

| # | slide | time | one line to land |
|---|---|---|---|
| 1 | Title | 0:30 | "The question is not whether a citation exists, but whether the cited evidence covers what the question requires." |
| 2 | The gap | 0:50 | "A citation is a location, not a proof. The failure we study is faithful and wrong." |
| 3 | System | 1:00 | Walk the pipeline left to right; point at the page image and the quote/box. |
| 4 | Four obligations | 1:20 | Each level is a deterministic check; paired benchmark shows 0 shown for L1–L3; L4 is a prototype (cost 9/65, catch not measured). |
| 5 | Data & instrument | 1:10 | 88 filings, 65-question bank, audit 35/65, adjudication, freeze v6. |
| 6 | Frozen result | 1:20 | "59–63 of 65 across the frozen runs (all eight runs 59–64); not a best run; one miss is a known Bank-vs-Group ambiguity." |
| 7 | Baselines | 1:10 | Agent 53 vs LlamaIndex 38 (p=0.005); checks-off 55 is not significantly different. |
| 8 | The finding | 1:20 | L1–L3 close the first two rows; right row/wrong obligation survives. That is the frontier. |
| 9 | Multimodal | 1:10 | Charts: label index + vision 5/5; pixels: tiled page arm 31/65 vs text 59–63. |
| 10 | FinanceBench | 1:00 | Out-of-domain: 7 correct, 15 correct-but-withheld, 8 wrong admitted, 8 wrong withheld. |
| 11 | Unseen-30 | 0:50 | "0.73 is the honest out-of-sample estimate; 59–63/65 is an upper bound." |
| 12 | Limitations | 0:40 | One filing, author-written bank, blind-30 pending, L4 prototype. |
| 13 | Next | 0:30 | Blind-30, BOC HK frozen run, tighten L3/L4. |
| 14 | Takeaway | 0:20 | "Verification is a contract about obligations." Then invite questions. |

If running late: cut the FinanceBench detail (slide 10) to one sentence
("out-of-domain the verifier is both strict and leaky: 15 correct answers withheld, 8 wrong admitted") and
merge slide 13 into 14. Do not cut slides 4 or 8 — they are the contribution.

## Things to have on screen (second window/tab)

1. `docs/presentation.html` for the deck.
2. Optional demo: `streamlit run app.py` — the Ask tab on Bohai, one paraphrase
   question, showing citations and the verification record. Practise it once;
   have a screenshot if the API is slow.
3. [reports/FROZEN_RESULTS.md](../reports/FROZEN_RESULTS.md) for the run table.
4. [reports/UNSEEN30.md](../reports/UNSEEN30.md) for the honest out-of-sample.

## Delivery reminders

- Lead with the claim, not the pipeline. The pipeline is slide 3.
- Whenever you quote a number, say which protocol it comes from: frozen bank,
  v2 baseline bank, paired benchmark, or unseen set — never mix them silently.
- The question-bank story is a strength only if told as a story: audit → codebook
  → adjudication → freeze. Do not hide the 24 accepted items.
- Q&A: answer briefly, point to the file, and stop. See PRESENTATION_QA.md.
