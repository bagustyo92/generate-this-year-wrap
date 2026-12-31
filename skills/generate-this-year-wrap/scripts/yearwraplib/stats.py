"""Aggregate prompts into the only numbers a wrap may show."""
import collections
import datetime as dt
import re

from .masking import excerpt, mask
from .model import AGENT, HUMAN, UNCLEAR

_HABITS = {
    "thanks": r"\b(?:thanks?|thank you|thx|makasih|terima ?kasih|trims|suwun|nuhun|gracias|merci|arigatou?)\b",
    "please": r"\b(?:please|pls|plz|tolong|mohon|por favor)\b",
    "sorry": r"\b(?:sorry|maaf|my bad)\b",
    "fix": r"\b(?:fix|bug|error|broken|benerin|perbaiki|rusak)\b",
    "why": r"\b(?:why|kenapa|mengapa|kok)\b",
    "again": r"\b(?:again|still|lagi|masih)\b",
}
_HABITS = {k: re.compile(v, re.I) for k, v in _HABITS.items()}
_SHORT_YES = re.compile(r"^\W*(?:y|ya|yes|yep|yup|ok|oke|okay|go|gas|gass+|lanjut|continue|sure|do it|sip|lgtm)\W*$", re.I)


def pct(part, whole):
    return round(100.0 * part / whole, 1) if whole else 0


def streaks(days):
    best = run = 0
    start = best_start = best_end = prev = None
    for day in sorted(days):
        if prev and (day - prev).days == 1:
            run += 1
        else:
            run, start = 1, day
        if run > best:
            best, best_start, best_end = run, start, day
        prev = day
    return {"days": best, "from": best_start.isoformat() if best else None,
            "to": best_end.isoformat() if best else None}


def monthly(hist, year):
    """Coverage per source and month: what the scan prints."""
    table = {}
    human_sessions, other = {}, {}
    for p in hist.prompts:
        if p.ts.year != year or p.command:
            continue
        cell = table.setdefault(p.source, {}).setdefault(p.ts.month, collections.Counter())
        cell["prompts_" + p.origin] += 1
        key = (p.source, p.ts.month, p.session)
        (human_sessions if p.origin == HUMAN else other).setdefault(key, p.origin)
        if p.origin == AGENT:
            other[key] = AGENT
    for key in human_sessions:
        table[key[0]][key[1]]["chats_human"] += 1
    for key, origin in other.items():
        if key not in human_sessions:
            table[key[0]][key[1]]["sessions_" + origin] += 1
    for (source, _sid), (ts, _path) in hist.agent_runs.items():
        if ts.year == year:
            table.setdefault(source, {}).setdefault(ts.month, collections.Counter())["subagent_runs"] += 1
    return {s: {"%d-%02d" % (year, m): dict(c) for m, c in sorted(t.items())} for s, t in sorted(table.items())}


def build(prompts, agent_runs, commit_days, year, project_of, names=None):
    """prompts: every Prompt of one sphere and year. names: {project key: label}, or None to hide them."""
    mine = [p for p in prompts if p.origin == HUMAN and not p.command]
    sessions = collections.defaultdict(list)
    for p in mine:
        sessions[(p.source, p.session)].append(p)
    human_ids = set(sessions)
    agent_ids = {(p.source, p.session) for p in prompts if p.origin == AGENT} - human_ids
    unclear_ids = {(p.source, p.session) for p in prompts if p.origin == UNCLEAR} - human_ids - agent_ids
    days = collections.Counter(p.ts.date() for p in mine)
    hours = collections.Counter(p.ts.hour for p in mine)
    weekdays = collections.Counter(p.ts.weekday() for p in mine)
    months = collections.Counter(p.ts.month for p in mine)
    month_days = collections.Counter(d.month for d in days)
    total = len(mine)
    top_month = max(months.values()) if months else 0
    top_hour = max(hours.values()) if hours else 0
    out = {
        "year": year,
        "human": {
            "prompts": total, "chats": len(sessions), "active_days": len(days),
            "active_days_share": pct(len(days), 366 if year % 4 == 0 and (year % 100 or not year % 400) else 365),
            "prompts_per_active_day": round(total / len(days), 1) if days else 0,
            "prompts_per_chat": round(total / len(sessions), 1) if sessions else 0,
            "first_day": min(days).isoformat() if days else None,
            "last_day": max(days).isoformat() if days else None,
            "longest_streak": streaks(days),
            "projects": len({project_of(p) for p in mine} - {"none"}),
        },
        # Runs nobody typed: workers, scripts, subagents. Kept apart from the human numbers on purpose.
        "agents": {"sessions": len(agent_ids), "subagent_runs": len(agent_runs)},
        "unclear": {"sessions": len(unclear_ids),
                    "prompts": sum(1 for p in prompts if p.origin == UNCLEAR and not p.command)},
        "months": [{"month": m, "prompts": months[m], "active_days": month_days[m],
                    "share_of_top": pct(months[m], top_month)} for m in range(1, 13)],
        "hours": [{"hour": h, "prompts": hours[h], "share_of_top": pct(hours[h], top_hour)} for h in range(24)],
        "weekdays": [{"weekday": w, "prompts": weekdays[w], "share": pct(weekdays[w], total)} for w in range(7)],
    }
    out["parts_of_day"] = {
        name: {"prompts": sum(hours[h] for h in span), "share": pct(sum(hours[h] for h in span), total)}
        for name, span in (("night", range(0, 5)), ("morning", range(5, 12)),
                           ("afternoon", range(12, 18)), ("evening", range(18, 24)))}
    weekend = weekdays[5] + weekdays[6]
    out["weekend"] = {"prompts": weekend, "share": pct(weekend, total)}
    tops = {}
    if mine:
        day, n = max(days.items(), key=lambda kv: (kv[1], kv[0]))
        tops["day"] = {"date": day.isoformat(), "prompts": n}
        tops["month"] = {"month": max(months, key=months.get), "prompts": top_month}
        tops["hour"] = {"hour": max(hours, key=hours.get), "prompts": top_hour}
        tops["weekday"] = {"weekday": max(weekdays, key=weekdays.get), "prompts": max(weekdays.values())}
        longest = max(sessions.values(), key=len)
        tops["longest_chat"] = {"prompts": len(longest), "date": longest[0].ts.date().isoformat()}
        late = max(mine, key=lambda p: ((p.ts.hour - 5) % 24, p.ts.minute))
        tops["latest_prompt"] = {"time": late.ts.strftime("%H:%M"), "date": late.ts.date().isoformat()}
    out["top"] = tops
    words = [len(p.text.split()) for p in mine if p.text]
    if words:
        out["habits"] = dict(
            {k: sum(1 for p in mine if rx.search(p.text[:4000])) for k, rx in _HABITS.items()},
            questions=sum(1 for p in mine if "?" in p.text[:4000]),
            one_word_yes=sum(1 for p in mine if _SHORT_YES.match(p.text[:40])),
            median_words=sorted(words)[len(words) // 2],
            under_five_words=pct(sum(1 for w in words if w < 5), len(words)))
    by_source = collections.Counter(p.source for p in mine)
    out["sources"] = [{"name": s, "prompts": n, "share": pct(n, total)} for s, n in by_source.most_common()]
    by_project = collections.Counter(project_of(p) for p in mine)
    by_project.pop("none", None)
    out["projects"] = [
        dict({"rank": i, "prompts": n, "share": pct(n, total)}, **({"name": names.get(k, "")} if names else {}))
        for i, (k, n) in enumerate(by_project.most_common(10), 1)]
    per_day = collections.Counter(commit_days)
    out["commits"] = {
        "total": len(commit_days), "active_days": len(per_day), "longest_streak": streaks(per_day),
        "months": [{"month": m, "commits": sum(n for d, n in per_day.items() if d.month == m)} for m in range(1, 13)]}
    if per_day:
        day, n = max(per_day.items(), key=lambda kv: (kv[1], kv[0]))
        out["commits"]["top_day"] = {"date": day.isoformat(), "commits": n}
    return out


def material(prompts, titles, limit=120):
    """Masked titles and prompt openings from human chats, spread over the year."""
    chats = collections.OrderedDict()
    for p in prompts:
        if p.origin == HUMAN and not p.command:
            chats.setdefault((p.source, p.session), []).append(p)
    rows = []
    for key, items in chats.items():
        title = excerpt(titles.get(key, ""), 100)
        opening = next((e for e in (excerpt(p.text) for p in items[:5]) if len(e.split()) >= 3), "")
        if title or opening:
            rows.append({"month": items[0].ts.month, "prompts": len(items), "title": title, "excerpt": opening})
    if len(rows) > limit:   # a hundred "review this" chats must not crowd out the odd ones
        kept, seen = [], collections.Counter()
        for row in rows:
            look = " ".join(re.findall(r"[^\W\d_]+", (row["title"] or row["excerpt"]).lower())[:3])
            seen[look] += 1
            if seen[look] <= 3:
                kept.append(row)
        rows = kept
    if len(rows) > limit:
        step = len(rows) / float(limit)
        rows = [rows[int(i * step)] for i in range(limit)]
    return rows


def resolve_year(value, today=None):
    today = today or dt.date.today()
    return int(value) if value else (today.year - 1 if today.month == 1 else today.year)


__all__ = ["build", "material", "monthly", "resolve_year", "streaks", "mask"]
