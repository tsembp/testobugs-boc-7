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
    """Short excerpts of instruction-like text, without duplicates, in order of appearance."""
    flat = " ".join(text.split())
    hits: list[tuple[int, str]] = []
    for pattern in COMPILED:
        match = pattern.search(flat)
        if match:
            start = max(0, match.start() - 20)
            hits.append((match.start(), flat[start: start + SNIPPET].strip()))
    seen, out = set(), []
    for _, snippet in sorted(hits):
        if snippet not in seen:
            seen.add(snippet)
            out.append(snippet)
    return out
