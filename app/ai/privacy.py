"""26. Data privacy: hide contact details from the AI provider, then put them back.

This catches email addresses and phone numbers only. It cannot find names or
health details, so users are still told not to use private documents.
"""
import re

_PATTERNS = (
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),
    ("PHONE", re.compile(r"(?<![\w+])(?:\+\d{1,3}[ -]?\(?\d{2,4}\)?[ -]?\d{3}[ -]?\d{3,4}"
                         r"|(?:254[ -]?|\(?0)[17]\d{2}\)?[ -]?\d{3}[ -]?\d{3})(?!\w)")),
)
PLACEHOLDER = re.compile(r"\[(?:EMAIL|PHONE)_\d+\]")


class Redactor:
    """Use one per request, so the same value always gets the same placeholder."""

    def __init__(self):
        self.values = {}

    def hide(self, text: str) -> str:
        for kind, pattern in _PATTERNS:
            text = pattern.sub(lambda m, kind=kind: self._token(kind, m.group()), text)
        return text

    def _token(self, kind: str, value: str) -> str:
        for token, stored in self.values.items():
            if stored == value:
                return token
        token = f"[{kind}_{len(self.values) + 1}]"
        self.values[token] = value
        return token

    def restore(self, value):
        if isinstance(value, str):
            return PLACEHOLDER.sub(lambda m: self.values.get(m.group(), m.group()), value)
        if isinstance(value, list):
            return [self.restore(v) for v in value]
        if isinstance(value, dict):
            return {k: self.restore(v) for k, v in value.items()}
        return value
