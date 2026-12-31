"""Read-only readers. Each one adds Prompts to a History; none of them follows AI replies."""
import collections
import concurrent.futures
import concurrent.futures.process
import glob
import json
import os
import re

from .model import AGENT, HUMAN, UNCLEAR, History, Prompt, app_data, open_sqlite, parse_ts, uri_to_path

# Text that only an orchestrator or a harness writes at the start of a "user" message.
AGENT_MARKERS = re.compile(
    r"You are a dispatched (?:worker|agent)|Your task ID is:|You are working inside Orca, a multi-agent IDE|"
    r"^\s*<(?:task-notification|teammate-message|system_notification|agent-message)\b|"
    r"^\s*You are (?:a |an )?(?:sub-?agent|background agent|scheduled)", re.I)
UI_COMMANDS = {
    "clear", "login", "logout", "exit", "quit", "model", "config", "help", "status", "cost", "usage", "resume",
    "compact", "mcp", "plugin", "plugins", "permissions", "theme", "vim", "terminal-setup", "doctor", "agents",
    "hooks", "memory", "context", "fast", "effort", "skills", "reload-skills", "reload-plugins", "ide", "rename",
    "release-notes", "upgrade", "bug", "feedback", "export", "statusline", "add-dir", "copy", "color", "tasks",
}


def is_ui_command(text):
    m = re.match(r"\s*/([\w:-]+)", text)
    return bool(m) and m.group(1).lower() in UI_COMMANDS


def _read_json(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _lines(path, keep=None):
    """Lines as text. `keep` tests the raw bytes first: transcripts are large and mostly AI output."""
    try:
        with open(path, "rb") as fh:
            for raw in fh:
                if keep is None or keep(raw):
                    yield raw.decode("utf-8", "replace")
    except OSError:
        return


def _claude_row(raw):
    return (b'"user"' in raw and b'"toolUseResult"' not in raw) or b"-title" in raw[:400]


_COPILOT_NOISE = re.compile(
    rb'"k"\s*:\s*\[\s*"(?:inputState"|requests"\s*,\s*\d+\s*,\s*"(?:response|result|followups|contentReferences|'
    rb'responseMarkdownInfo|codeCitations|modelState|completionTokens|elapsedMs)")')


def _copilot_row(raw):
    return not _COPILOT_NOISE.search(raw[:200])


# --- Claude Code ---------------------------------------------------------------------------------

def claude_home():
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")


def _user_text(row):
    """Text of a real user message, or None for tool results and harness rows."""
    if row.get("type") != "user" or row.get("isMeta") or row.get("isCompactSummary") or "toolUseResult" in row:
        return None
    content = (row.get("message") or {}).get("content")
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return None
    if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
        return None
    return "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")


def launcher_hints(orca_db=None):
    """Who sent each prompt, from Orca's own database when it is installed. {message id: origin}"""
    path = orca_db or os.path.join(app_data("orca"), "agent-session-domain.db")
    hints = {}
    if not os.path.exists(path):
        return hints
    try:
        con = open_sqlite(path)
        for message_id, payload in con.execute(
                "SELECT message_id, payload_json FROM journal_submission_attempts"):
            row = json.loads(payload)
            kind, origin = (row.get("source") or {}).get("kind"), row.get("origin")
            if origin == "client" and kind == "user":
                who = HUMAN
            elif kind == "agent" or (origin == "host" and kind is None):
                who = AGENT
            else:
                who = UNCLEAR
            # Orca writes the transcript row id as "claude:<session>:<row>".
            row_id = str(row.get("providerItemId") or "").rsplit(":", 1)[-1]
            for key in (row_id, row.get("clientMessageId"), message_id):
                if isinstance(key, str) and key:
                    hints[key] = who
        con.close()
    except Exception:  # Private schema of another app: any surprise means "no hints", not a crash.
        return {}
    return hints


def _claude_origin(row, text, hints):
    """(origin, weak)"""
    if row.get("isSidechain") or AGENT_MARKERS.search(text[:6000]):
        return AGENT, False
    kind = (row.get("origin") or {}).get("kind") if isinstance(row.get("origin"), dict) else None
    source, turn, entry = row.get("promptSource"), row.get("turnOrigin"), row.get("entrypoint")
    if kind == "human" or source == "typed" or turn == "human":
        return HUMAN, False
    if source == "system" or turn in ("task_notification", "peer") or kind in ("task-notification", "peer"):
        return AGENT, False
    for key in (row.get("uuid"), row.get("promptId")):
        if key in hints:
            return hints[key], True
    if entry in ("sdk-cli", "sdk-ts", "sdk-py"):   # `claude -p` and scripts
        return AGENT, False
    if entry in ("cli", "claude-vscode", "claude-desktop", "claude-jetbrains") and source != "sdk":
        return HUMAN, False
    return UNCLEAR, False


def read_claude(hist, home=None, hints=None):
    home = home or claude_home()
    hints = launcher_hints() if hints is None else hints
    src = "claude"
    seen_rows = set()
    by_session = collections.defaultdict(list)

    for path in sorted(glob.glob(os.path.join(home, "projects", "*", "*.jsonl"))):
        session = os.path.splitext(os.path.basename(path))[0]
        title = custom = None
        last_opener = None
        for line in _lines(path, _claude_row):
            try:
                row = json.loads(line)
            except ValueError:
                hist.note(src, "unreadable_lines")
                continue
            if not isinstance(row, dict):
                continue
            if row.get("type") == "ai-title":
                title = row.get("aiTitle") or row.get("title") or title
            elif row.get("type") == "custom-title":
                custom = row.get("customTitle") or row.get("title") or custom
            text = _user_text(row)
            if text is None:
                continue
            ts = parse_ts(row.get("timestamp"))
            if ts is None:
                continue
            # A resumed or forked session copies old rows into a new file with the same uuid.
            uid = row.get("uuid")
            if uid:
                if uid in seen_rows:
                    hist.note(src, "copied_rows_skipped")
                    continue
                seen_rows.add(uid)
            command = False
            name = re.search(r"<command-name>\s*/?([\w:-]+)", text)
            if name:
                args = re.search(r"<command-args>(.*?)</command-args>", text, re.S)
                text = "/%s %s" % (name.group(1), args.group(1).strip() if args else "")
                command = is_ui_command(text)
            elif re.match(r"\s*<(?:local-command|bash-(?:stdout|stderr))", text):
                continue
            elif re.match(r"\s*\[Request interrupted", text):
                continue
            text = re.sub(r"<system-reminder>.*?</system-reminder>", "", text, flags=re.S)
            origin, weak = _claude_origin(row, text, hints)
            p = Prompt(src, session, ts, origin, row.get("cwd"), text.strip(), uid, weak, command)
            by_session[session].append(p)
            last_opener = p
        if last_opener is not None and (custom or title):
            hist.titles[(src, session)] = custom or title

    for path in glob.glob(os.path.join(home, "projects", "*", "*", "subagents", "**", "*.jsonl"), recursive=True):
        for line in _lines(path):
            try:
                row = json.loads(line)
            except ValueError:
                continue
            ts = parse_ts(row.get("timestamp")) if isinstance(row, dict) else None
            if ts:
                key = (src, "sub:" + os.path.splitext(os.path.basename(path))[0])
                hist.agent_runs[key] = (ts, row.get("cwd") or "")
                break

    # history.jsonl is what was typed at the terminal prompt, and it survives transcript cleanup.
    for line in _lines(os.path.join(home, "history.jsonl")):
        try:
            row = json.loads(line)
        except ValueError:
            hist.note(src, "unreadable_lines")
            continue
        ts = parse_ts(row.get("timestamp")) if isinstance(row, dict) else None
        if ts is None:
            continue
        text = (row.get("display") or "").strip()
        session = row.get("sessionId") or "history:%s:%s" % (row.get("project"), ts.date())
        twin = None
        for p in by_session.get(session, ()):
            gap = abs((p.ts - ts).total_seconds())
            typed = str(p.uid or "").startswith("history:")
            if not typed and (gap <= 5 or (gap <= 600 and p.text[:60].strip() == text[:60].strip())):
                twin = p
                break
        if twin is not None:
            twin.origin, twin.weak = HUMAN, False
            hist.note(src, "in_both_history_and_transcript")
            continue
        uid = "history:%s:%s" % (session, row.get("timestamp"))
        by_session[session].append(
            Prompt(src, session, ts, HUMAN, row.get("project"), text, uid, False, is_ui_command(text)))

    for prompts in by_session.values():
        hist.prompts.extend(prompts)

    stats = _read_json(os.path.join(home, "stats-cache.json")) or {}
    months = {}
    for day in stats.get("dailyActivity") or []:
        month = months.setdefault(str(day.get("date"))[:7], {"days": 0, "sessions": 0, "messages": 0})
        month["days"] += 1
        month["sessions"] += day.get("sessionCount") or 0
        month["messages"] += day.get("messageCount") or 0
    if months:
        hist.unattributed["claude stats-cache"] = months


# --- Cursor --------------------------------------------------------------------------------------

def cursor_paths():
    return (os.path.join(app_data("Cursor"), "User", "globalStorage", "state.vscdb"),
            os.path.join(os.path.expanduser("~"), ".cursor", "projects"))


def read_cursor(hist, db=None, projects=None):
    default_db, default_projects = cursor_paths()
    db, projects = db or default_db, projects or default_projects
    src = "cursor"
    known = set()
    if os.path.exists(db):
        con = open_sqlite(db)
        chats = {}
        for (value,) in con.execute(
                "SELECT value FROM cursorDiskKV WHERE key >= 'composerData:' AND key < 'composerData;'"):
            try:
                row = json.loads(value)
            except (TypeError, ValueError):
                continue
            if not isinstance(row, dict) or not row.get("composerId"):
                continue
            cid = row["composerId"]
            known.add(cid)
            repos = [r.get("repoPath") for r in row.get("trackedGitRepos") or [] if isinstance(r, dict)]
            where = row.get("workspaceIdentifier") or {}
            path = (repos[0] if repos and repos[0] else "") or uri_to_path(where.get("uri"))
            if not path and where.get("configPath"):
                path = os.path.dirname(uri_to_path(where["configPath"]))
            headers = row.get("fullConversationHeadersOnly") or []
            created = parse_ts(row.get("createdAt"))
            if row.get("subagentInfo") or row.get("isBestOfNSubcomposer"):
                if created and (headers or row.get("conversation")):
                    hist.agent_runs[(src, cid)] = (created, path)
                continue
            chats[cid] = (created, path)
            if row.get("name"):
                hist.titles[(src, cid)] = row["name"]
            for bubble in row.get("conversation") or []:   # older versions keep messages inline
                if isinstance(bubble, dict) and bubble.get("type") == 1:
                    _cursor_bubble(hist, cid, bubble, created, path)
            if not headers and not row.get("conversation"):
                hist.note(src, "empty_chats_skipped")
            for head in headers:
                if head.get("type") != 1:
                    continue
                got = con.execute("SELECT value FROM cursorDiskKV WHERE key = ?",
                                  ("bubbleId:%s:%s" % (cid, head.get("bubbleId")),)).fetchone()
                try:
                    bubble = json.loads(got[0]) if got and got[0] else {}
                except ValueError:
                    bubble = {}
                bubble.setdefault("bubbleId", head.get("bubbleId"))
                bubble.setdefault("createdAt", head.get("createdAt"))
                _cursor_bubble(hist, cid, bubble, created, path)
        con.close()

    # Transcripts repeat the chats above. Only ids the database does not know are new (CLI runs), and
    # nothing in them says whether a person or a script started the run.
    for path in glob.glob(os.path.join(projects, "*", "agent-transcripts", "**", "*.jsonl"), recursive=True):
        cid = os.path.splitext(os.path.basename(path))[0]
        if cid in known:
            hist.note(src, "transcripts_already_in_database")
            continue
        known.add(cid)
        ts = parse_ts(os.path.getmtime(path))
        if "subagents" in path.replace("\\", "/").split("/"):
            hist.agent_runs[(src, cid)] = (ts, "")
            continue
        for i, line in enumerate(_lines(path)):
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict) and row.get("role") == "user":
                hist.prompts.append(Prompt(src, cid, ts, UNCLEAR, "", "", "%s:%d" % (cid, i)))


def _cursor_bubble(hist, cid, bubble, created, path):
    ts = parse_ts(bubble.get("createdAt")) or created
    if ts is None:
        return
    text = bubble.get("text") or ""
    agent = bubble.get("isSimulatedMsg") or bubble.get("subagentSpawnTaskToolCallId") or AGENT_MARKERS.search(text[:6000])
    hist.prompts.append(Prompt("cursor", cid, ts, AGENT if agent else HUMAN, path, text.strip(),
                               bubble.get("bubbleId"), False, is_ui_command(text)))


# --- VS Code Copilot -----------------------------------------------------------------------------

def copilot_roots():
    return [os.path.join(app_data(a), "User") for a in ("Code", "Code - Insiders", "VSCodium")]


def replay_mutation_log(lines):
    """VS Code .jsonl chats: kind 0 is the start state, then 1 sets, 2 truncates/appends, 3 deletes."""
    state = None
    for line in lines:
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        kind, keys = entry.get("kind"), entry.get("k") or []
        if kind == 0:
            state = entry.get("v")
            continue
        if state is None or not keys:
            continue
        try:
            target = state
            for key in keys[:-1]:
                target = target[key]
            last = keys[-1]
            if kind == 1:
                if isinstance(target, list) and last == len(target):
                    target.append(entry.get("v"))
                else:
                    target[last] = entry.get("v")
            elif kind == 2:
                if isinstance(target, dict):
                    items = target.setdefault(last, [])
                else:
                    items = target[last]
                if entry.get("i") is not None:
                    del items[entry["i"]:]
                items.extend(entry.get("v") or [])
            elif kind == 3:
                del target[last]
        except (KeyError, IndexError, TypeError, AttributeError):
            continue
    return state


def read_copilot(hist, roots=None):
    src = "copilot"
    seen = set()
    for root in roots or copilot_roots():
        files = glob.glob(os.path.join(root, "workspaceStorage", "*", "chatSessions", "*"))
        files += glob.glob(os.path.join(root, "globalStorage", "emptyWindowChatSessions", "*"))
        for path in sorted(files):
            if path.endswith(".jsonl"):
                chat = replay_mutation_log(_lines(path, _copilot_row))
            elif path.endswith(".json"):
                chat = _read_json(path)
            else:
                continue
            if not isinstance(chat, dict):
                hist.note(src, "unreadable_chats")
                continue
            folder = ""
            holder = os.path.dirname(os.path.dirname(path))
            if os.path.basename(os.path.dirname(holder)) == "workspaceStorage":
                ws = _read_json(os.path.join(holder, "workspace.json")) or {}
                folder = uri_to_path(ws.get("folder"))
                if not folder and ws.get("workspace"):
                    folder = os.path.dirname(uri_to_path(ws["workspace"]))
            session = chat.get("sessionId") or os.path.splitext(os.path.basename(path))[0]
            if chat.get("customTitle"):
                hist.titles[(src, session)] = chat["customTitle"]
            if not chat.get("requests"):
                hist.note(src, "empty_chats_skipped")
            for i, req in enumerate(chat.get("requests") or []):
                if not isinstance(req, dict):
                    continue
                uid = req.get("requestId") or "%s:%d" % (session, i)
                if uid in seen:
                    hist.note(src, "copied_rows_skipped")
                    continue
                seen.add(uid)
                if req.get("confirmation"):   # a click on Continue/Allow, not a prompt
                    hist.note(src, "confirmation_clicks_skipped")
                    continue
                ts = parse_ts(req.get("timestamp")) or parse_ts(chat.get("creationDate"))
                if ts is None:
                    continue
                message = req.get("message")
                text = message if isinstance(message, str) else (message or {}).get("text") or ""
                origin = HUMAN
                if req.get("isSystemInitiated") or AGENT_MARKERS.search(text[:6000]):
                    origin = AGENT
                elif chat.get("isImported"):
                    origin = UNCLEAR
                hist.prompts.append(Prompt(src, session, ts, origin, folder, text.strip(), uid, False,
                                           is_ui_command(text)))


# --- Normalized import ---------------------------------------------------------------------------

def read_import(hist, path):
    """JSONL, one user prompt per line. Format: references/normalized-format.md"""
    seen = set()
    for number, line in enumerate(_lines(path), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            raise SystemExit("%s line %d is not JSON" % (os.path.basename(path), number))
        ts = parse_ts(row.get("ts")) if isinstance(row, dict) else None
        if ts is None or not row.get("session") or not row.get("source"):
            raise SystemExit("%s line %d needs ts, session and source" % (os.path.basename(path), number))
        origin = row.get("origin") if row.get("origin") in (HUMAN, AGENT) else UNCLEAR
        src, session = str(row["source"]).lower(), str(row["session"])
        text = str(row.get("text") or "")
        uid = str(row.get("id") or "%s:%s:%s" % (session, ts.timestamp(), text[:80]))
        if (src, uid) in seen:
            hist.note(src, "copied_rows_skipped")
            continue
        seen.add((src, uid))
        if row.get("title"):
            hist.titles[(src, session)] = str(row["title"])
        hist.prompts.append(Prompt(src, session, ts, origin, row.get("project"), text, uid, False,
                                   is_ui_command(text)))


READERS = {"claude": read_claude, "cursor": read_cursor, "copilot": read_copilot}


def available():
    """Which built-in sources have any data on this machine."""
    found = []
    home = claude_home()
    if os.path.exists(os.path.join(home, "history.jsonl")) or os.path.isdir(os.path.join(home, "projects")):
        found.append("claude")
    if os.path.exists(cursor_paths()[0]) or glob.glob(os.path.join(cursor_paths()[1], "*", "agent-transcripts")):
        found.append("cursor")
    if any(glob.glob(os.path.join(r, "*", "*", "chatSessions")) or
           os.path.isdir(os.path.join(r, "globalStorage", "emptyWindowChatSessions")) for r in copilot_roots()):
        found.append("copilot")
    return found


def _long_lines(text):
    """Normalized long lines of a prompt: boilerplate shows up here even when a title comes first."""
    for line in text[:20000].splitlines():
        line = re.sub(r"\W+", " ", re.sub(r"\d+|https?://\S+", "#", line)).strip().lower()
        if len(line) >= 50:
            yield line[:120]


def settle(hist):
    """Final pass: drop repeats across sources and demote prompts that look machine-written.

    A launcher may label button- or script-started sessions as "user". When the opening prompt is
    long, shares a long line with the openings of two or more other sessions, and that label is the
    only evidence, call it unclear.
    """
    seen, kept = set(), []
    for p in sorted(hist.prompts, key=lambda p: p.ts):
        key = (p.source, p.uid) if p.uid else None
        if key and key in seen:
            hist.note(p.source, "copied_rows_skipped")
            continue
        if key:
            seen.add(key)
        kept.append(p)
    hist.prompts = kept
    openers = {}
    for p in kept:
        openers.setdefault((p.source, p.session), p)
    lines = {key: set(_long_lines(p.text)) for key, p in openers.items() if len(p.text) >= 120}
    counts = collections.Counter(line for found in lines.values() for line in found)
    for key, p in openers.items():
        if p.weak and p.origin == HUMAN and any(counts[line] >= 3 for line in lines.get(key, ())):
            p.origin = UNCLEAR
            hist.note(p.source, "repeated_template_openers_marked_unclear")
    return hist


def read_one(name):
    hist = History()
    READERS[name](hist)
    return hist


def read_many(names):
    """Read built-in sources side by side. They share nothing, so order does not matter."""
    if len(names) < 2:
        return [read_one(n) for n in names]
    try:
        with concurrent.futures.ProcessPoolExecutor(max_workers=min(len(names), os.cpu_count() or 1)) as pool:
            return list(pool.map(read_one, names))
    except (OSError, ImportError, concurrent.futures.process.BrokenProcessPool):
        return [read_one(n) for n in names]   # sandboxes may forbid worker processes
