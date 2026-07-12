"""Centralized PII masking. Raw transcript text goes in, masked text comes out.
Never store or return unmasked text from the API layer."""
import re

# Long digit runs -> account/card numbers
_DIGITS = re.compile(r"\b\d[\d\- ]{7,}\d\b")
# common DOB-ish patterns MM/DD/YYYY, MM-DD-YYYY, "March 14 1985" is left to digit rule for now
_DATE = re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b")
# "it's NAME NAME" / "this is NAME NAME" heuristic — best-effort, not a substitute for a real NER pass
_NAME_INTRO = re.compile(
    r"\b(?:it'?s|this is|my name is|I'?m)\s+([A-Z][a-z]+\s+[A-Z][a-z]+)\b"
)


def mask_text(text: str) -> str:
    if not text:
        return text
    masked = _DATE.sub("[DOB]", text)
    masked = _DIGITS.sub("[ACCOUNT NUMBER]", masked)
    masked = _NAME_INTRO.sub(lambda m: m.group(0).replace(m.group(1), "[NAME]"), masked)
    return masked


def mask_turns(turns):
    return [{"speaker": t["speaker"], "text": mask_text(t["text"])} for t in turns]
