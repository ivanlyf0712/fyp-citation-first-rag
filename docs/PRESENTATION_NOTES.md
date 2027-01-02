# Presentation notes — 11 January 2027 (15 min + 5 min Q&A)

Deck: [presentation.html](presentation.html) — open in a browser, ←/→ to move,
click left/right half. 15 slides. Target: 13:25 speaking, ~1:35 buffer.

## Timing and what to say

| # | slide | time | one line to land |
|---|---|---|---|
| 1 | Title | 0:30 | "The question is not whether a citation exists, but whether the cited evidence covers what the question requires." |
| 2 | The gap | 0:45 | "A citation is a location, not a proof. The failure we study is faithful and wrong." |
| 3 | System | 0:55 | Walk the pipeline left to right; point at the page image and the quote/box. |
| 4 | Four obligations | 1:10 | Each level is a deterministic check; paired benchmark shows 0 shown for L1–L3; L4 is a prototype (9/65 refusal cost, and now 62/65 wrong-metric refused). |
| 5 | Data & instrument | 1:05 | 88 filings, 65-question bank, audit 35/65, adjudication, freeze. |
| 6 | Frozen result | 1:15 | "59–63 of 65 across the frozen runs (all eight runs 59–64); not a best run." |
| 7 | Baselines | 1:05 | Agent 53 vs LlamaIndex 38 (p=0.005); checks-off 55 is not significantly different. |
| 8 | The finding | 1:10 | L1–L3 close the first two rows; right row/wrong obligation survives. |
| 9 | What is new | 1:15 | The claim: obligation-complete admission; the new obligation is reporting scope; everything else is prior art. |
| 10 | Multimodal | 1:00 | Charts: label index + vision 5/5; pixels: tiled page arm 31/65 vs text 59–63. |
| 11 | FinanceBench | 0:55 | Out-of-domain: 7 correct, 15 correct-but-withheld, 8 wrong admitted, 8 wrong withheld. |
| 12 | Unseen-30 | 0:45 | "0.73 is the honest out-of-sample estimate; 59–63/65 is an upper bound." |
| 13 | Limitations | 0:45 | One filing, author-written bank, blind-30 pending, L4 prototype; a structured judge matches 168/175 and beats L4's metric rule. |
| 14 | Next | 0:30 | Blind-30, BOC HK frozen run, head-to-head against prior art. |
| 15 | Takeaway | 0:20 | "Verification is a contract about obligations." Then invite questions. |

If running late: cut the FinanceBench detail (slide 11) to one sentence
("out-of-domain the verifier is both strict and leaky: 15 correct answers
withheld, 8 wrong admitted") and merge slide 14 into 15. Do not cut slides 4,
8 or 9 — they are the contribution.

## Things to have on screen (second window/tab)

1. `docs/presentation.html` for the deck.
2. Optional demo: `streamlit run app.py` — the Ask tab on Bohai, one paraphrase
   question, showing citations and the verification record. Practise it once;
   have a screenshot if the API is slow.
3. [reports/FROZEN_RESULTS.md](../reports/FROZEN_RESULTS.md) for the run table.
4. [reports/UNSEEN30.md](../reports/UNSEEN30.md) for the honest out-of-sample.
5. [docs/research/NOVELTY_AUDIT.md](research/NOVELTY_AUDIT.md) — the claim and its closest prior art.

## Delivery reminders

- Lead with the claim, not the pipeline. The pipeline is slide 3.
- Whenever you quote a number, say which protocol it comes from: frozen bank,
  v2 baseline bank, paired benchmark, or unseen set — never mix them silently.
- The question-bank story is a strength only if told as a story: audit → codebook
  → adjudication → freeze. Do not hide the 24 accepted items.
- Q&A: answer briefly, point to the file, and stop. See PRESENTATION_QA.md.
