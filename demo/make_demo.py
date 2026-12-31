"""Demo wraps from invented people. No real history is read.

  python3 demo/make_demo.py [PERSON]             rebuild the committed demos from demo/<person>/stories-*.html
  python3 demo/make_demo.py prepare PERSON DIR   write that person's invented history into DIR and stop
"""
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
SHORT = ["gas", "oke", "lanjut", "yes"]
PEOPLE = {
    "sari": {
        "seed": 11, "weight": [2, 3, 9, 14, 6, 4, 3, 8, 12, 7, 5, 16], "lang": "id", "agents": .3,
        "folders": {   # name: (area, share, hours, texts)
            "klinik-jadwal": ("kerja", .55, (8, 9, 10, 13, 14, 15), [
                "jadwal dokter bentrok lagi, tolong rapiin aturannya", "bikin pengingat janji temu yang nadanya nggak galak",
                "laporan bulanan kok kolomnya geser", "tolong tulis tes buat antrean pasien", "ringkas catatan rapat jadi lima poin",
                "kenapa tombol simpan harus diklik dua kali"]),
            "ukulele-tuner": ("hobby", .3, (20, 21, 22, 23), [
                "bikin tuner ukulele yang bisa dipakai pas berisik", "kenapa senar A selalu dibilang fals padahal udah pas",
                "tambahin mode latihan kord C ke G7", "suaranya kaya nyamuk, benerin dong", "tolong bikin metronom yang ketuknya lucu"]),
            "akuarium-mini": ("hobby", .22, (21, 22, 6), [
                "hitung jadwal ganti air akuarium tiga puluh liter", "keong hias aku kabur lagi, bikin catatan jumlah keong",
                "bikin grafik suhu air", "kenapa tanaman airnya copot semua"]),
            "komik-strip": ("hobby", .1, (22, 23, 0), ["ide komik empat panel soal kucing kantor", "rapiin tata letak balon kata", "judul komiknya garing, kasih yang lain"]),
        }},
    "bimo": {
        "seed": 23, "weight": [12, 9, 5, 4, 3, 15, 13, 6, 4, 3, 8, 10], "lang": "en", "agents": .7,
        "folders": {
            "parcel-sorter": ("work", .5, (7, 8, 9, 10, 11, 16), [
                "labels print upside down on the new printer", "make the packing list group by shelf", "why does the stock count drift by one every night",
                "write tests for the delivery slot picker", "please simplify the returns form", "the weekly report still takes forever"]),
            "telescope-log": ("hobby", .28, (19, 20, 1, 2, 3), [
                "log tonight's Saturn session, clouds again", "why is the moon map mirrored", "plan which planets I can see from the roof in june",
                "again: the tracking script drifts left", "please make a red night mode that does not blind me"]),
            "chili-tracker": ("hobby", .2, (17, 18, 12), ["my chilies are taller than me, track that", "remind me to water the peppers", "why are the leaves curling again", "hot sauce label ideas, sillier"]),
            "bike-bell-synth": ("hobby", .16, (15, 21), ["make a synth out of my bicycle bell recording", "it sounds like a sad duck, fix it", "add a drum pad with kitchen sounds"]),
        }},
}


def world(person, home):
    """Invented repos, commits and a normalized history file below home. Returns (history file, environment)."""
    me, rnd = PEOPLE[person], random.Random(PEOPLE[person]["seed"])
    env = dict(os.environ, HOME=home, USERPROFILE=home, XDG_CONFIG_HOME=os.path.join(home, "cfg"), TZ="Asia/Jakarta",
               GIT_CONFIG_GLOBAL=os.path.join(home, ".gitconfig"), GIT_CONFIG_SYSTEM=os.devnull)
    with open(env["GIT_CONFIG_GLOBAL"], "w") as fh:
        fh.write("[user]\n\tname = Demo\n\temail = demo@example.test\n[commit]\n\tgpgsign = false\n[init]\n\tdefaultBranch = main\n")
    rows, commits = [], {name: [] for name in me["folders"]}
    day = dt.date(YEAR, 1, 1)
    while day.year == YEAR:
        for name, (area, share, hours, texts) in me["folders"].items():
            if area in ("kerja", "work") and day.weekday() > 4 or rnd.random() > share * me["weight"][day.month - 1] / 9:
                continue
            chat, folder = "%s-%s" % (name, day), os.path.join(home, area, name)
            start = dt.datetime.combine(day, dt.time(rnd.choice(hours), rnd.randrange(60)))
            topic = rnd.choice(texts)
            for n in range(rnd.randint(2, 12)):
                when = start + dt.timedelta(minutes=4 * n)
                text = topic if n == 0 else rnd.choice(texts) if rnd.random() < .6 else rnd.choice(SHORT)
                rows.append({"ts": when.isoformat() + "+07:00", "session": chat, "source": "demo", "origin": "human", "project": folder, "title": topic, "text": text})
            commits[name] += [start + dt.timedelta(minutes=9 * n + 5) for n in range(rnd.randint(0, 3))]
            if rnd.random() < me["agents"]:
                rows.append({"ts": start.isoformat() + "+07:00", "session": chat + "-agent", "source": "demo", "origin": "agent", "project": folder, "text": "worker"})
        day += dt.timedelta(days=1)
    for name, times in commits.items():
        folder, stream = os.path.join(home, me["folders"][name][0], name), []
        os.makedirs(folder)
        subprocess.run(["git", "init", "-q", folder], env=env, check=True)
        for n, when in enumerate(sorted(t for t in times if t.year == YEAR), 1):
            who = "Demo <demo@example.test> %d +0700" % (when - dt.timedelta(hours=7)).replace(tzinfo=dt.timezone.utc).timestamp()
            stream.append("commit refs/heads/main\nauthor %s\ncommitter %s\ndata %d\nstep %d\n" % (who, who, len("step %d" % n), n))
        subprocess.run(["git", "-C", folder, "fast-import", "--quiet"], input="\n".join(stream).encode(), env=env, check=True)
    history = os.path.join(home, "history.jsonl")
    with open(history, "w", encoding="utf-8") as fh:
        fh.writelines(json.dumps(r) + "\n" for r in rows)
    return history, env


def rebuild(person):
    home = os.path.realpath(tempfile.mkdtemp(prefix="yearwrap-demo-"))
    try:
        history, env = world(person, home)
        out = os.path.join(home, "out")

        def tool(*args):
            subprocess.run([sys.executable, TOOL] + list(args) + ["--year", str(YEAR), "--out", out], env=env, check=True)
        tool("scan", "--import", history)
        tool("stats", "--import", history, "--accept-proposal")
        for kind in ("personal", "work"):
            source = os.path.join(HERE, person, "stories-%s.html" % kind)
            if os.path.exists(source):
                tool("build", "--kind", kind, "--stories", source, "--lang", PEOPLE[person]["lang"])
                shutil.copyfile(os.path.join(out, "wrap-%s.html" % kind), os.path.join(HERE, person, "wrap-%s.html" % kind))
    finally:
        shutil.rmtree(home)


if __name__ == "__main__":
    if sys.argv[1:2] == ["prepare"]:
        target = os.path.realpath(sys.argv[3])
        os.makedirs(target)
        print(world(sys.argv[2], target)[0])
    else:
        for one in sys.argv[1:] or PEOPLE:
            rebuild(one)
