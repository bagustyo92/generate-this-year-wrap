#!/usr/bin/env python3
"""Year wrap toolbox: scan -> stats -> spark -> build -> look -> check. Standard library only, offline, read-only on history."""
import argparse
import datetime as dt
import json
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from yearwraplib import projects as pj          # noqa: E402
from yearwraplib import look, readers, spark, stats, wrap    # noqa: E402
from yearwraplib.model import History, parse_ts  # noqa: E402


def out_dir(args):
    base = args.out or os.path.join(os.path.expanduser("~"), "year-wrap", str(args.year))
    base = os.path.abspath(os.path.expanduser(base))
    os.makedirs(base, mode=0o700, exist_ok=True)
    if pj.git(base, "rev-parse", "--is-inside-work-tree").strip() == "true":
        print("WARNING: the output folder is inside a git repo. Do not commit it.", file=sys.stderr)
    return base


def save(path, data):
    os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    if os.name != "nt":
        os.chmod(path, 0o600)


def load(path, hint):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except OSError:
        sys.exit("Missing %s. %s" % (path, hint))
    except ValueError:
        sys.exit("%s is not valid JSON" % path)


def read_history(args):
    hist = History()
    wanted = [s.strip().lower() for s in ",".join(args.source or []).split(",") if s.strip()]
    if "all" in wanted:
        wanted = readers.available()
    if not wanted and not args.imports:
        sys.exit("Say which history to read: --source claude|cursor|copilot|all, or --import FILE.\n"
                 "Found on this machine: %s" % (", ".join(readers.available()) or "none"))
    for name in wanted:
        if name not in readers.READERS:
            sys.exit("No built-in reader for %r. See references/other-tools.md and use --import." % name)
    for part in readers.read_many(list(dict.fromkeys(wanted))):
        hist.merge(part)
    for path in args.imports or []:
        readers.read_import(hist, os.path.expanduser(path))
    end = cutoff(args)
    if end:
        hist.prompts = [p for p in hist.prompts if p.ts <= end]
        hist.agent_runs = {k: v for k, v in hist.agent_runs.items() if v[0] <= end}
    return readers.settle(hist), wanted


def cutoff(args):
    """--until as a moment, else None."""
    if not getattr(args, "until", None):
        return None
    end = parse_ts(args.until)
    if not end:
        sys.exit("--until needs a date or time such as 2026-12-30 or 2026-12-30T18:00")
    return end + dt.timedelta(days=1, seconds=-1) if len(args.until.strip()) == 10 else end


def global_email():
    return pj.git(os.path.expanduser("~"), "config", "--global", "user.email").strip()


def resolve_all(hist, args):
    resolver = pj.Resolver()
    for p in hist.prompts:
        if p.ts.year == args.year:
            resolver.resolve(p.path)
    for ts, path in hist.agent_runs.values():
        if ts.year == args.year:
            resolver.resolve(path)
    for root in args.repo_root or []:
        for repo in pj.find_repos(root):
            resolver.resolve(repo)
    resolver.finish()
    return resolver


def cmd_scan(args):
    hist, wanted = read_history(args)
    resolver = resolve_all(hist, args)
    base = out_dir(args)
    counts = {}
    for p in hist.prompts:
        if p.ts.year == args.year and p.origin == "human" and not p.command:
            key = resolver.resolve(p.path)
            counts[key] = counts.get(key, 0) + 1
    groups = pj.group_projects(resolver.projects.values(), global_email())
    for g in groups:
        g["human_prompts"] = sum(counts.get(k, 0) for k in g["projects"])
        g["names"] = sorted(resolver.projects[k].name for k in g["projects"])
    coverage = stats.monthly(hist, args.year)
    save(os.path.join(base, "projects.json"), {"year": args.year, "groups": groups})
    save(os.path.join(base, "coverage.json"), {
        "year": args.year, "months": coverage, "notes": hist.notes, "unattributed": hist.unattributed})

    print("Year %d, output folder %s" % (args.year, base))
    cols = ["prompts_human", "chats_human", "sessions_agent", "subagent_runs", "sessions_unclear"]
    for source, months in coverage.items():
        print("\n[%s]%s" % (source, "" if source in readers.READERS else " (imported)"))
        print("  %-8s %14s %12s %15s %14s %17s" % tuple(["month"] + cols))
        for month, row in months.items():
            print("  %-8s %14d %12d %15d %14d %17d" % tuple([month] + [row.get(c, 0) for c in cols]))
        for note, n in sorted(hist.notes.get(source, {}).items()):
            print("  note: %s = %d (all years)" % (note, n))
    for name, months in hist.unattributed.items():
        print("\n[%s] overlaps the above and mixes people with agents, so it is NOT added:" % name)
        for month, row in sorted(months.items()):
            if month.startswith(str(args.year)):
                print("  %s  days %d, sessions %d" % (month, row["days"], row["sessions"]))
    others = [s for s in readers.available() if s not in wanted]
    if others:
        print("\nAlso found on this machine, not read: %s" % ", ".join(others))
    if not coverage:
        print("\nNo prompts found for %d." % args.year)
    print("\nProposed split (confirm with the user, anything unclear is personal):")
    for g in sorted(groups, key=lambda g: (g["proposed"], -g["human_prompts"])):
        names = ", ".join(g["names"][:6]) + (" +%d more" % (len(g["names"]) - 6) if len(g["names"]) > 6 else "")
        print("  %-4s %-8s%s %5d prompts  %s  [%s]  %s  (%s)" % (
            g["id"], g["proposed"], " " if g["sure"] else "?", g["human_prompts"], g["where"],
            g["remote"] or "no remote", names, g["why"]))
    if counts.get("none"):
        print("  -    personal  %5d prompts  outside any project folder" % counts["none"])


def split_from(args, base):
    """{project key: sphere}. Groups the user did not call work stay personal."""
    saved = load(os.path.join(base, "projects.json"), "Run scan first.")
    if saved.get("year") != args.year:
        sys.exit("projects.json is for %s. Run scan again." % saved.get("year"))
    groups = {g["id"].lower(): g for g in saved["groups"]}
    sphere = {}
    if args.accept_proposal:
        chosen = [g["id"].lower() for g in groups.values() if g["proposed"] == pj.WORK]
    else:
        chosen = [x.strip().lower() for x in args.work.split(",") if x.strip() and x.strip().lower() != "none"]
    work_projects = set()
    for item in chosen:
        if item in groups:
            work_projects.update(groups[item]["projects"])
            continue
        hits = [k for g in groups.values() for k in g["projects"] if k.lower().rsplit("/", 1)[-1] == item]
        if not hits:
            sys.exit("Unknown group or project: %s" % item)
        work_projects.update(hits)
    for item in [x.strip().lower() for x in (args.personal or "").split(",") if x.strip()]:
        hits = {k for k in work_projects if k.lower().rsplit("/", 1)[-1] == item}
        if item in groups:
            hits |= set(groups[item]["projects"])
        if not hits:
            sys.exit("Not a work project or group: %s" % item)
        work_projects -= hits
    for g in groups.values():
        for k in g["projects"]:
            sphere[k] = pj.WORK if k in work_projects else pj.PERSONAL
    return sphere


def cmd_stats(args):
    base = out_dir(args)
    if not args.accept_proposal and args.work is None:
        sys.exit("Pass the split the user confirmed: --work G1,G3 (or --work none), or --accept-proposal.")
    sphere = split_from(args, base)
    hist, _ = read_history(args)
    resolver = resolve_all(hist, args)
    project_of = lambda p: resolver.resolve(p.path)   # noqa: E731
    side_of = lambda key: sphere.get(key, pj.PERSONAL)   # noqa: E731
    emails = set(args.author or [])
    global_mail = global_email()
    if global_mail:
        emails.add(global_mail)
    # A commit that sits in clones on both sides belongs to work, so it cannot reach the shareable file.
    done = {pj.WORK: {}, pj.PERSONAL: {}}
    for key, project in resolver.projects.items():
        if project.repo_dir:
            done[side_of(key)].update(pj.commits(project.repo_dir, args.year, emails, cutoff(args)))
    for ident in set(done[pj.WORK]) & set(done[pj.PERSONAL]):
        del done[pj.PERSONAL][ident]

    deny = {"names": set(), "people": set(), "extra": sorted(set(args.never_mention or []))}
    for key, project in resolver.projects.items():
        if side_of(key) == pj.WORK:
            deny["names"] |= {project.name, os.path.basename(project.path)} | pj.folder_words(project)
            deny["names"] |= {part for part in project.remote[1].split("/") if part}
            host = project.remote[0].split(".")
            if len(host) > 1 and host[-2] not in ("github", "gitlab", "bitbucket", "azure", "codeberg", "com", "co"):
                deny["names"].add(host[-2])
            if project.repo_dir:
                deny["people"] |= pj.coworkers(project.repo_dir, args.year, emails)
    for mail in emails:
        company = pj._domain(mail).split(".")[0]
        if company:
            deny["names"].add(company)
    save(os.path.join(base, "never-mention.json"), {k: sorted(x for x in v if x) for k, v in deny.items()})

    if any(p.repo_dir for p in resolver.projects.values()) and not (done[pj.WORK] or done[pj.PERSONAL]):
        print("NOTE     git repos found, but no commit by %s. Ask the user which email they commit with and add --author EMAIL,\n"
              "         or leave the commit story out." % (" or ".join(sorted(emails)) or "a known email (git has no user.email here)"))
    for side in (pj.WORK, pj.PERSONAL):
        rows = [p for p in hist.prompts if p.ts.year == args.year and side_of(project_of(p)) == side]
        runs = [k for k, (ts, path) in hist.agent_runs.items()
                if ts.year == args.year and side_of(resolver.resolve(path)) == side]
        names = {k: p.name for k, p in resolver.projects.items()} if side == pj.PERSONAL else None
        data = stats.build(rows, runs, list(done[side].values()), args.year, project_of, names)
        data["kind"] = side
        save(os.path.join(base, side, "stats.json"), data)
        notes = os.path.join(base, side, "material.json")
        if args.numbers_only:
            if os.path.exists(notes):
                os.remove(notes)
        else:
            save(notes, stats.material(rows, hist.titles))
        print("%-8s human prompts %d, chats %d, active days %d | agent sessions %d, subagent runs %d | "
              "unclear sessions %d | commits %d" % (
                  side, data["human"]["prompts"], data["human"]["chats"], data["human"]["active_days"],
                  data["agents"]["sessions"], data["agents"]["subagent_runs"], data["unclear"]["sessions"],
                  data["commits"]["total"]))
    print("Written to %s/{work,personal}/%s" % (
        base, "stats.json" if args.numbers_only else "stats.json and material.json (masked, can still miss things)"))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p):
        p.add_argument("--year", type=int, help="default: this year, or last year when run in January")
        p.add_argument("--out", help="output folder, default ~/year-wrap/<year>")

    for name, fn, text in (("scan", cmd_scan, "count history and propose the work/personal split"),
                           ("stats", cmd_stats, "write the numbers for both wraps")):
        p = sub.add_parser(name, help=text)
        common(p)
        p.add_argument("--until", metavar="WHEN", help="ignore everything after this moment, to repeat earlier numbers exactly")
        p.add_argument("--source", action="append", help="claude, cursor, copilot (comma separated) or all")
        p.add_argument("--import", dest="imports", action="append", metavar="FILE", help="normalized JSONL")
        p.add_argument("--repo-root", action="append", metavar="DIR", help="also count commits in repos below DIR")
        p.set_defaults(run=fn)
        if name == "stats":
            p.add_argument("--work", help="confirmed work groups or project names, comma separated, or none")
            p.add_argument("--personal", help="exceptions: projects inside those groups that are personal")
            p.add_argument("--accept-proposal", action="store_true", help="the user agreed with the scan proposal")
            p.add_argument("--numbers-only", action="store_true", help="no titles and no prompt excerpts")
            p.add_argument("--author", action="append", metavar="EMAIL", help="another git email of the user")
            p.add_argument("--never-mention", action="append", metavar="NAME", help="name to block in the work wrap")

    p = sub.add_parser("build", help="turn stories.html into one self-contained wrap")
    common(p)
    p.add_argument("--kind", choices=[pj.WORK, pj.PERSONAL], required=True)
    p.add_argument("--stories", required=True, help="your story markup and CSS")
    p.add_argument("--stats", help="default <out>/<kind>/stats.json")
    p.add_argument("--from-memory", action="store_true", help="no history: no numbers, labelled as AI memory")
    p.add_argument("--lang", default="en", help="language of the wrap, e.g. en or id")
    p.add_argument("--title", default="")
    p.add_argument("--labels", help="JSON file that overrides button labels for other languages")
    p.add_argument("--plain", action="store_true", help="skip the rules of the mood, only when the user asked for a plain wrap")
    p.add_argument("--mood", choices=spark.MOODS, default=spark.MOODS[0], help="elegant (default): calm and precise. playful: loud and cartoonish")
    p.set_defaults(run=wrap.cmd_build)

    p = sub.add_parser("spark", help="deal random creative cards for the concept step")
    common(p)
    p.add_argument("--kind", choices=[pj.WORK, pj.PERSONAL], required=True)
    p.add_argument("--seed", help="repeat an earlier deal")
    p.add_argument("--mood", choices=spark.MOODS, default=spark.MOODS[0])
    p.set_defaults(run=spark.cmd_spark)

    p = sub.add_parser("kit", help="save pictures of every font, face, shape, pattern and material in the kit")
    common(p)
    p.add_argument("--mood", choices=spark.MOODS, help="only what this mood may use")
    p.set_defaults(run=look.cmd_kit)

    p = sub.add_parser("look", help="save contact sheets of a finished wrap and measure its layout")
    common(p)
    p.add_argument("--motion", action="store_true", help="also show every story just after it opens (a quarter second, elegant one second)")
    p.add_argument("--poked", action="store_true", help="also show every story after its surprises were tapped once")
    p.add_argument("file")
    p.set_defaults(run=look.cmd_look)

    p = sub.add_parser("check", help="privacy and offline check of a finished wrap")
    common(p)
    p.add_argument("--kind", choices=[pj.WORK, pj.PERSONAL], required=True)
    p.add_argument("file")
    p.set_defaults(run=wrap.cmd_check)

    args = parser.parse_args(argv)
    args.year = stats.resolve_year(args.year)
    if args.command in ("build", "check", "spark", "look", "kit"):
        args.base = os.path.abspath(os.path.expanduser(
            args.out or os.path.join("~", "year-wrap", str(args.year))))
    return args.run(args) or 0


if __name__ == "__main__":
    sys.exit(main())
