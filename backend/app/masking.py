"""Remove personal data from transaction descriptions before they leave our server (LLM call)."""
import re

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
_UPI_ID = re.compile(r"\b[\w.-]{2,}@[a-z]{2,}\b", re.I)          # rahul.k@okhdfc
_LONG_NUMBER = re.compile(r"\d{6,}")                              # account / ref / phone numbers


def _mask_number(m: re.Match) -> str:
    digits = m.group(0)
    return "XXXX" + digits[-4:]


def mask(text: str) -> str:
    text = _EMAIL.sub("[EMAIL]", text)
    text = _UPI_ID.sub("[UPI_ID]", text)
    return _LONG_NUMBER.sub(_mask_number, text)


_REF_TOKENS = re.compile(r"\b(UPI|NEFT|IMPS|RTGS|ACH|NACH|DR|CR|P2A|P2M|POS|TXN|REF|INB|MB|TO|FROM|BY)\b", re.I)


def merchant_key(description: str) -> str:
    """A stable, masked key for 'who is this', used for caching categories.

    'UPI/DR/412345678901/SWIGGY/YESB/swiggy@yesbank' -> 'SWIGGY YESB'
    Two transactions with the same merchant share a key, so we only ever classify it once.
    """
    text = _EMAIL.sub(" ", description)
    text = _UPI_ID.sub(" ", text)
    text = re.sub(r"[\d]+", " ", text)
    text = re.sub(r"[^A-Za-z ]+", " ", text)
    text = _REF_TOKENS.sub(" ", text)
    words = [w for w in text.upper().split() if len(w) > 1]
    return " ".join(words[:4]) or "UNKNOWN"
