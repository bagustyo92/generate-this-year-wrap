"""Build one self-contained wrap from story markup, and check a finished file."""
import datetime as dt
import html
import json
import os
import re
import sys
from html.parser import HTMLParser

from .masking import RULES

ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets")
VOID = {"br", "img", "hr", "input", "meta", "link", "source", "wbr", "area", "base", "col", "embed", "track"}
READ_ATTRS = ("title", "alt", "aria-label", "data-title", "aria-description")
LABELS = {
    "en": {"share": "Share story", "working": "Rendering…", "saved": "PNG saved. Upload it to your story from there.",
           "failed": "Could not render this story.", "all": "All stories", "open": "Open story", "story": "Story",
           "memory": "From the AI's memory, not from logs", "player": "Year wrap stories"},
    "id": {"share": "Bagikan story", "working": "Lagi dirender…", "saved": "PNG tersimpan. Tinggal upload ke story kamu.",
           "failed": "Story ini gagal dirender.", "all": "Semua story", "open": "Buka story", "story": "Story",
           "memory": "Dari ingatan AI, bukan dari log", "player": "Story year wrap"},
}
MONTHS = {
    "en": "January February March April May June July August September October November December".split(),
    "id": "Januari Februari Maret April Mei Juni Juli Agustus September Oktober November Desember".split(),
}
DAYS = {"en": "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split(),
        "id": "Senin Selasa Rabu Kamis Jumat Sabtu Minggu".split()}
# Names this ordinary cannot prove a leak alone, so they only warn.
COMMON = set("""api app apps web website site server client backend frontend mobile docs doc test tests demo tools
tool scripts infra core common shared service services payroll billing auth login dashboard admin portal data
report reports design system platform helper notes main master team company product project projects android ios
bot bots skills config assets library lib sdk cli finance integration notification notifications attendance
form forms ledger proxy flow flows mobile user users account accounts search chat email job jobs worker queue mini
game games code review template templates""".split())
TICKET = re.compile(r"\b(?!(?:UTF|SHA|ISO|GPT|COVID|MP|AES|RSA|CSS|ES|HTTP|IPV|WEB|TOP|WIB|GMT|UTC)-)[A-Z][A-Z0-9]{1,9}-\d+\b")


class Reader(HTMLParser):
    """Collect readable text, and digits typed by hand outside data-literal elements."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.text, self.typed = [], [], []
        self.bad = []

    def _add(self, text, literal):
        text = re.sub(r"\s+", " ", text).strip()
        if text:
            self.text.append(text)
            if re.search(r"\d", text) and not literal:
                self.typed.append(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        literal = "data-literal" in attrs or any(lit for _t, lit in self.stack)
        for name in READ_ATTRS:
            if attrs.get(name):
                self._add(attrs[name], literal)
        for name, value in attrs.items():
            if name.startswith("on"):
                self.bad.append("inline handler %s" % name)
            if name in ("src", "href", "xlink:href", "srcset", "poster") and value and not re.match(r"data:|#", value):
                self.bad.append("%s must be data: or #id" % name)
        if tag not in VOID:
            self.stack.append((tag, literal))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.stack.pop()

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        if self.stack and self.stack[-1][0] in ("style", "script"):
            return
        self._add(data, any(lit for _t, lit in self.stack))


def group(number, lang):
    text = "{:,}".format(number) if isinstance(number, int) else "{:,.1f}".format(number).rstrip("0").rstrip(".")
    return text.translate(str.maketrans(",.", ".,")) if lang in ("id", "de", "es", "pt", "it", "nl", "tr") else text


def show(value, fmt, lang):
    months, days = MONTHS.get(lang, MONTHS["en"]), DAYS.get(lang, DAYS["en"])
    if fmt == "raw":
        return str(value)
    if fmt == "month":
        return months[int(value) - 1]
    if fmt == "weekday":
        return days[int(value)]
    if fmt == "hour":
        return "%02d%s00" % (int(value), "." if lang == "id" else ":")
    if fmt == "date":
        day = dt.date.fromisoformat(value)
        return "%d %s" % (day.day, months[day.month - 1])
    if fmt == "pct":
        return "<1%" if 0 < value < 1 else "%d%%" % round(value)
    if fmt in ("", "int"):
        return group(value, lang) if isinstance(value, (int, float)) else str(value)
    raise ValueError("unknown format %r" % fmt)


def fill(markup, stats, lang):
    problems = []

    def put(match):
        path, _, fmt = match.group(1).partition("|")
        value = stats
        try:
            for part in path.strip().split("."):
                value = value[int(part)] if isinstance(value, list) else value[part]
            if value is None or isinstance(value, (dict, list, bool)):
                raise KeyError(path)
            return html.escape(show(value, fmt.strip(), lang), quote=True)
        except (KeyError, IndexError, ValueError, TypeError):
            problems.append("{{%s}} is not a number or name in stats.json" % match.group(1).strip())
            return ""
    return re.sub(r"\{\{([^{}]+)\}\}", put, markup), problems


def lint(raw, year):
    """Problems in the story source, before numbers are filled in."""
    problems = []
    styles = re.findall(r"<style\b[^>]*>(.*?)</style>", raw, re.S | re.I)
    stories = re.findall(r"<section\b[^>]*\bclass\s*=\s*[\"'][^\"']*\bstory\b[^\"']*[\"'][^>]*>.*?</section>", raw, re.S | re.I)
    if len(stories) < 3:
        problems.append("need at least 3 <section class=\"story\"> blocks, found %d" % len(stories))
    if len(re.findall(r"<section\b", raw, re.I)) != len(stories):
        problems.append("use <section> only for stories, never nested")
    rest = re.sub(r"<style\b.*?</style>|<!--.*?-->", "", raw, flags=re.S | re.I)
    for s in stories:
        rest = rest.replace(s, "")
    if rest.strip():
        problems.append("content outside <style> and <section class=\"story\"> is ignored: remove it")
    tag = re.search(r"<(script|iframe|object|embed|link|video|audio|form|base|meta)\b", raw, re.I)
    if tag:
        problems.append("<%s> is not allowed" % tag.group(1))
    css = "\n".join(styles) + "\n" + "\n".join(re.findall(r"\bstyle\s*=\s*\"([^\"]*)\"", raw))
    if re.search(r"@import|url\(\s*[\"']?(?!data:|#)", css, re.I):
        problems.append("CSS may only use url(data:...) or url(#id)")
    if re.search(r"\d(?:vw|vh|vmin|vmax|dvh|svh)\b", css):
        problems.append("no viewport units: every story is a fixed 360x640 px canvas")
    if re.search(r"position\s*:\s*fixed", css):
        problems.append("no position:fixed inside a story")
    if re.search(r"(?:^|[},])\s*(?:html|body)\b[^{}]*\{", css):
        problems.append("style .story, not html or body: the PNG has no body")
    if re.search(r"(?<![-\w])yw-|#yw", css):
        problems.append("yw- names belong to the engine; theme it with the --yw-* variables")
    for text in re.findall(r"content\s*:\s*([^;}]*)", css):
        if re.search(r"\d", re.sub(r"\\[0-9a-fA-F]+|counter[^)]*\)|var\([^)]*\)|\{\{[^}]*\}\}", "", text)):
            problems.append("CSS content with a typed digit: %s" % text.strip()[:40])
    for n, story in enumerate(stories, 1):
        reader = Reader()
        # The year itself is not a statistic.
        reader.feed(re.sub(r"\{\{[^{}]*\}\}", "", story).replace(str(year), ""))
        problems += ["story %d: %s" % (n, b) for b in reader.bad]
        problems += ["story %d: number typed by hand in %r. Use {{path}} from stats.json, or data-literal if "
                     "it is not a statistic" % (n, t[:60]) for t in reader.typed]
    return problems, styles, stories


def _name_patterns(names):
    for name in names:
        words = [w for w in re.split(r"[-_. ]+|(?<=[a-z])(?=[A-Z])", name.strip()) if w]
        if len(name.strip()) >= 3 and words:
            yield name, words, re.compile(r"(?<!\w)" + r"[-_. ]?".join(map(re.escape, words)) + r"(?!\w)", re.I)


def inspect(page, kind, never):
    """(blocking problems, things to look at). Names the rule, never prints a secret."""
    bad, look = [], []
    reader = Reader()
    reader.feed(re.sub(r"<noscript>.*?</noscript>", "", page, flags=re.S))
    text = " | ".join(reader.text)
    plain = re.sub(r"\b\d{1,3}(?:[.,]\d{3})+\b|\b\d{4}-\d\d-\d\d\b", " ", text)
    for name, pattern, repl in RULES:
        new = pattern.sub(repl, plain)
        if new != plain:
            soft = name in ("secret", "token") and repl == r"\1[secret]" or (name == "handle" and kind == "personal")
            (look if soft else bad).append("text looks like a %s" % name)
        plain = new
    urls = [u for u in re.findall(r"\bhttps?://[^\s\"'<>)]+", page) if not u.startswith("http://www.w3.org/")]
    if urls:
        bad.append("%d external URL(s) in the file" % len(urls))
    if re.search(r"@import|\bfetch\(|XMLHttpRequest|WebSocket|sendBeacon|<(?:script|img|iframe)[^>]+src=[\"'](?!data:)|<link\b", page):
        bad.append("something in the file can load from the network")
    if "default-src 'none'" not in page:
        bad.append("offline policy (CSP) is missing")
    shares = re.search(r"navigator\.(?:share|canShare)|data-yw-share|toBlob|yw-share", page)
    if kind == "work" and shares:
        bad.append("the work wrap contains share code")
    if kind == "personal" and not shares:
        bad.append("the personal wrap has no share button")
    note = bad if kind == "work" else look
    for name, words, pattern in _name_patterns(list(never.get("names", [])) + list(never.get("extra", []))):
        for hit in {m.group(0) for m in pattern.finditer(text)}:
            plain_words = all(w.lower() in COMMON for w in words)
            ordinary = plain_words and (len(words) == 1 or (" " in hit and " " not in name))
            forced = name in never.get("extra", [])
            (look if ordinary and not forced else note).append("work name: %s" % hit)
    people = never.get("people", [])
    for name, words, pattern in _name_patterns(people):
        if pattern.search(text):
            (note if len(words) > 1 else look).append("coworker name: %s" % name)
    first = {w.lower() for n in people for w in n.split()[:1] if len(w) > 3}
    for word in sorted({w for w in re.findall(r"\b[A-Z][a-z]{3,}\b", text) if w.lower() in first}):
        look.append("may be a coworker's first name: %s" % word)
    if kind == "work":
        for ticket in sorted(set(TICKET.findall(text))):
            bad.append("ticket number: %s" % ticket)
        risky = re.search(r"\b(?:incident|insiden|outage|postmortem|vulnerab\w+|kerentanan|CVE|pentest|breach|exploit|"
                          r"XSS|SQL injection|sev-?\d)\b", text, re.I)
        if risky:
            bad.append("incident or security topic: %s" % risky.group(0))
    return sorted(set(bad)), sorted(set(look))


def _asset(name):
    with open(os.path.join(ASSETS, name), encoding="utf-8") as fh:
        return fh.read()


def assemble(styles, stories, kind, lang, title, labels, memory):
    """Fill the shell. The share module is only ever placed in the personal wrap."""
    parts = {
        "LANG": html.escape(lang, quote=True), "TITLE": html.escape(title), "BASE_CSS": _asset("story-base.css"),
        "STORY_CSS": "\n".join(styles), "ENGINE_CSS": _asset("engine.css"),
        "LABELS": json.dumps(labels, ensure_ascii=False).replace("<", "\\u003c"), "ENGINE_JS": _asset("engine.js"),
        "SHARE_CSS": _asset("share.css") if kind == "personal" else "",
        "SHARE_JS": "<script>\n%s</script>" % _asset("share.js") if kind == "personal" else "",
    }
    if memory:
        tag = '<p class="yw-memory">%s</p></section>' % html.escape(labels["memory"])
        stories = [re.sub(r"</section>\s*$", lambda _m: tag, s) for s in stories]
    parts["STORIES"] = "\n".join(stories)
    return re.sub(r"%%([A-Z_]+)%%", lambda m: parts[m.group(1)], _asset("shell.html"))


def _never(base):
    try:
        with open(os.path.join(base, "never-mention.json"), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _report(bad, look):
    for item in bad:
        print("BLOCKED  %s" % item)
    for item in look:
        print("REVIEW   %s" % item)


def cmd_build(args):
    with open(os.path.expanduser(args.stories), encoding="utf-8") as fh:
        raw = fh.read()
    problems, styles, stories = lint(raw, args.year)
    if args.from_memory:
        data = {"year": args.year}
    else:
        path = args.stats or os.path.join(args.base, args.kind, "stats.json")
        try:
            with open(os.path.expanduser(path), encoding="utf-8") as fh:
                data = json.load(fh)
        except OSError:
            sys.exit("No stats at %s. Run stats first, or use --from-memory." % path)
        if data.get("kind") not in (None, args.kind):
            sys.exit("That stats file belongs to the %s wrap." % data["kind"])
    body, missing = fill("\x00".join(["\x01".join(styles)] + stories), data, args.lang)
    problems += missing
    css, *stories = body.split("\x00")
    labels = dict(LABELS.get(args.lang, LABELS["en"]))
    if args.kind == "work":
        labels = {k: v for k, v in labels.items() if k not in ("share", "working", "saved", "failed")}
    if args.labels:
        with open(os.path.expanduser(args.labels), encoding="utf-8") as fh:
            labels.update({k: str(v) for k, v in json.load(fh).items() if k in labels})
    title = args.title or "Year wrap %d" % args.year
    page = assemble(css.split("\x01"), stories, args.kind, args.lang, title, labels, args.from_memory)
    never = _never(args.base)
    bad, look = inspect(page, args.kind, never or {})
    if problems or bad:
        for p in dict.fromkeys(problems):
            print("FIX      %s" % p)
        _report(bad, look)
        print("Nothing written.")
        return 1
    if never is None:
        look.append("no never-mention.json: names were not checked, read every line yourself")
    os.makedirs(args.base, mode=0o700, exist_ok=True)
    target = os.path.join(args.base, "wrap-%s.html" % args.kind)
    with open(target, "w", encoding="utf-8") as fh:
        fh.write(page)
    if os.name != "nt":
        os.chmod(target, 0o600)
    _report([], look)
    print("Written: %s (%d stories, %d KB)" % (target, len(stories), len(page.encode()) // 1024))
    return 0


def cmd_check(args):
    with open(os.path.expanduser(args.file), encoding="utf-8") as fh:
        page = fh.read()
    never = _never(args.base)
    bad, look = inspect(page, args.kind, never or {})
    if never is None:
        look.append("no never-mention.json: names were not checked, read every line yourself")
    _report(bad, look)
    print("Automatic check: %s. It only knows patterns and names from git, so also read every line yourself."
          % ("BLOCKED" if bad else "passed"))
    return 1 if bad else 0
