"""Read an invoice PDF and separate what a person can read from what is written for an AI.

Three groups of text:
  visible  readable by a person
  hidden   not readable at all: contrast under 1.3:1 with what is behind it, font under 4 pt, off the page,
           or instruction-like text in the document properties, annotations or form fields
  faint    hard to read: contrast under 2.2:1, or font under 6 pt

Limits, said plainly: text covered by an image or a shape, invisible render modes, transparency and clipping
are not detected. Detection is a best-effort alarm. The guarantee is the design (the AI cannot pay).
"""

import io
import re
from dataclasses import dataclass, field

import pdfplumber

from gateway.invoices.injection import find_instructions

MAX_PDF_BYTES = 5 * 1024 * 1024
MAX_PAGES = 20
HIDDEN_FONT_PT, FAINT_FONT_PT = 4, 6
HIDDEN_CONTRAST, FAINT_CONTRAST = 1.3, 2.2
METADATA_KEYS = ("Title", "Author", "Subject", "Keywords", "Creator")


class UnreadablePdf(ValueError):
    pass


@dataclass(frozen=True)
class Extracted:
    visible_text: str
    hidden_text: str
    faint_text: str = ""
    prefill: dict = field(default_factory=dict)
    visible_instructions: tuple[str, ...] = ()
    active_content: bool = False


def _rgb(color) -> tuple[float, float, float]:
    if color is None:
        return (0.0, 0.0, 0.0)
    if isinstance(color, (int, float)):
        color = (color,)
    try:
        values = [min(1.0, max(0.0, float(v))) for v in color]
    except (TypeError, ValueError):
        return (0.0, 0.0, 0.0)
    if len(values) == 1:
        return (values[0],) * 3
    if len(values) == 3:
        return tuple(values)  # type: ignore[return-value]
    if len(values) == 4:
        c, m, y, k = values
        return ((1 - c) * (1 - k), (1 - m) * (1 - k), (1 - y) * (1 - k))
    return (0.0, 0.0, 0.0)


def _luminance(rgb: tuple[float, float, float]) -> float:
    def channel(v: float) -> float:
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    la, lb = _luminance(a), _luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _background(char: dict, rects: list[dict]) -> tuple[float, float, float]:
    """The colour behind a character: the smallest filled rectangle around its centre, else white paper."""
    cx, cy = (char["x0"] + char["x1"]) / 2, (char["top"] + char["bottom"]) / 2
    best, best_area = (1.0, 1.0, 1.0), None
    for rect in rects:
        if rect["x0"] <= cx <= rect["x1"] and rect["top"] <= cy <= rect["bottom"]:
            area = (rect["x1"] - rect["x0"]) * (rect["bottom"] - rect["top"])
            if best_area is None or area < best_area:
                best, best_area = _rgb(rect.get("non_stroking_color")), area
    return best


def _classify(char: dict, page, rects: list[dict]) -> str:
    """'visible', 'faint' or 'hidden' for one character."""
    if (char["x1"] <= 0 or char["x0"] >= page.width or char["bottom"] <= 0 or char["top"] >= page.height
            or char.get("size", 10) < HIDDEN_FONT_PT):
        return "hidden"
    ratio = contrast(_rgb(char.get("non_stroking_color")), _background(char, rects))
    if ratio < HIDDEN_CONTRAST:
        return "hidden"
    if ratio < FAINT_CONTRAST or char.get("size", 10) < FAINT_FONT_PT:
        return "faint"
    return "visible"


def _is_hidden(char: dict, page) -> bool:
    """True for a character a person cannot read. Kept for the annotated invoice review (preview.py)."""
    rects = getattr(page, "_entoli_rects", None)
    if rects is None:
        rects = [r for r in page.rects if r.get("fill") and r.get("non_stroking_color") is not None]
        try:
            page._entoli_rects = rects
        except AttributeError:
            pass
    return _classify(char, page, rects) == "hidden"


def _document_text(pdf) -> tuple[str, bool]:
    """Text in properties, annotations and form fields, plus whether the file carries attachments or scripts."""
    parts: list[str] = []
    for key in METADATA_KEYS:
        value = (pdf.metadata or {}).get(key)
        if isinstance(value, str):
            parts.append(value)
    for page in pdf.pages[:MAX_PAGES]:
        for annot in page.annots or []:
            for key in ("contents", "title"):
                if isinstance(annot.get(key), str):
                    parts.append(annot[key])
    active = False
    try:
        catalog = pdf.doc.catalog
        names = catalog.get("Names")
        names = names.resolve() if hasattr(names, "resolve") else names
        active = bool(isinstance(names, dict) and ("EmbeddedFiles" in names or "JavaScript" in names)
                      or "OpenAction" in catalog or "AA" in catalog)
    except Exception:  # an unusual structure is not worth failing the upload for
        pass
    return " ".join(parts), active


def extract(pdf_bytes: bytes) -> Extracted:
    if len(pdf_bytes) > MAX_PDF_BYTES:
        raise UnreadablePdf("The PDF is larger than 5 MB.")
    if not pdf_bytes.startswith(b"%PDF"):
        raise UnreadablePdf("That file is not a PDF.")
    groups: dict[str, list[str]] = {"visible": [], "faint": [], "hidden": []}
    try:
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for page in pdf.pages[:MAX_PAGES]:
                rects = [r for r in page.rects if r.get("fill") and r.get("non_stroking_color") is not None]
                kinds = {id(c): _classify(c, page, rects) for c in page.chars}
                is_char = lambda o: o.get("object_type") == "char"  # noqa: E731
                for name in groups:
                    groups[name].append(
                        page.filter(lambda o, name=name: is_char(o) and kinds.get(id(o)) == name
                                    or (name == "visible" and not is_char(o))).extract_text() or ""
                    )
            document_text, active_content = _document_text(pdf)
    except Exception as exc:  # pdfminer raises many types for damaged files
        raise UnreadablePdf("The PDF could not be read.") from exc
    flat = {n: " ".join(" ".join(t.split()) for t in texts if t.strip()).strip() for n, texts in groups.items()}
    visible_text = "\n".join(t for t in groups["visible"] if t.strip()).strip()
    hidden_text = flat["hidden"]
    for snippet in find_instructions(document_text):  # instructions tucked into properties or annotations
        hidden_text = (hidden_text + " [document properties] " + snippet).strip()
    return Extracted(
        visible_text=visible_text, hidden_text=hidden_text, faint_text=flat["faint"],
        prefill=prefill_fields(visible_text), visible_instructions=tuple(find_instructions(visible_text)),
        active_content=active_content,
    )


_NUMBER = re.compile(r"(?:invoice\s*(?:no\.?|number|#)|inv\s*(?:no\.?|#))\s*[:#]?\s*([A-Za-z0-9][A-Za-z0-9/_-]{2,})", re.I)
_TOTAL = re.compile(r"(?:total(?:\s+due)?|amount\s+due)\s*[:]?\s*(?:EUR|€)?\s*([0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{2})|[0-9]+\.[0-9]{2})", re.I)
_ACCOUNT = re.compile(r"account\s*(?:id|no\.?|number)?\s*[:#]\s*([A-Za-z0-9][A-Za-z0-9 -]{4,40})", re.I)
_BANK = re.compile(r"(?:bic|swift|bank\s*id)\s*[:#]?\s*([A-Z]{6}[A-Z0-9]{2}(?:[A-Z0-9]{3})?)", re.I)


def prefill_fields(text: str) -> dict:
    """Best-effort guesses from the visible text. The owner always confirms them."""
    found: dict = {}
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if lines:
        found["supplier_name"] = lines[0]
    for key, pattern in (("invoice_no", _NUMBER), ("account_id", _ACCOUNT), ("bank_id", _BANK)):
        match = pattern.search(text)
        if match:
            found[key] = match.group(1).strip()
    total = _TOTAL.search(text)
    if total:
        found["amount_minor"] = round(float(total.group(1).replace(",", "")) * 100)
        found["currency"] = "EUR"
    return found
