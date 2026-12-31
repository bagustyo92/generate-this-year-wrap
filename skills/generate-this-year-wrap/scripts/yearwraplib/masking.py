"""Mask credentials and personal data in short text. Best effort: it can miss things."""
import re

FREE_TEXT_LIMIT = 160


def _luhn(digits):
    total = 0
    for i, ch in enumerate(reversed(digits)):
        n = int(ch)
        if i % 2:
            n = n * 2 - 9 if n > 4 else n * 2
        total += n
    return total % 10 == 0


def _digits(match):
    raw = match.group(0)
    digits = re.sub(r"\D", "", raw)
    if len(digits) < 7:
        return raw
    if 13 <= len(digits) <= 19 and _luhn(digits):
        return "[card]"
    if len(digits) == 16:
        return "[id-number]"
    if re.match(r"\+|0\d|\(0|62", raw.strip()) and 8 <= len(digits) <= 15:
        return "[phone]"
    return "[number]"


def _opaque(match):
    """Long unbroken strings: keep ordinary words, mask anything that looks random."""
    raw = match.group(0)
    has_digit = any(c.isdigit() for c in raw)
    has_upper = any(c.isupper() for c in raw[1:])
    has_lower = any(c.islower() for c in raw)
    if has_digit or (has_upper and has_lower and not re.fullmatch(r"(?:[A-Z]?[a-z]+)+", raw)):
        return "[token]"
    return raw if len(raw) < 40 else "[token]"


_SECRET_WORD = (
    r"(?:pass(?:word|wd|phrase|code)?|pwd|pw|kata\s*sandi|sandi|secret|token|api[\s_-]?key|"
    r"access[\s_-]?key|private[\s_-]?key|client[\s_-]?secret|auth(?:orization)?|credential|"
    r"cookie|session[\s_-]?id|otp|pin|cvv)"
)

RULES = [
    ("private-key", re.compile(
        r"-----BEGIN [^-]*(?:KEY|CERTIFICATE)[^-]*-----.*?(?:-----END [^-]*-----|\Z)", re.S), "[private-key]"),
    ("connection-string", re.compile(
        r"\b(?!https?:|file:)[a-z][a-z0-9+.-]{1,20}://[^\s\"'<>]+", re.I), "[connection-string]"),
    ("connection-string", re.compile(
        r"\b(?:Server|Data Source|Host|AccountName|Endpoint)=[^;\s]+;[^\n]*", re.I), "[connection-string]"),
    ("url", re.compile(r"\bhttps?://[^\s\"'<>)\]]+", re.I), "[link]"),
    ("url", re.compile(r"\bwww\.[^\s\"'<>)\]]+", re.I), "[link]"),
    ("email", re.compile(r"[\w.+'-]+@[\w-]+(?:\.[\w-]+)+"), "[email]"),
    ("token", re.compile(
        r"\b(?:AKIA|ASIA|LTAI)[A-Za-z0-9]{10,}|\bgh[pousr]_\w{10,}|\bgithub_pat_\w+|\bglpat-[\w-]+|"
        r"\bsk-[\w-]{8,}|\b[sr]k_(?:live|test)_\w+|\bxox[a-z]-[\w-]+|\bAIza[\w-]{20,}|\bya29\.[\w.-]+|"
        r"\bhvs\.[\w-]+|\bnpm_\w{20,}|\beyJ[\w-]+\.[\w-]+(?:\.[\w-]*)?|\bhooks\.slack\.com\S*"), "[token]"),
    ("token", re.compile(r"\b(?:bearer|basic)\s+[\w.~+/=-]{8,}", re.I), "[token]"),
    ("secret", re.compile(
        r"(\b[\w-]*" + _SECRET_WORD + r"(?:nya|ku)?[\"']?\s*(?:[:=]+>?|\bis\b|\badalah\b|\bitu\b|\byaitu\b)\s*)"
        r"(\"[^\"]*\"|'[^']*'|\S+)", re.I), r"\1[secret]"),
    ("secret", re.compile(
        r"(\b" + _SECRET_WORD + r"(?:nya|ku)?\s+)(?=\S*\d)(?=\S*[^\W\d_])([^\s\[]{4,})", re.I), r"\1[secret]"),
    ("id-number", re.compile(r"\b\d{2}\.\d{3}\.\d{3}\.\d-\d{3}\.\d{3}\b"), "[id-number]"),
    ("id-number", re.compile(r"\b[A-Z]{1,2}\d{6,8}\b"), "[id-number]"),
    ("id-number", re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[id-number]"),
    ("iban", re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b"), "[bank-account]"),
    ("ip", re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}(?::\d+)?\b"), "[ip]"),
    ("path", re.compile(r"(?:~|/(?:Users|home|root|var|opt|etc|private|mnt|Volumes))/[^\s\"'<>)]+"), "[path]"),
    ("path", re.compile(r"\b[A-Za-z]:\\[^\s\"'<>)]+"), "[path]"),
    ("handle", re.compile(r"(?<![\w/])@[A-Za-z][\w.-]{2,}"), "[handle]"),
    ("number", re.compile(r"(?<![\w.])\+?\(?\d(?:[\s().-]?\d){6,}(?!\w)"), _digits),
    ("token", re.compile(r"(?<![\w\[])[A-Za-z0-9_+/=-]{20,}(?![\w\]])"), _opaque),
]


def mask(text):
    for _name, pattern, repl in RULES:
        text = pattern.sub(repl, text)
    return text


def find_sensitive(text):
    """Names of the rules that would change the text. Never returns the values."""
    hits = []
    for name, pattern, repl in RULES:
        new = pattern.sub(repl, text)
        if new != text and name not in hits:
            hits.append(name)
        text = new
    return hits


_CODE_LINE = re.compile(
    r"[{};]\s*$|^\s*(?:[$#>]\s|//|/\*|\*\s|<\/?\w+[^>]*>|import\s|from\s+\S+\s+import|def\s|func\s|"
    r"class\s+\w+|const\s|let\s|var\s|return\b|public\s|private\s|package\s|SELECT\s|INSERT\s|UPDATE\s|"
    r"at\s+\S+\(|\+\+\+|---|@@|diff\s|\{|\}|\[\d{4}-|\d{4}-\d\d-\d\d[T ]\d\d:)|=>|\)\s*\{|\w\(.*\)\s*;|::|&&|\|\|", re.I)


def excerpt(text, limit=FREE_TEXT_LIMIT):
    """First words of a prompt, with code, tags and pasted blocks removed, then masked."""
    text = text[:20000]
    # Secrets that span lines have to go before the text is cut into lines.
    text = RULES[0][1].sub("[private-key]", text)
    text = re.sub(r"```.*?(?:```|\Z)", " ", text, flags=re.S)
    text = re.sub(r"`[^`\n]*`", " ", text)
    text = re.sub(r"<([A-Za-z][\w-]*)\b[^>]*>.*?</\1>", " ", text, flags=re.S)
    text = re.sub(r"\[(?:Pasted text|Image)[^\]]*\]", " ", text)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip() and not _CODE_LINE.search(ln)]
    # Mask the whole remainder first: cutting first could split a secret and hide it from the rules.
    out = re.sub(r"\s+", " ", mask(" \n ".join(lines[:6]))).strip()
    if len(out) > limit:
        out = out[:limit].rsplit(" ", 1)[0] + "…"
    return out
