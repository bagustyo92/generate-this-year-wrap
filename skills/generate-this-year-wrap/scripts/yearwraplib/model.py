"""Shared record type, time helpers and per-OS paths."""
import datetime as dt
import os
import re
import sys

HUMAN, AGENT, UNCLEAR = "human", "agent", "unclear"


class Prompt:
    """One user-role message. `weak` means the origin rests on a launcher label only."""
    __slots__ = ("source", "session", "ts", "origin", "path", "text", "uid", "weak", "command")

    def __init__(self, source, session, ts, origin, path="", text="", uid=None, weak=False, command=False):
        self.source, self.session, self.ts, self.origin = source, session, ts, origin
        self.path, self.text, self.uid, self.weak, self.command = path or "", text or "", uid, weak, command


class History:
    def __init__(self):
        self.prompts = []
        self.titles = {}        # (source, session) -> title
        self.agent_runs = {}    # (source, session) -> (ts, path): sessions with no user of their own
        self.notes = {}         # source -> {note: count}
        self.unattributed = {}  # source -> {month: {...}} shown for coverage, never summed

    def note(self, source, name, n=1):
        bucket = self.notes.setdefault(source, {})
        bucket[name] = bucket.get(name, 0) + n

    def merge(self, other):
        self.prompts.extend(other.prompts)
        for mine, theirs in ((self.titles, other.titles), (self.agent_runs, other.agent_runs),
                             (self.unattributed, other.unattributed)):
            mine.update(theirs)
        for source, notes in other.notes.items():
            for name, n in notes.items():
                self.note(source, name, n)


def parse_ts(value):
    """Epoch seconds, epoch ms or ISO 8601 -> aware local datetime, else None."""
    try:
        if isinstance(value, bool) or value is None:
            return None
        if isinstance(value, (int, float)):
            secs = value / 1000.0 if value > 1e11 else float(value)
            return dt.datetime.fromtimestamp(secs).astimezone()
        text = str(value).strip()
        if re.fullmatch(r"\d{10,13}(?:\.\d+)?", text):
            return parse_ts(float(text))
        text = re.sub(r"Z$", "+00:00", text)
        # Python before 3.11 only takes 3 or 6 fractional digits.
        text = re.sub(r"\.(\d+)", lambda m: "." + (m.group(1) + "000000")[:6], text)
        return dt.datetime.fromisoformat(text).astimezone()
    except (ValueError, OverflowError, OSError):
        return None


def app_data(app):
    """Folder where a desktop app keeps its data on this OS."""
    home = os.path.expanduser("~")
    if sys.platform == "darwin":
        return os.path.join(home, "Library", "Application Support", app)
    if os.name == "nt":
        return os.path.join(os.environ.get("APPDATA") or os.path.join(home, "AppData", "Roaming"), app)
    return os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.join(home, ".config"), app)


def uri_to_path(uri):
    from urllib.parse import unquote, urlparse
    if not uri:
        return ""
    if isinstance(uri, dict):
        uri = uri.get("fsPath") or uri.get("path") or uri.get("external") or ""
    if not uri.startswith("file:"):
        return "" if "://" in uri else uri
    path = unquote(urlparse(uri).path)
    return path[1:] if re.match(r"/[A-Za-z]:", path) else path


def open_sqlite(path):
    """Open without writing. With no pending WAL, `immutable` stops SQLite creating side files."""
    import pathlib
    import sqlite3
    wal = path + "-wal"
    busy = os.path.exists(wal) and os.path.getsize(wal) > 0
    uri = pathlib.Path(os.path.abspath(path)).as_uri() + ("?mode=ro" if busy else "?mode=ro&immutable=1")
    con = sqlite3.connect(uri, uri=True, timeout=10)
    con.execute("PRAGMA query_only=1")
    con.text_factory = lambda b: b.decode("utf-8", "replace")
    return con
