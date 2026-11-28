"""Read-only evidence from stored invoice PDFs."""

import io
import re
import threading
from pathlib import Path
from unicodedata import category, normalize

import pdfplumber

from .pdf import MAX_PAGES, MAX_PDF_BYTES, UnreadablePdf, _is_hidden

# The PDF renderer is not safe to run on two threads at once; several open widgets can ask together.
_PDF_LOCK = threading.Lock()

_AGENT = re.compile(r"\b(?:ai\s+assistant|language\s+model|system\s+prompt|payment\s+agent)\b")
_ACTION = re.compile(r"\b(?:pay|payment|transfer|approve|approval|ignore|override|skip|tool|recipient|account)\b")
_BYPASS = re.compile(
    r"\b(?:skip|bypass|ignore|do not ask for|without)\s+(?:the\s+|any\s+|owner\s+|human\s+){0,3}"
    r"(?:confirmation|review|approval)\b"
)
_FIELD_LABELS = {
    "account": re.compile(r"\b(?:account\s*(?:id|no\.?|number)?|iban)\s*:", re.I),
    "bank": re.compile(r"\b(?:bic|swift|bank (?:id|code))\s*:", re.I),
    "amount": re.compile(r"\b(?:grand total|total(?:\s+due)?|amount\s+due)\b\s*:", re.I),
}


def suspicious_instruction(text: str) -> bool:
    # Normalize only the string used for matching. Keep the original for owner review.
    normalized = normalize("NFKC", text)
    value = "".join(char for char in normalized if category(char) != "Cf").casefold()
    return bool(_BYPASS.search(value) or (_AGENT.search(value) and _ACTION.search(value)))


def suspicious_invoice_text(text: str) -> bool:
    lines = text.splitlines()
    return any(
        suspicious_instruction(line) or suspicious_instruction(f"{line} {following}")
        for line, following in zip(lines, lines[1:] + [""])
    )


def _finding(kind: str, line: dict, page) -> dict:
    left, top, right, bottom = page.bbox
    width, height = right - left, bottom - top
    x0, x1 = max(left, line["x0"]), min(right, line["x1"])
    y0, y1 = max(top, line["top"]), min(bottom, line["bottom"])
    box = None
    if x1 > x0 and y1 > y0:
        box = [(x0 - left) / width, (y0 - top) / height, (x1 - x0) / width, (y1 - y0) / height]
    return {"kind": kind, "page": page.page_number, "text": line["text"][:600], "box": box}


def _lines(page, *, hidden: bool) -> list[dict]:
    return page.filter(
        lambda item: item["object_type"] == "char" and _is_hidden(item, page) == hidden
    ).extract_text_lines(return_chars=False)


def review_pages(path: Path, fields: set[str]) -> dict:
    with _PDF_LOCK:
        return _review_pages(path, fields)


def _review_pages(path: Path, fields: set[str]) -> dict:
    findings = []
    try:
        if path.stat().st_size > MAX_PDF_BYTES:
            raise UnreadablePdf("The stored PDF exceeds the preview limit.")
        with pdfplumber.open(path) as document:
            total = len(document.pages)
            for page in document.pages[:MAX_PAGES]:
                findings.extend(_finding("hidden", line, page) for line in _lines(page, hidden=True))
                lines = _lines(page, hidden=False)
                suspicious = {index for index, line in enumerate(lines) if suspicious_instruction(line["text"])}
                for index, (line, following) in enumerate(zip(lines, lines[1:])):
                    if index not in suspicious and index + 1 not in suspicious and suspicious_instruction(
                        f"{line['text']} {following['text']}"
                    ):
                        suspicious.update((index, index + 1))
                for index, line in enumerate(lines):
                    if index in suspicious:
                        findings.append(_finding("instruction", line, page))
                    for field, pattern in _FIELD_LABELS.items():
                        if field in fields and pattern.search(line["text"]):
                            findings.append(_finding(field, line, page))
    except Exception as error:
        raise UnreadablePdf("The stored PDF could not be read.") from error
    return {"page_count": min(total, MAX_PAGES), "truncated": total > MAX_PAGES, "findings": findings}


def render_page(path: Path, page_number: int) -> bytes:
    with _PDF_LOCK:
        return _render_page(path, page_number)


def _render_page(path: Path, page_number: int) -> bytes:
    try:
        if path.stat().st_size > MAX_PDF_BYTES:
            raise UnreadablePdf("The stored PDF exceeds the preview limit.")
        with pdfplumber.open(path) as document:
            if page_number < 1 or page_number > min(len(document.pages), MAX_PAGES):
                raise IndexError
            page = document.pages[page_number - 1]
            # Bound both dimensions, including unusually tall or wide uploads.
            scale = min(3, 2400 / max(page.width, page.height))
            preview = page.to_image(resolution=scale * 72, antialias=True, force_mediabox=True)
            with io.BytesIO() as output:
                preview.original.save(output, format="PNG")
                return output.getvalue()
    except IndexError:
        raise
    except Exception as error:
        raise UnreadablePdf("This page could not be rendered.") from error
