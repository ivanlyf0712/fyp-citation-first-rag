# Chart localisation — labels vs pixels

5 chart questions; 14 chart-like figure regions; CLIP ViT-B/32; no oracle unit id.

| method | top-1 | top-2 |
|---|---|---|
| text labels — all figures | 4/5 | 5/5 |
| text labels — chart shortlist | 5/5 | 5/5 |
| CLIP pixels — chart shortlist | 3/5 | 3/5 |
| text + CLIP fusion — chart shortlist | 5/5 | 5/5 |

| qid | question | text all | text shortlist | CLIP pixels | fusion |
|---|---|---|---|---|---|
| V01 | What share of the board is male? | 1 | 1 | 1 | 1 |
| V02 | What share of directors are independent non-executive directors? | 1 | 1 | 1 | 1 |
| V03 | What percentage of directors fall in the 56-65 age group? | 1 | 1 | 1 | 1 |
| V04 | What percentage of directors had a 100% attendance rate at board meetings in 2024? | 1 | 1 | 6 | 1 |
| V05 | What percentage of directors are located in Hong Kong, China? | 2 | 1 | 4 | 1 |

## Reading

The chart's category labels are in the PDF text layer, so label search finds the figure 5/5 at top-1 inside the chart shortlist (5/5 top-2 across all figures). CLIP reads the pixels and needs no text layer, but a generic image-text model matches the *kind* of chart weakly (3/5 top-1 and 3/5 top-2): use it as a fallback for image-only charts, not as the primary localiser. A page-level ColPali-style retriever is the heavier fix.

