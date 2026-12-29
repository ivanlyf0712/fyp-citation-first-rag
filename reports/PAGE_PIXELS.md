# Page retrieval from pixels — pooled vs tiled CLIP

65 questions (bank v5); gold = every page whose units hold the gold number; CLIP ViT-B/32; no OCR and no text layer.

| method | top-1 | top-2 | top-3 | top-5 |
|---|---|---|---|---|
| pooled, 80 dpi (published) | 12/65 | 19/65 | 26/65 | 34/65 |
| pooled, 150 dpi | 10/65 | 19/65 | 22/65 | 33/65 |
| tiled 2x3, 150 dpi | 27/65 | 33/65 | 37/65 | 40/65 |
| tiled 3x3, 150 dpi | 28/65 | 35/65 | 37/65 | 44/65 |

## Reading

Tiling is a cheap pixel-level gain with the same CLIP weights and no OCR: gold-page coverage moves from 12/65 to 28/65 at top-1 and from 19/65 to 35/65 at top-2 (pooled, 80 dpi (published) -> tiled 3x3, 150 dpi). It is still a generic image-text model, not a document retriever trained for page patches (ColPali), and the text-layer retriever is still well ahead. The page-image arm's pooled run was 16/65 (ceiling 19/65); with the tiled retriever it is **31/65** (ceiling 35/65) — PAGE_IMAGE_ARM_TILED.md.
