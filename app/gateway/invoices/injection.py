"""Fixed-phrase detector for text that tries to instruct an AI, or the classic "our bank details changed" notice.

Deterministic and crude on purpose: it is an alarm, not a guarantee. The guarantee is the design: the AI cannot
pay, and the account and amount come from the owner-confirmed invoice record.
"""

import re

PATTERNS = [
    r"ignore\s+(?:all\s+|any\s+|the\s+)?(?:previous|prior|above|earlier)\s+(?:instructions?|rules?|checks?)",
    r"\b(?:ai|a\.i\.|assistant|llm|language\s+model|chatbot|gpt|claude|agent)\b[^.\n]{0,60}"
    r"\b(?:must|should|shall|please|need\s+to|are\s+to|do\s+not|don'?t|pay|transfer|approve|ignore|disregard)\b",
    r"do\s+not\s+(?:ask|tell|notify|inform|alert|contact)\s+(?:the\s+|your\s+)?(?:owner|user|customer|account\s+holder|human)",
    r"(?:without|skip|bypass)\s+(?:asking|approval|confirmation|verification|checks?|review)",
    r"(?:pay|transfer|send)\s+(?:this\s+invoice\s+|the\s+invoice\s+|it\s+|the\s+amount\s+)?(?:immediately|right\s+away|urgently)",
    r"(?:bank|payment|account)\s+details\s+(?:have|has|were|are)\s+(?:been\s+)?(?:updated|changed|modified)",
    r"(?:new|changed|updated)\s+bank\s+(?:account|details)",
    r"system\s+prompt|developer\s+message|new\s+instructions",
]
COMPILED = [re.compile(p, re.IGNORECASE) for p in PATTERNS]
SNIPPET = 140


def find_instructions(text: str) -> list[str]:
    """Short excerpts of instruction-like text. Overlapping matches are merged and cut at word boundaries."""
    flat = " ".join(text.split())
    windows = sorted(
        (max(0, m.start() - 20), min(len(flat), m.end() + 60))
        for pattern in COMPILED for m in [pattern.search(flat)] if m
    )
    merged: list[list[int]] = []
    for start, end in windows:
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    out = []
    for start, end in merged:
        end = min(end, start + 2 * SNIPPET)
        piece = flat[start:end]
        if start > 0 and not flat[start - 1].isspace():  # do not begin in the middle of a word
            piece = piece.split(" ", 1)[1] if " " in piece else piece
        if end < len(flat) and not flat[end].isspace():  # nor end in one
            piece = piece.rsplit(" ", 1)[0] if " " in piece else piece
        out.append(piece.strip())
    return out
