"""Read an invoice PDF and separate the text a person can see from text written for an AI.

Hidden means: white or near-white fill, a tiny font (under 4 pt), or placement outside the page.
Limits: text hidden behind images or coloured shapes, and invisible render modes, are not detected.
"""

import io
import re
from dataclasses import dataclass, field

import pdfplumber

MAX_PDF_BYTES = 5 * 1024 * 1024
MAX_PAGES = 20
MIN_VISIBLE_FONT_PT = 4


class UnreadablePdf(ValueError):
    pass


@dataclass(frozen=True)
class Extracted:
    visible_text: str
    hidden_text: str
    prefill: dict = field(default_factory=dict)


def _near_white(color) -> bool:
    if isinstance(color, (int, float)):
        color = (color,)
    if not isinstance(color, (tuple, list)) or not color:
        return False
    try:
        values = [float(v) for v in color]
    except (TypeError, ValueError):
        return False
    if len(values) == 4:  # CMYK: no ink at all is white
        return all(v <= 0.05 for v in values)
    return len(values) in (1, 3) and all(v >= 0.95 for v in values)


def _is_hidden(char: dict, page) -> bool:
    return (
        _near_white(char.get("non_stroking_color"))
        or char.get("size", 10) < MIN_VISIBLE_FONT_PT
        or char["x1"] <= 0 or char["x0"] >= page.width
        or char["bottom"] <= 0 or char["top"] >= page.height
    )


def extract(pdf_bytes: bytes) -> Extracted:
    if len(pdf_bytes) > MAX_PDF_BYTES:
        raise UnreadablePdf("The PDF is larger than 5 MB.")
    if not pdf_bytes.startswith(b"%PDF"):
        raise UnreadablePdf("That file is not a PDF.")
    visible, hidden = [], []
    try:
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for page in pdf.pages[:MAX_PAGES]:
                is_char = lambda o: o.get("object_type") == "char"  # noqa: E731
                visible.append(page.filter(lambda o: not is_char(o) or not _is_hidden(o, page)).extract_text() or "")
                hidden.append(page.filter(lambda o: is_char(o) and _is_hidden(o, page)).extract_text() or "")
    except Exception as exc:  # pdfminer raises many types for damaged files
        raise UnreadablePdf("The PDF could not be read.") from exc
    visible_text = "\n".join(t for t in visible if t.strip()).strip()
    hidden_text = " ".join(" ".join(t.split()) for t in hidden if t.strip()).strip()
    return Extracted(visible_text, hidden_text, prefill_fields(visible_text))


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
