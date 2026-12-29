"""Figures: link them to their description, store a crop, and read them once.

A figure is pixels, not text. Two consequences:

* a citation to a figure must carry the image, because there is no quote to check;
* the numbers inside it must be extracted once and stored, or nothing can verify
  an answer that comes from a chart.

Linking follows docs/VISUAL_SPEC.md: explicit reference, then nearest text block,
then section heading. The rule that fired is recorded so a citation can say how
confident the link is.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

REFERENCE = re.compile(
    r"(figure|fig\.?|chart|graph|diagram|exhibit)\s*\d+| as shown |shown below|"
    r"the chart|the figure|the diagram", re.I)

CHART_TYPES = {"bar", "line", "pie", "donut", "area", "scatter", "table-like",
               "photo", "logo", "unreadable"}


@dataclass
class FigureLink:
    figure_id: str
    text_id: str | None
    rule: str            # "explicit" | "nearest" | "heading" | "none"
    distance: float | None = None


def _vertical_gap(a, b) -> float:
    """Gap between two boxes; 0 if they overlap vertically."""
    if a[1] <= b[3] and b[1] <= a[3]:
        return 0.0
    return min(abs(a[3] - b[1]), abs(b[3] - a[1]))


def figure_caption(units: list, figure) -> str:
    """The text line above a figure that describes it, else the nearest below."""
    page_units = [u for u in units
                  if getattr(u, "doc", None) == getattr(figure, "doc", None)
                  and getattr(u, "page", None) == getattr(figure, "page", None)]
    texts = [u for u in page_units if getattr(u, "channel", "") == "text"
             and (getattr(u, "quote", "") or "").strip()]
    if not texts:
        return ""
    above = [t for t in texts if t.bbox[1] >= figure.bbox[3] - 2]
    if above:
        best = min(above, key=lambda t: t.bbox[1] - figure.bbox[3])
        return best.quote.strip()
    below = [t for t in texts if t.bbox[1] <= figure.bbox[1] + 2]
    if below:
        best = min(below, key=lambda t: figure.bbox[1] - t.bbox[1])
        return best.quote.strip()
    return min(texts, key=lambda t: _vertical_gap(figure.bbox, t.bbox)).quote.strip()


def _center_inside(bbox, container) -> bool:
    cx = (bbox[0] + bbox[2]) / 2
    cy = (bbox[1] + bbox[3]) / 2
    return (container[0] <= cx <= container[2] and container[1] <= cy <= container[3])


def figure_labels(units: list, figure, max_labels: int = 200) -> list[str]:
    """Text-layer labels printed inside a figure's box.

    A chart's bars are pixels, but its category labels and percentages are
    often still in the PDF text layer. Those are the words a question uses
    ("male", "56-65", "Hong Kong"), so they are what figure search indexes.
    The values in the bars themselves are read from the pixels, not here.
    """
    labels: list[str] = []
    seen: set[str] = set()
    for unit in units:
        if getattr(unit, "channel", "") not in ("text", "cell"):
            continue
        if (getattr(unit, "doc", None) != getattr(figure, "doc", None)
                or getattr(unit, "page", None) != getattr(figure, "page", None)):
            continue
        quote = (getattr(unit, "quote", "") or "").strip()
        bbox = getattr(unit, "bbox", None)
        if not quote or len(quote) > 160 or not bbox:
            continue
        if not _center_inside(bbox, figure.bbox):
            continue
        if quote in seen:
            continue
        seen.add(quote)
        labels.append(quote)
        if len(labels) >= max_labels:
            break
    return labels


def figure_search_text(units: list, figure) -> str:
    """What figure search indexes: the labels printed inside the box.

    The caption ("An analysis of the Board's composition...") is generic and
    pulls a figure away from the question's own words, so it is a separate,
    lower-priority index. Extracted chart text ("[chart] ...") carries its
    title and values and is added to the labels.
    """
    quote = (getattr(figure, "quote", "") or "").strip()
    parts = [" ".join(figure_labels(units, figure))]
    if quote.startswith("[chart]"):
        parts.append(quote)
    return " ".join(part for part in parts if part)


def link_figures(units: list) -> list[FigureLink]:
    """For each figure, the text unit that describes it."""
    by_page: dict[tuple, list] = {}
    for unit in units:
        by_page.setdefault((unit.doc, unit.page), []).append(unit)

    links: list[FigureLink] = []
    for page_units in by_page.values():
        texts = [u for u in page_units if u.channel == "text"]
        for figure in (u for u in page_units if u.channel == "figure"):
            # 1. explicit reference
            referenced = [t for t in texts if REFERENCE.search(t.quote or "")]
            if referenced:
                best = min(referenced, key=lambda t: _vertical_gap(figure.bbox, t.bbox))
                links.append(FigureLink(figure.unit_id, best.unit_id, "explicit",
                                        _vertical_gap(figure.bbox, best.bbox)))
                continue
            # 2. nearest text block
            if texts:
                best = min(texts, key=lambda t: _vertical_gap(figure.bbox, t.bbox))
                links.append(FigureLink(figure.unit_id, best.unit_id, "nearest",
                                        _vertical_gap(figure.bbox, best.bbox)))
                continue
            links.append(FigureLink(figure.unit_id, None, "none"))
    return links


def chart_candidates(units: list, min_width: float = 180, min_height: float = 100,
                     max_height_ratio: float = 0.9) -> list:
    """Large, non-page-sized regions — a shortlist for the vision pass."""
    out = []
    for unit in units:
        if unit.channel != "figure":
            continue
        left, bottom, right, top = unit.bbox
        width, height = right - left, top - bottom
        if width >= min_width and height >= min_height:
            out.append(unit)
    return out


def store_crop(pdf_path: Path, unit, out_dir: Path, dpi: int = 140) -> Path:
    """Save the figure's region as an image; the citation points at this file."""
    from .ui import crop_region

    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / f"p{unit.page}_{unit.unit_id.split(':')[-1][:10]}.png"
    if not dest.exists():
        crop_region(pdf_path.parent, pdf_path.name, unit.page, unit.bbox,
                    dpi=dpi, pad=0).save(dest)
    return dest
