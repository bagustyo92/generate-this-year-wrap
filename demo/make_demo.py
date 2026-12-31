"""Rebuild the demo from invented data: python3 demo/make_demo.py   (no real history is read)"""
import datetime as dt
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "..", "skills", "generate-this-year-wrap", "scripts", "yearwrap.py")
YEAR = 2026
WORK = ["rapikan format slip gaji di laporan payroll", "kenapa total laporan bulanan beda sama ringkasan",
        "bikin form pengajuan cuti yang lebih pendek", "tolong tulis tes buat hitungan lembur"]
FUN = ["bikin jadwal siram tanaman buat balkon", "tolong hitung takaran pupuk tomat", "kenapa daun cabai keriting",
       "bikin halaman resep sambal", "makasih, lanjut ke halaman galeri", "rapiin tampilan kalender tanam"]


def main():
    rnd = random.Random(7)
    home = os.path.realpath(tempfile.mkdtemp(prefix="yearwrap-demo-"))
    env = dict(os.environ, HOME=home, USERPROFILE=home, XDG_CONFIG_HOME=os.path.join(home, "cfg"), TZ="Asia/Jakarta",
               GIT_CONFIG_GLOBAL=os.path.join(home, "gitconfig"), GIT_CONFIG_SYSTEM=os.devnull)
    with open(env["GIT_CONFIG_GLOBAL"], "w") as fh:
        fh.write("[user]\n\tname = Demo\n\temail = demo@example.test\n[commit]\n\tgpgsign = false\n[init]\n\tdefaultBranch = main\n")
    folders = {"kerja": os.path.join(home, "kerja", "contoh-app"), "kebun": os.path.join(home, "hobby", "kebun-balkon"),
               "resep": os.path.join(home, "hobby", "resep-sambal"), "kado": os.path.join(home, "hobby", "ide-kado")}
    try:
        for path in folders.values():
            os.makedirs(path)
            subprocess.run(["git", "init", "-q", path], env=env, check=True)
        rows, commits = [], {k: [] for k in folders}
        weight = [3, 4, 6, 9, 14, 8, 5, 7, 11, 16, 12, 6]
        day = dt.date(YEAR, 1, 1)
        while day.year == YEAR:
            for name, share, hours, texts in (("kerja", .5, (9, 10, 11, 14, 15, 16), WORK), ("kebun", .3, (19, 20, 21, 22, 23, 0), FUN),
                                              ("resep", .14, (20, 21, 22), FUN), ("kado", .05, (12, 21), FUN)):
                if name == "kerja" and day.weekday() > 4 or rnd.random() > share * weight[day.month - 1] / 9:
                    continue
                chat = "%s-%s" % (name, day)
                start = dt.datetime.combine(day, dt.time(rnd.choice(hours), rnd.randrange(60)))
                for n in range(rnd.randint(2, 11)):
                    when = start + dt.timedelta(minutes=4 * n)
                    text = rnd.choice(texts) if n == 0 or rnd.random() < .6 else rnd.choice(["gas", "oke", "lanjut", "yes"])
                    rows.append({"ts": when.isoformat() + "+07:00", "session": chat, "source": "demo", "origin": "human",
                                 "project": folders[name], "title": texts[0], "text": text})
                for n in range(rnd.randint(0, 3)):
                    commits[name].append(start + dt.timedelta(minutes=9 * n + 5))
                if rnd.random() < .35:
                    rows.append({"ts": start.isoformat() + "+07:00", "session": chat + "-agent", "source": "demo",
                                 "origin": "agent", "project": folders[name], "text": "worker"})
            day += dt.timedelta(days=1)
        for name, times in commits.items():
            stream = []
            for n, when in enumerate(sorted(t for t in times if t.year == YEAR), 1):
                stamp = "%d +0700" % (when - dt.timedelta(hours=7)).replace(tzinfo=dt.timezone.utc).timestamp()
                who = "Demo <demo@example.test> " + stamp
                stream.append("commit refs/heads/main\nauthor %s\ncommitter %s\ndata %d\nstep %d\n" % (who, who, len("step %d" % n), n))
            subprocess.run(["git", "-C", folders[name], "fast-import", "--quiet"], input="\n".join(stream).encode(), env=env, check=True)
        history = os.path.join(home, "history.jsonl")
        with open(history, "w", encoding="utf-8") as fh:
            fh.writelines(json.dumps(r) + "\n" for r in rows)
        out = os.path.join(home, "out")

        def tool(*args):
            subprocess.run([sys.executable, TOOL] + list(args) + ["--year", str(YEAR), "--out", out], env=env, check=True)
        tool("scan", "--import", history)
        tool("stats", "--import", history, "--accept-proposal")
        for kind, title in (("personal", "Panen 2026"), ("work", "Jalur kerja 2026")):
            tool("build", "--kind", kind, "--stories", os.path.join(HERE, "stories-%s.html" % kind), "--lang", "id", "--title", title)
            shutil.copyfile(os.path.join(out, "wrap-%s.html" % kind), os.path.join(HERE, "wrap-%s.html" % kind))
        if "--show" in sys.argv:
            for kind in ("personal", "work"):
                with open(os.path.join(out, kind, "stats.json"), encoding="utf-8") as fh:
                    data = json.load(fh)
                print(json.dumps({k: data[k] for k in ("human", "top", "habits", "agents", "projects", "weekend", "parts_of_day")}, indent=1))
                print("commits", data["commits"]["total"], [m["share_of_top"] for m in data["months"]])
    finally:
        shutil.rmtree(home)


if __name__ == "__main__":
    main()
