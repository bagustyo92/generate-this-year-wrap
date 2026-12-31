"""Run: python3 -m unittest discover -s tests   (all data below is invented)"""
import contextlib
import datetime as dt
import io
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "generate-this-year-wrap")
sys.path.insert(0, os.path.join(SKILL, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "tests"))

import yearwrap  # noqa: E402
from yearwraplib import kit, masking, projects, readers, stats, wrap  # noqa: E402
from yearwraplib.model import AGENT, HUMAN, UNCLEAR, History, Prompt, parse_ts  # noqa: E402


def write(path, *rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        for row in rows:
            fh.write((row if isinstance(row, str) else json.dumps(row)) + "\n")


def ms(text):
    return int(parse_ts(text).timestamp() * 1000)


class Temp(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = os.path.realpath(self._tmp.name)

    def p(self, *parts):
        return os.path.join(self.dir, *parts)


def user(uuid, text, ts="2026-05-04T10:00:00Z", **extra):
    row = {"type": "user", "uuid": uuid, "timestamp": ts, "cwd": "/x/app", "entrypoint": "cli",
           "message": {"role": "user", "content": text}}
    row.update(extra)
    return row


class ClaudeReader(Temp):
    def read(self, hints=None):
        hist = History()
        readers.read_claude(hist, self.dir, hints or {})
        return readers.settle(hist)

    def origins(self, hist):
        return {p.uid: p.origin for p in hist.prompts}

    def test_only_user_prompts_are_read(self):
        write(self.p("projects", "a", "s1.jsonl"),
              user("u1", "bikin halaman resep"),
              {"type": "assistant", "uuid": "a1", "timestamp": "2026-05-04T10:00:01Z", "message": {"content": "AI REPLY"}},
              user("u2", [{"type": "tool_result", "content": "FILE BODY"}]),
              user("u3", "x", toolUseResult={"stdout": "OUT"}),
              user("u4", "meta", isMeta=True),
              user("u5", "summary", isCompactSummary=True),
              user("u6", [{"type": "text", "text": "tambah foto"}, {"type": "image"}]),
              {"type": "ai-title", "aiTitle": "Situs resep"},
              "not json \"user\"")
        hist = self.read()
        self.assertEqual([p.text for p in hist.prompts], ["bikin halaman resep", "tambah foto"])
        self.assertEqual(hist.titles[("claude", "s1")], "Situs resep")

    def test_human_agent_unclear(self):
        write(self.p("projects", "a", "s1.jsonl"),
              user("typed", "hai", promptSource="typed", entrypoint="other-app"),
              user("cli", "hai lagi"),
              user("print-mode", "run", entrypoint="sdk-cli"),
              user("task", "<task-notification>done</task-notification>"),
              user("system", "x", promptSource="system"),
              user("side", "x", isSidechain=True),
              user("worker", "You are a dispatched worker. Do it.", promptSource="typed"),
              user("launcher", "hmm", entrypoint="some-gui", promptSource="sdk"),
              user("hint-user", "hmm", entrypoint="some-gui", promptSource="sdk"),
              user("hint-agent", "hmm", entrypoint="some-gui", promptSource="sdk"))
        got = self.origins(self.read({"hint-user": HUMAN, "hint-agent": AGENT}))
        self.assertEqual(got, {
            "typed": HUMAN, "cli": HUMAN, "print-mode": AGENT, "task": AGENT, "system": AGENT, "side": AGENT,
            "worker": AGENT, "launcher": UNCLEAR, "hint-user": HUMAN, "hint-agent": AGENT})

    def test_repeated_boilerplate_with_only_a_launcher_label_is_unclear(self):
        boiler = "\nCheck every changed file and report the problems in a numbered list with a severity."
        for i in range(3):
            write(self.p("projects", "a", "s%d.jsonl" % i),
                  user("open%d" % i, "Totally different first line %s about things and stuff" % ("abc"[i] * 9) + boiler,
                       entrypoint="gui", promptSource="sdk"),
                  user("reply%d" % i, "oke lanjut", entrypoint="gui", promptSource="sdk"))
        hints = {"%s%d" % (k, i): HUMAN for k in ("open", "reply") for i in range(3)}
        got = self.origins(self.read(hints))
        self.assertTrue(all(got["open%d" % i] == UNCLEAR and got["reply%d" % i] == HUMAN for i in range(3)), got)

    def test_history_and_transcript_are_not_counted_twice(self):
        write(self.p("projects", "a", "s1.jsonl"),
              user("u1", "satu", entrypoint="gui"), user("u2", "dua", "2026-05-04T10:05:00Z"))
        write(self.p("history.jsonl"),
              {"display": "satu", "timestamp": ms("2026-05-04T10:00:01Z"), "sessionId": "s1", "project": "/x/app"},
              {"display": "dua", "timestamp": ms("2026-05-04T10:06:30Z"), "sessionId": "s1", "project": "/x/app"},
              {"display": "tiga", "timestamp": ms("2026-05-04T10:20:00Z"), "sessionId": "s1", "project": "/x/app"},
              {"display": "lama", "timestamp": ms("2026-01-04T10:20:00Z"), "sessionId": "gone", "project": "/x/app"})
        hist = self.read()
        self.assertEqual(sorted(p.text for p in hist.prompts), ["dua", "lama", "satu", "tiga"])
        self.assertTrue(all(p.origin == HUMAN for p in hist.prompts))   # typed history settles the unclear one

    def test_same_text_typed_twice_quickly_stays_two(self):
        write(self.p("history.jsonl"), *[
            {"display": "gas", "timestamp": ms("2026-05-04T10:00:0%dZ" % s), "sessionId": "s1", "project": "/x"} for s in (1, 3)])
        self.assertEqual(len(self.read().prompts), 2)

    def test_forked_session_and_stats_cache_are_not_added(self):
        write(self.p("projects", "a", "s1.jsonl"), user("u1", "satu"))
        write(self.p("projects", "a", "s2.jsonl"), user("u1", "satu"), user("u2", "dua"))
        write(self.p("stats-cache.json"), {"dailyActivity": [{"date": "2026-05-04", "messageCount": 99, "sessionCount": 9}]})
        hist = self.read()
        self.assertEqual(len(hist.prompts), 2)
        self.assertEqual(hist.unattributed["claude stats-cache"]["2026-05"]["sessions"], 9)
        self.assertEqual(stats.monthly(hist, 2026)["claude"]["2026-05"]["prompts_human"], 2)

    def test_subagents_and_ui_commands_are_separate(self):
        write(self.p("projects", "a", "s1.jsonl"),
              user("u1", "<command-name>/clear</command-name>"),
              user("u2", "<command-name>/resep</command-name><command-args>soto</command-args>"))
        write(self.p("projects", "a", "s1", "subagents", "agent-1.jsonl"), user("z", "go"))
        hist = self.read()
        row = stats.monthly(hist, 2026)["claude"]["2026-05"]
        self.assertEqual((row["prompts_human"], row["subagent_runs"]), (1, 1))

    def test_launcher_database(self):
        con = sqlite3.connect(self.p("orca.db"))
        con.execute("CREATE TABLE journal_submission_attempts (message_id TEXT, payload_json TEXT)")
        for mid, origin, kind in (("m1", "client", "user"), ("m2", "host", "agent"), ("m3", "host", None), ("m4", "client", None)):
            payload = {"origin": origin, "providerItemId": "claude:sess:" + mid + "-row"}
            if kind:
                payload["source"] = {"kind": kind}
            con.execute("INSERT INTO journal_submission_attempts VALUES (?,?)", (mid, json.dumps(payload)))
        con.commit()
        con.close()
        hints = readers.launcher_hints(self.p("orca.db"))
        self.assertEqual([hints["m%d-row" % i] for i in (1, 2, 3, 4)], [HUMAN, AGENT, AGENT, UNCLEAR])
        write(self.p("broken.db"), "not a database")
        self.assertEqual(readers.launcher_hints(self.p("broken.db")), {})


class CursorReader(Temp):
    def make(self):
        db = self.p("state.vscdb")
        con = sqlite3.connect(db)
        con.execute("CREATE TABLE cursorDiskKV (key TEXT UNIQUE, value BLOB)")

        def put(key, value):
            con.execute("INSERT INTO cursorDiskKV VALUES (?,?)", (key, json.dumps(value)))
        when = ms("2026-07-02T03:00:00Z")
        put("composerData:c1", {"composerId": "c1", "createdAt": when, "name": "Kebun", "trackedGitRepos": [{"repoPath": "/x/kebun"}],
                                "fullConversationHeadersOnly": [{"bubbleId": "b1", "type": 1}, {"bubbleId": "b2", "type": 2},
                                                                {"bubbleId": "b3", "type": 1}]})
        put("bubbleId:c1:b1", {"type": 1, "text": "siram tanaman", "createdAt": "2026-07-02T03:00:05.123Z"})
        put("bubbleId:c1:b2", {"type": 2, "text": "AI REPLY"})
        put("bubbleId:c1:b3", {"type": 1, "text": "<timestamp>", "isSimulatedMsg": True})
        put("composerData:c2", {"composerId": "c2", "createdAt": when, "subagentInfo": {"x": 1},
                                "fullConversationHeadersOnly": [{"bubbleId": "b9", "type": 1}]})
        put("composerData:c3", {"composerId": "c3", "createdAt": when, "fullConversationHeadersOnly": []})
        con.commit()
        con.close()
        return db

    def test_reads_chats_and_skips_duplicates(self):
        db = self.make()
        before = os.stat(db)
        for cid in ("c1", "cli-run"):
            write(self.p("projects", "w", "agent-transcripts", cid, cid + ".jsonl"), {"role": "user", "message": {}})
        hist = History()
        readers.read_cursor(hist, db, self.p("projects"))
        readers.settle(hist)
        self.assertEqual(sorted((p.session, p.origin) for p in hist.prompts),
                         [("c1", AGENT), ("c1", HUMAN), ("cli-run", UNCLEAR)])
        self.assertEqual(list(hist.agent_runs), [("cursor", "c2")])
        self.assertEqual(hist.notes["cursor"], {"empty_chats_skipped": 1, "transcripts_already_in_database": 1})
        self.assertNotIn("AI REPLY", "".join(p.text for p in hist.prompts))
        self.assertEqual((before.st_mtime_ns, before.st_size), (os.stat(db).st_mtime_ns, os.stat(db).st_size))
        self.assertEqual([n for n in os.listdir(self.dir) if n.startswith("state")], ["state.vscdb"])


class CopilotReader(Temp):
    def test_log_replay_and_dedupe(self):
        root = self.p("User")
        folder = os.path.join(root, "workspaceStorage", "w1")
        write(os.path.join(folder, "workspace.json"), {"folder": "file:///x/my%20app"})
        req = lambda i, **k: dict({"requestId": i, "timestamp": ms("2026-03-01T01:00:00Z"), "message": {"text": "tanya " + i}}, **k)  # noqa: E731
        write(os.path.join(folder, "chatSessions", "a.jsonl"),
              {"kind": 0, "v": {"sessionId": "a", "creationDate": 1, "requests": []}},
              {"kind": 2, "k": ["requests"], "v": [req("r1"), req("r2")]},
              {"kind": 2, "k": ["requests", 0, "response"], "v": [{"value": "AI REPLY"}]},
              {"kind": 2, "k": ["requests"], "i": 1, "v": [req("r3")]},
              {"kind": 1, "k": ["customTitle"], "v": "Judul"},
              {"kind": 2, "k": ["requests"], "v": [req("r4", isSystemInitiated=True), req("r5", confirmation="Continue")]})
        write(os.path.join(root, "globalStorage", "emptyWindowChatSessions", "b.json"),
              {"sessionId": "b", "requests": [req("r1"), req("r6")]})
        hist = History()
        readers.read_copilot(hist, [root])
        readers.settle(hist)
        self.assertEqual({p.uid: p.origin for p in hist.prompts}, {"r1": HUMAN, "r3": HUMAN, "r4": AGENT, "r6": HUMAN})
        self.assertEqual(hist.titles[("copilot", "a")], "Judul")
        self.assertEqual({p.path for p in hist.prompts if p.session == "a"}, {"/x/my app"})


class ImportReader(Temp):
    def test_import(self):
        row = {"ts": "2026-02-01T10:00:00Z", "session": "s", "source": "OtherTool", "text": "halo"}
        write(self.p("in.jsonl"), dict(row, origin="human"), dict(row, origin="human"), dict(row, text="siapa"))
        hist = History()
        readers.read_import(hist, self.p("in.jsonl"))
        self.assertEqual([p.origin for p in hist.prompts], [HUMAN, UNCLEAR])
        write(self.p("bad.jsonl"), {"text": "no time"})
        with self.assertRaises(SystemExit):
            readers.read_import(hist, self.p("bad.jsonl"))


class Masking(unittest.TestCase):
    # Built at run time so secret scanners do not flag this file.
    SECRETS = {
        "email": "rani.contoh@example.test", "phone": "+62 812-0000-1111", "local phone": "081200001111",
        "id card": "3174" + "0101" + "90000001", "tax id": "01.234.567.8-901.000", "card": "4111 1111 " + "1111 1111",
        "bank": "rekening 1230" + "004567", "github": "ghp_" + "a1B2" * 9, "aws": "AKIA" + "ABCD1234EFGH5678",
        "openai": "sk-" + "proj-abc123def456", "jwt": "eyJ" + "hbGciOi.eyJzdWIi.c2ln", "slack": "xoxb-" + "123-abc",
        "db": "postgres://admin:" + "hunter2@db.internal:5432/app", "dsn": "Server=db1;" + "User Id=sa;Password=x1",
        "assign": "password = " + "kucing", "spoken": "passwordnya " + "kucing123", "indonesian": "kata sandi adalah " + "kucing",
        "env": "MY_API_KEY=" + "abcd", "bearer": "Bearer " + "abcdefgh12345", "ip": "10.20.30.40", "url": "https://intra.example.test/x?t=1",
        "path": "/Users/" + "rani/secret/file.txt", "win": "C:\\Users\\" + "rani\\x", "hex": "9f86d081884c7d65" + "9a2feaa0c55ad015",
        "passport": "A" + "1234567", "handle": "@ranicontoh", "ssn": "123-45-" + "6789", "iban": "DE89 3704 0044 0532 0130 00",
        "pem": "-----BEGIN RSA PRIVATE KEY-----\nMIIabc\nxyz\n-----END RSA PRIVATE KEY-----",
    }

    def test_values_are_gone(self):
        for name, secret in self.SECRETS.items():
            with self.subTest(name):
                out = masking.mask("tolong cek %s ya" % secret)
                self.assertIn("[", out)
                for piece in re.findall(r"[\w@.]{4,}", secret):
                    if piece.lower() not in ("rekening", "password", "passwordnya", "kata", "sandi", "adalah", "my_api_key", "begin", "private"):
                        self.assertNotIn(piece, out)
                self.assertTrue(out.startswith("tolong cek") and masking.find_sensitive("x %s y" % secret))

    def test_ordinary_text_survives(self):
        for text in ("bikin 3 halaman dalam 45 menit", "kenapa tombolnya geser 12px di 2026?",
                     "ringkas buku ini dong", "internationalization itu apa"):
            self.assertEqual(masking.mask(text), text)

    def test_excerpt_drops_code_and_masks_before_cutting(self):
        out = masking.excerpt("Benerin ini dong\n```py\nSECRET_CODE = 1\n```\nconst a = 1;\n<file>ISI FILE</file>\nmakasih")
        self.assertEqual(out, "Benerin ini dong makasih")
        long = "kata " * 30 + "ghp_" + "a1B2" * 9
        self.assertNotIn("ghp_", masking.excerpt(long))
        self.assertLessEqual(len(masking.excerpt("kata " * 200)), masking.FREE_TEXT_LIMIT + 1)


def repo(path, email, remote=None, commits=()):
    os.makedirs(path)
    env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)
    run = lambda *a, **k: subprocess.run(["git", "-C", path] + list(a), check=True, stdout=subprocess.DEVNULL,  # noqa: E731
                                         stderr=subprocess.DEVNULL, env=dict(env, **k))
    run("init", "-q")
    run("config", "user.email", email)
    run("config", "user.name", "Tester")
    run("config", "commit.gpgsign", "false")
    if remote:
        run("remote", "add", "origin", remote)
    for n, (author, date) in enumerate(commits):
        run("commit", "-q", "--allow-empty", "-m", "c%d" % n, "--author", author, "--date", date, GIT_COMMITTER_DATE=date)
    return run


class Projects(Temp):
    def test_split_worktrees_and_commits(self):
        me, other = "Me <me@acme-corp.test>", "Budi Contoh <budi@acme-corp.test>"
        days = [(me, "2025-05-05T10:00:00+0000"), (me, "2026-05-04T10:00:00+0000"), (me, "2026-05-05T10:00:00+0000"),
                (other, "2026-05-05T11:00:00+0000")]
        run = repo(self.p("code", "acme-corp", "gajian"), "me@acme-corp.test", "git@github.com:Acme-Corp/gajian.git", days)
        run("worktree", "add", "-q", self.p("wt", "x"), "-b", "x")
        repo(self.p("code", "hobby", "kebun"), "me@acme-corp.test", "https://user:pw@github.com/me/kebun.git")
        os.makedirs(self.p("code", "lain"))
        r = projects.Resolver()
        main = r.resolve(self.p("code", "acme-corp", "gajian", "deleted", "sub"))
        self.assertEqual(main, "git:github.com/acme-corp/gajian")
        self.assertEqual(r.resolve(self.p("wt", "x")), main)
        gone = self.p("orca", "workspaces", "gajian", "old-task")
        r.resolve(gone)
        self.assertEqual(r.resolve(self.p("code", "hobby", "kebun")), "git:github.com/me/kebun")
        r.resolve(self.p("code", "lain"))
        self.assertEqual(r.resolve(os.path.expanduser("~")), "none")
        r.finish()
        self.assertEqual(r.resolve(gone), main)
        got = {os.path.basename(g["where"]): (g["proposed"], g["sure"]) for g in projects.group_projects(r.projects.values())}
        self.assertEqual(got, {"acme-corp": ("work", True), "hobby": ("personal", True), "code": ("personal", False)})
        repo_dir = r.projects[main].repo_dir
        self.assertEqual(sorted(projects.commits(repo_dir, 2026, []).values()), [dt.date(2026, 5, 4), dt.date(2026, 5, 5)])
        early = dt.datetime(2026, 5, 4, 12, tzinfo=dt.timezone.utc)
        self.assertEqual(len(projects.commits(repo_dir, 2026, [], early)), 1)   # --until
        self.assertEqual(projects.coworkers(repo_dir, 2026, []), {"Budi Contoh"})

    def test_remote_parsing(self):
        for url in ("git@github.com:Me/App.git", "https://tok:x@github.com/Me/App", "ssh://git@github.com:22/me/app.git"):
            self.assertEqual(projects.parse_remote(url), ("github.com", "me", "app"))
        self.assertEqual(projects.parse_remote("/srv/app.git"), ("", "", ""))


class Stats(unittest.TestCase):
    def test_build(self):
        at = lambda s: dt.datetime.fromisoformat(s).astimezone()  # noqa: E731
        rows = [Prompt("x", "a", at("2026-05-04T23:30:00"), HUMAN, "p", "makasih ya?"),
                Prompt("x", "a", at("2026-05-05T02:10:00"), HUMAN, "p", "gas"),
                Prompt("x", "a", at("2026-05-06T09:00:00"), HUMAN, "p", "/clear", command=True),
                Prompt("x", "b", at("2026-05-06T09:00:00"), AGENT, "p", "worker"),
                Prompt("x", "c", at("2026-05-06T09:00:00"), UNCLEAR, "p", "?")]
        data = stats.build(rows, ["sub"], [dt.date(2026, 5, 4)] * 2, 2026, lambda p: p.path)
        self.assertEqual((data["human"]["prompts"], data["human"]["chats"], data["human"]["active_days"]), (2, 1, 2))
        self.assertEqual(data["human"]["longest_streak"]["days"], 2)
        self.assertEqual((data["agents"], data["unclear"]["sessions"]), ({"sessions": 1, "subagent_runs": 1}, 1))
        self.assertEqual(data["top"]["latest_prompt"]["time"], "02:10")
        self.assertEqual((data["habits"]["thanks"], data["habits"]["one_word_yes"]), (1, 1))
        self.assertEqual((data["commits"]["total"], data["commits"]["active_days"]), (2, 1))
        self.assertNotIn("name", data["projects"][0])
        self.assertEqual(stats.build([], [], [], 2026, lambda p: "")["human"]["prompts"], 0)

    def test_year_default(self):
        self.assertEqual(stats.resolve_year(None, dt.date(2027, 1, 9)), 2026)
        self.assertEqual(stats.resolve_year(None, dt.date(2026, 12, 9)), 2026)
        self.assertEqual(stats.resolve_year(2024, dt.date(2026, 12, 9)), 2024)


STORY = "<style>.story{background:#123}</style>" + "".join(
    '<section class="story" data-title="t"><p>%s</p></section>' % s for s in
    ("{{human.prompts}} kali", "{{top.month.month|month}} 2026", "<b data-literal>24/7</b>"))


class Material(unittest.TestCase):
    def test_repeats_do_not_crowd_out_the_odd_chats(self):
        day = dt.datetime(2026, 3, 1, 9, tzinfo=dt.timezone.utc)
        rows = [Prompt("demo", "r%d" % n, day, "human", "", "please review this change number %d" % n) for n in range(300)]
        rows.insert(150, Prompt("demo", "odd", day, "human", "", "why does my ukulele sound like a mosquito"))
        found = [r["excerpt"] for r in stats.material(rows, {}, limit=50)]
        self.assertTrue(any("ukulele" in f for f in found))
        self.assertEqual(sum("review" in f for f in found), 3)


class Build(Temp):
    def run_cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = yearwrap.main(list(args))
        return code, out.getvalue()

    def build(self, stories, kind="personal", *extra):
        write(self.p("stories.html"), stories)
        write(self.p(kind, "stats.json"), {"kind": kind, "human": {"prompts": 1234}, "top": {"month": {"month": 5}}})
        write(self.p("never-mention.json"), {"names": ["acme-corp", "gajian-core", "api"], "people": ["Budi Contoh"], "extra": []})
        return self.run_cli("build", "--kind", kind, "--stories", self.p("stories.html"), "--out", self.dir,
                            "--year", "2026", "--lang", "id", *({"--lively": ("--mood", "playful"), "--calm": ("--mood", "elegant")}.get(next(iter(extra), ""), ("--plain",))),
                            *[x for x in extra if x not in ("--lively", "--calm")])

    def page(self, kind):
        with open(self.p("wrap-%s.html" % kind), encoding="utf-8") as fh:
            return fh.read()

    def test_personal_has_share_work_has_none(self):
        self.assertEqual(self.build(STORY)[0], 0)
        self.assertIn("navigator.share", self.page("personal"))
        self.assertIn("1.234 kali", self.page("personal"))
        self.assertIn("Mei 2026", self.page("personal"))
        self.assertEqual(self.build(STORY, "work")[0], 0)
        self.assertNotRegex(self.page("work").replace("shared", ""), r"(?i)yw-share|navigator\.share|toBlob|bagikan|share")
        for kind in ("work", "personal"):
            self.assertEqual(self.run_cli("check", "--kind", kind, "--out", self.dir, self.p("wrap-%s.html" % kind))[0], 0)
        self.assertEqual(self.run_cli("check", "--kind", "work", "--out", self.dir, self.p("wrap-personal.html"))[0], 1)

    def test_typed_numbers_and_unknown_stats_are_refused(self):
        code, text = self.build(STORY.replace("24/7", "ok").replace("</p>", " 99 kali</p>", 1))
        self.assertEqual(code, 1)
        self.assertIn("number typed by hand", text)
        self.assertFalse(os.path.exists(self.p("wrap-personal.html")))
        self.assertIn("not a number or name", self.build(STORY.replace("human.prompts", "human.vibes"))[1])

    def test_network_and_script_are_refused(self):
        for bad in ('<script>1</script>', '<img src="https://x.test/a.png">', '<a href="//x.test">x</a>', '<b onclick="x">x</b>',
                    '<i style="background:url(https://x.test/a)">x</i>', '<i style="width:50vw">x</i>'):
            with self.subTest(bad):
                self.assertEqual(self.build(STORY.replace("<p>", bad + "<p>", 1))[0], 1)

    def test_work_privacy_check(self):
        for leak in ("acme-corp", "Acme Corp", "gajian-core", "GajianCore", "Budi Contoh", "PAY-123", "insiden besar",
                     "rani@example.test", "https://x.test"):
            with self.subTest(leak):
                code, text = self.build(STORY.replace("kali", "<span data-literal>%s</span>" % leak, 1), "work")
                self.assertEqual(code, 1, text)
        code, text = self.build(STORY.replace("kali", "tema payroll dan api", 1), "work")
        self.assertEqual(code, 0, text)
        self.assertIn("REVIEW", text)

    def test_memory_mode_is_labelled_and_has_no_numbers(self):
        self.assertEqual(self.build(STORY, "personal", "--from-memory")[0], 1)
        plain = STORY.replace("{{human.prompts}}", "berkali").replace("{{top.month.month|month}}", "Mei")
        self.assertEqual(self.build(plain, "personal", "--from-memory")[0], 0)
        self.assertEqual(self.page("personal").count("Dari ingatan AI, bukan dari log</p>"), 3)


SCENE = ('<section class="story" data-title="t"><svg class="scene" viewBox="0 0 360 640"><g class="k-bob" data-mascot="{act}">'
         '{{{{kit:face mood=joy}}}}{{{{kit:pile n=human.prompts per=50 use="#bun" cell=20}}}}</g><g data-poke="{act} hop"><path d="M0 0H9"/></g></svg>'
         '<p>{{{{human.prompts}}}} kali</p></section>')
LIVELY = ('<style>.story{font-family:"Bagel Fat One"}</style><svg class="shared"><symbol id="bun"><circle r="9"/></symbol></svg>' +
          "".join(SCENE.format(act=a) for a in ("jatuh", "tidur", "nyanyi")) + '<section class="gallery" data-title="Rak"><p>x</p></section>')


class Lively(Build):
    def test_scene_passes_and_embeds_only_named_fonts(self):
        code, text = self.build(LIVELY, "personal", "--lively")
        self.assertEqual(code, 0, text)
        page = self.page("personal")
        self.assertEqual(page.count("@font-face"), 1)
        self.assertIn("Bagel Fat One", text)
        self.assertEqual(page.count('href="#bun"'), 3 * 25)   # 1234 prompts, one bun per 50
        self.assertNotIn("{{", page)

    def test_dull_wraps_are_refused(self):
        code, text = self.build(STORY, "personal", "--lively")
        self.assertEqual(code, 1)
        for reason in ("drawn pieces", "nothing moves", "character", "surprise", "system fonts", "gallery"):
            self.assertIn(reason, text)
        for old, new, reason in ((' data-mascot="nyanyi"', "", "missing from the last story"), ("nyanyi", "tidur", "same data-mascot"),
                                 ("kali", "kata " * 45, "words"), ('class="k-bob"', 'class="k-bob" transform="scale(2)"', "fight each other")):
            with self.subTest(reason):
                self.assertIn(reason, self.build(LIVELY.replace(old, new), "personal", "--lively")[1])

    def test_broken_references_and_typed_kit_numbers(self):
        for old, new, reason in (("#bun", "#roti", "does not exist"), ("human.prompts per", "human.vibes per", "no human.vibes"),
                                 ("mood=joy", "mood=meh", "choose from"), ("mood=joy", "moood=joy", "does not know"),
                                 ("per=50", "", "Set per="), ("<p>x</p>", "<p>{{kit:letters text=\"99 kali\"}}</p>", "kit text")):
            with self.subTest(reason):
                self.assertIn(reason, self.build(LIVELY.replace(old, new), "personal", "--lively")[1])
        lost = LIVELY.replace('<svg class="shared">', "<!--").replace("</symbol></svg>", "</symbol>-->", 1)
        self.assertEqual(self.build(lost.replace("<p>{{human", '<svg><g id="bun"/></svg><p>{{human', 1), "personal", "--lively")[0], 1)

    def test_broken_paths_are_reported(self):
        self.assertIn("broken path", self.build(LIVELY.replace("M0 0H9", "M0 0Q1 2 3 4 5 6"), "personal", "--lively")[1])
        for good in ("M0 0H9V-3.5L1-2.5.5-1Z", "M1 2a5 5 0 0110 0T3 4", "M0,0 C1,1 2,2 3,3 4,4 5,5 6,6z", "m1e-3 2l3 4 5 6"):
            self.assertIsNone(wrap.bad_path(good), good)

    def test_repeated_source_flags_add_up(self):
        for order in (("nope", "copilot"), ("copilot", "nope")):
            with self.assertRaisesRegex(SystemExit, "nope"):
                self.run_cli("scan", "--source", order[0], "--source", order[1], "--year", "2026", "--out", self.dir)

    def test_names_spelled_letter_by_letter_are_still_caught(self):
        leak = LIVELY.replace("<p>x</p>", '<p>{{kit:letters text="acme-corp"}}</p>')
        code, text = self.build(leak, "work", "--lively")
        self.assertEqual(code, 1)
        self.assertIn("work name", text)

    def test_every_generator_draws_the_same_thing_twice(self):
        with open(os.path.join(SKILL, "assets", "kit", "sampler.html"), encoding="utf-8") as fh:
            raw = fh.read()
        fake = {"human": {"active_days": 40, "prompts": 1284}, "months": [{"prompts": n} for n in range(12)], "hours": [{"prompts": n} for n in range(24)]}
        one, wrong = kit.expand(raw, fake, "en", wrap.show)
        self.assertEqual((wrong, one), ([], kit.expand(raw, fake, "en", wrap.show)[0]))
        self.assertEqual(set(kit.GENERATORS) - set(re.findall(r"\{\{kit:([a-z]+)", raw)), set())

    def test_each_can_show_part_of_a_list(self):
        data = {"hours": [{"prompts": n} for n in range(24)]}
        out, wrong = kit.expand('{{kit:each data=hours.prompts use="#a" x=0 w=100 from=8 to=11}}', data, "en", wrap.show)
        self.assertEqual((wrong, out.count("<use"), "translate(12.5 480)" in out), ([], 4, True), out)
        self.assertTrue(kit.expand('{{kit:each data=hours.prompts use="#a" from=8 to=30}}', data, "en", wrap.show)[1])

    def test_fonts_have_licences(self):
        for name, _weight, _note in kit.FONTS.values():
            with open(os.path.join(kit.FONT_DIR, name + ".OFL.txt"), encoding="utf-8") as fh:
                text = fh.read()
            self.assertIn("SIL OPEN FONT LICENSE", text.upper())
            self.assertNotRegex(text.split("-----")[0], r"(?i)with reserved font name")


QUIET = ('<section class="story" data-title="t"><svg class="scene" viewBox="0 0 360 640"><g class="k-tide">'
         '{{kit:strata data=months.prompts n=12 stroke=#1c5d63}}</g></svg><p>{{human.prompts}} kali</p></section>')
CALM = ('<style>:root{--yw-room:#8fc7bd}.story{font-family:"Jost";background:#bfe3dc}</style>' + QUIET.replace("<p>", '<p data-poke="air tenang">', 1) + QUIET * 6 +
        '<section class="gallery" data-title="Rak"><p>x</p></section>')


class Calm(Build):
    def make(self, stories, *extra):
        write(self.p("stories.html"), stories)
        write(self.p("personal", "stats.json"), {"kind": "personal", "human": {"prompts": 240}, "months": [{"prompts": 3 * n} for n in range(12)]})
        return self.run_cli("build", "--kind", "personal", "--stories", self.p("stories.html"), "--out", self.dir, "--year", "2026", *extra)

    def test_elegant_is_the_default_and_keeps_the_engine_quiet(self):
        code, text = self.make(CALM)
        self.assertEqual(code, 0, text)
        self.assertIn("Mood: elegant", text)
        self.assertIn("yw-calm", self.page("personal"))
        self.assertEqual(self.run_cli("build", "--kind", "personal", "--stories", self.p("stories.html"), "--out", self.dir,
                                      "--year", "2026", "--mood", "playful")[0], 1)

    def test_loud_cluttered_and_empty_are_refused(self):
        for old, new, reason in (
                (QUIET, "", "elegant mood has 7"), ("<p>", "<p>{{kit:face mood=joy}}", "kit:face"), ("k-tide", "k-jelly", "too lively"),
                ("</style>", ".a{animation:x 1s infinite}</style>", "restless"), ("n=12", "n=1", "hardly a drawing"), (" kali", " kata" * 31, "words"),
                (' kali</p>', " kali!!</p>", "exclamation"), (' data-poke="air tenang"', "", "exactly one data-poke"), ('"Jost"', '"Bungee"', "Bungee belongs"),
                ('"Jost"', '"Jost","Syne","Gloock"', "font families"), (":root{", ":root{--yw-tilt:3deg;", "stay straight"),
                ("</style>", ".a{color:#f00;fill:#0f0;stroke:#00f;background:#ff0;border-color:#f0f}</style>", "colour families"),
                ("k-tide", "", "nothing moves"), ('class="gallery"', 'class="story"', "gallery")):
            with self.subTest(reason):
                self.assertIn(reason, self.make(CALM.replace(old, new))[1])

    def test_detail_inside_symbols_counts_as_drawing(self):
        wing = '<svg class="shared"><symbol id="w"><path d="M0 0%s"/></symbol></svg>' % ("L1 2" * 40)
        few = CALM.replace("{{kit:strata data=months.prompts n=12 stroke=#1c5d63}}", '{{kit:ring data=months.prompts use="#w"}}').replace("</style>", "</style>" + wing)
        code, text = self.make(few)
        self.assertEqual(code, 0, text)

    def test_clock_times_follow_the_language(self):
        self.assertEqual([wrap.show(v, "hour", k) for v, k in ((9, "id"), ("03:23", "id"), ("03:23", "en"))], ["09.00", "03.23", "03:23"])

    def test_colour_families(self):
        for source, count in (("#777 #888 #0a0a0a", 0), ("#1c5d63 #8fc7bd #bfe3dc", 1), ("#1c5d63 #8fc7bd #f2553d", 2), ("#f00 #f05 #f50", 1)):
            self.assertEqual(wrap.hues(source), count, source)

    def test_ordered_fields_draw_every_copy(self):
        for shape in ("spiral", "grid", "ring", "arc"):
            out, wrong = kit.expand('{{kit:field n=n use="#a" last="#b" shape=%s}}' % shape, {"n": 97}, "en", wrap.show)
            self.assertEqual((wrong, out.count('href="#a"'), out.count('href="#b"')), ([], 96, 1), shape)

    def test_spark_deals_by_mood(self):
        for mood, word, other in (("elegant", "Subject", "Hero"), ("playful", "Hero", "Subject")):
            text = self.run_cli("spark", "--kind", "personal", "--mood", mood, "--out", self.dir, "--seed", "1")[1]
            self.assertIn(word, text)
            self.assertNotIn(other + " ", text)


class Bundle(unittest.TestCase):
    def test_web_prompt_matches_engine(self):
        import make_web_prompt
        with open(make_web_prompt.TARGET, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), make_web_prompt.render(), "run: python3 tests/make_web_prompt.py")

    def test_skill_header(self):
        with open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8") as fh:
            head = fh.read().split("---")[1]
        self.assertEqual(re.search(r"name: (.+)", head).group(1), os.path.basename(SKILL))
        description = re.search(r"description: (.+)", head).group(1)
        self.assertLessEqual(len(description), 1024)
        self.assertNotIn(": ", description)   # would break YAML parsers


class EndToEnd(Temp):
    def test_scan_stats(self):
        """Whole path on invented history: split, spheres, masking, numbers-only."""
        home = self.p("home")
        repo(os.path.join(home, "code", "acme-corp", "gajian"), "me@acme-corp.test", None,
             [("Me <me@acme-corp.test>", "2026-05-04T10:00:00+0000")])
        work, fun = os.path.join(home, "code", "acme-corp", "gajian"), os.path.join(home, "code", "hobby", "kebun")
        write(os.path.join(home, ".claude", "history.jsonl"),
              *[{"display": t, "timestamp": ms("2026-05-0%dT03:00:00Z" % d), "sessionId": s, "project": p}
                for d, s, p, t in ((4, "w", work, "rapikan slip gaji, email ke rani@example.test"),
                                   (5, "f", fun, "bikin jadwal siram tanaman"), (6, "n", home, "ide kado ulang tahun"))])
        env = dict(os.environ, HOME=home, USERPROFILE=home, GIT_CONFIG_GLOBAL=os.devnull, XDG_CONFIG_HOME=self.p("cfg"))
        env.pop("CLAUDE_CONFIG_DIR", None)

        def cli(*args):
            return subprocess.run([sys.executable, os.path.join(SKILL, "scripts", "yearwrap.py")] + list(args) +
                                  ["--year", "2026", "--source", "claude", "--out", self.p("out")],
                                  env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        done = cli("scan")
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertNotIn("slip gaji", done.stdout)
        self.assertNotEqual(cli("stats").returncode, 0)   # the user has to confirm the split
        done = cli("stats", "--accept-proposal")
        self.assertEqual(done.returncode, 0, done.stdout)

        def read(*parts):
            with open(self.p("out", *parts), encoding="utf-8") as fh:
                return json.load(fh)
        self.assertEqual((read("work", "stats.json")["human"]["prompts"], read("personal", "stats.json")["human"]["prompts"]), (1, 2))
        self.assertEqual((read("work", "stats.json")["commits"]["total"], read("personal", "stats.json")["commits"]["total"]), (1, 0))
        self.assertNotIn("gajian", json.dumps(read("work", "stats.json")))
        self.assertIn("[email]", json.dumps(read("work", "material.json")))
        self.assertNotIn("slip gaji", json.dumps(read("personal", "material.json")))
        self.assertIn("gajian", read("never-mention.json")["names"])
        self.assertEqual(cli("stats", "--work", "none", "--numbers-only").returncode, 0)
        self.assertEqual(read("personal", "stats.json")["human"]["prompts"], 3)
        self.assertFalse(os.path.exists(self.p("out", "work", "material.json")))


if __name__ == "__main__":
    os.environ.setdefault("TZ", "UTC")
    if hasattr(time, "tzset"):
        time.tzset()
    unittest.main()
