"""See the wrap: contact sheets from a headless Chromium browser, plus measurements a picture can hide."""
import concurrent.futures
import glob
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile

COLUMNS = 3
SHEET = """
(function () {
  var S = %(spec)s, d = document, r = d.documentElement;
  if (S.mode === 'grid') { YW.go(YW.stories.length); d.getAnimations().forEach(end); return; }
  function end(a) { try { if (a.effect.getComputedTiming().iterations === Infinity) { a.pause(); a.currentTime = S.at; } else { a.finish(); } } catch (e) {} }
  YW.go(YW.stories.length);   // leaves the open story, so counters show their final number
  YW.hold('look', true);
  r.className = '';
  if (S.mode === 'poked') {
    d.querySelectorAll('.story').forEach(function (s) {
      var p = s.querySelectorAll('[data-poke]');
      if (p.length) { s.setAttribute('data-poked', '1'); }
      p.forEach(function (x) { x.setAttribute('data-poked', '1'); });
    });
    var now = d.createElement('style'); now.textContent = '.story *{transition:none!important}'; d.head.appendChild(now);
  }
  var box = d.createElement('div');
  box.style.cssText = 'position:absolute;left:0;top:0;width:' + (%(cols)d * 368) + 'px;display:flex;flex-wrap:wrap;gap:8px;background:#777';
  YW.stories.slice(S.from, S.to).forEach(function (s) {
    var c = d.createElement('div');
    c.style.cssText = 'position:relative;width:360px;height:640px;overflow:hidden';
    c.appendChild(s); box.appendChild(c);
  });
  d.body.style.cssText = 'margin:0;background:#777';
  d.body.appendChild(box);
  YW.frame.style.display = 'none';
  d.getAnimations().forEach(function (a) {
    if (S.mode === 'start') { a.pause(); a.currentTime = S.at; } else { end(a); }
  });
  if (S.mode !== 'audit') { return; }
  d.fonts.ready.then(function () {   // fallback letters have other widths
  var hit = d.createElement('style'); hit.textContent = 'svg.scene *{pointer-events:auto!important}'; d.head.appendChild(hit);
  // Text colour against the first plain colour below its middle. Patterns, gradients and outlined text are left to the eye.
  function rgb(c) { var m = /^rgba?\(([^)]+)\)/.exec(c || ''); m = m && m[1].split(/[ ,/]+/).map(Number); return m && (m.length < 4 || m[3] > .9) ? m : null; }
  function light(c) { var v = c.slice(0, 3).map(function (n) { n /= 255; return n <= .03928 ? n / 12.92 : Math.pow((n + .055) / 1.055, 2.4); }); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; }
  function unseen(e) { for (; e && e !== d.body; e = e.parentElement) { if (getComputedStyle(e).opacity < .05) { return true; } } return false; }
  function contrast(el, x, y, size) {
    var c = getComputedStyle(el), svg = el instanceof SVGElement, ink = rgb(svg ? c.fill : c.color);
    if (!ink || c.textShadow !== 'none' || parseFloat(c.webkitTextStrokeWidth) > 0 || (svg && c.stroke !== 'none')) { return ''; }
    var stack = d.elementsFromPoint(x, y), back = null;
    for (var i = 0; i < stack.length && !back; i++) {
      var k = stack[i], s = getComputedStyle(k), draws = k instanceof SVGElement && !/^(svg|g|use|text|tspan|textPath)$/i.test(k.tagName);
      if (draws && k.closest('use,symbol')) { return ''; }
      var paint = draws ? s.fill : s.backgroundColor;
      if (/url/.test(paint) || (!draws && s.backgroundImage !== 'none')) { return ''; }
      if (draws && Math.min(s.opacity, s.fillOpacity) < .9) { continue; }
      back = rgb(paint);
    }
    if (!back) { return ''; }
    var a = light(ink), b = light(back), ratio = (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
    return ratio < (size >= 24 || (size >= 18.6 && c.fontWeight >= 700) ? 3 : 4.5) ? ratio.toFixed(1) + ':1' : '';
  }
  var out = YW.stories.map(function (s, n) {
    var b = s.getBoundingClientRect(), bad = [], big = { size: 0 }, spots = [], w = d.createTreeWalker(s, NodeFilter.SHOW_TEXT);
    while (w.nextNode()) {
      var t = w.currentNode.data.trim(), el = w.currentNode.parentElement;
      if (!t || el.closest('style,title,desc,symbol,defs')) { continue; }
      if (unseen(el)) { continue; }   // waits for a poke
      var g = d.createRange(); g.selectNodeContents(w.currentNode);
      var q = Array.prototype.slice.call(g.getClientRects()).filter(function (x) { return x.width > 0; });
      if (!q.length) { continue; }
      var m = el.getScreenCTM ? el.getScreenCTM() : null, size = parseFloat(getComputedStyle(el).fontSize) * (m ? Math.sqrt(Math.abs(m.a * m.d - m.b * m.c)) : 1);
      var hide = el.closest('[aria-hidden=true]') && !el.closest('.k-letters');
      q.forEach(function (x) {
        var l = x.left - b.left, tp = x.top - b.top + (x.height - size) / 2, e = l + x.width, f = tp + size;
        if (!hide && (l < 6 || e > 354)) { bad.push('text touches or leaves the side: ' + t.slice(0, 30)); }
        if ((!hide || el.closest('.k-label')) && !el.closest('.yw-memory') && (tp < 24 || f > 580)) { bad.push('text under the progress bar or the bottom 64 px: ' + t.slice(0, 30)); }
        spots.push({ l: l, t: tp, r: e, b: f, s: t, k: el.closest('.k-letters,text,p,h1,h2,h3,li,div') || el });
        scrollTo(0, x.top - 200);
        var y = el.getBoundingClientRect(), top = d.elementFromPoint(x.left + x.width / 2, g.getClientRects()[0].top + x.height / 2);
        if (!hide && top && top.tagName !== 'svg' && !unseen(top) && !el.contains(top) && !top.contains(el)) { bad.push('something covers the text: ' + t.slice(0, 30)); }
        var flat = !hide && contrast(el, x.left + x.width / 2, g.getClientRects()[0].top + x.height / 2, size);
        if (flat) { bad.push('low contrast (' + flat + '), change a colour or add an outline: ' + t.slice(0, 30)); }
        scrollTo(0, 0);
      });
      if (!hide && size < 12.5) { bad.push('text under 13 px: ' + t.slice(0, 30)); }
      if (size > big.size) { big = { size: size, x: (q[0].left + q[q.length - 1].right) / 2 - b.left, y: q[0].top - b.top }; }
    }
    for (var i = 0; i < spots.length; i++) { for (var j = i + 1; j < spots.length; j++) {
      var p = spots[i], o = spots[j], ix = Math.min(p.r, o.r) - Math.max(p.l, o.l), iy = Math.min(p.b, o.b) - Math.max(p.t, o.t);
      if (p.k !== o.k && ix > 4 && iy > 5) { bad.push('texts overlap: ' + p.s.slice(0, 18) + ' / ' + o.s.slice(0, 18)); }
    } }
    return { n: n + 1, bad: bad.filter(function (x, i) { return bad.indexOf(x) === i; }), spot: Math.floor(big.y / 214) * 3 + Math.floor(big.x / 120) };
  });
  var pre = d.createElement('pre'); pre.id = 'yw-audit'; pre.textContent = JSON.stringify(out); d.body.appendChild(pre);
  });
})();
"""


def browser():
    names = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "brave-browser", "chrome", "msedge"]
    paths = [os.environ.get("CHROME")] + [shutil.which(n) for n in names]
    for app in ("Google Chrome", "Chromium", "Microsoft Edge", "Brave Browser"):
        paths += [os.path.join(root, app + ".app", "Contents", "MacOS", app) for root in ("/Applications", os.path.expanduser("~/Applications"))]
    for root in filter(None, (os.environ.get(k) for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"))):
        paths += [os.path.join(root, "Google", "Chrome", "Application", "chrome.exe"), os.path.join(root, "Microsoft", "Edge", "Application", "msedge.exe")]
    paths += sorted(glob.glob(os.path.expanduser("~/Library/Caches/ms-playwright/chromium-*/chrome-mac*/*.app/Contents/MacOS/*")))
    paths += sorted(glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome")))
    return next((p for p in paths if p and os.path.exists(p)), None)


def _run(exe, page, spec, size, target=None):
    tmp = tempfile.mkdtemp(prefix="yw-look-")
    try:
        copy = os.path.join(tmp, "page.html")
        script = "<script>%s</script></body>" % (SHEET % {"spec": json.dumps(spec), "cols": COLUMNS})
        with open(copy, "w", encoding="utf-8") as fh:
            fh.write(script.join(page.rsplit("</body>", 1)))
        cmd = [exe, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--disable-extensions", "--disable-background-networking",
               "--user-data-dir=" + os.path.join(tmp, "profile"), "--window-size=%d,%d" % size, "--virtual-time-budget=1200"]
        cmd += ["--screenshot=" + target] if target else ["--dump-dom"]
        try:
            done = subprocess.run(cmd + [pathlib.Path(copy).as_uri()], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=90)
        except subprocess.TimeoutExpired:
            return ""
        return done.stdout.decode("utf-8", "replace")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)   # the browser may still be letting go of its profile


def cmd_look(args):
    source = os.path.abspath(os.path.expanduser(args.file))
    with open(source, encoding="utf-8") as fh:
        page = fh.read()
    exe = browser()
    if not exe:
        print("No Chrome, Chromium or Edge found (set CHROME=/path). Open the file in your own browser tool and look at every story.")
        return 2
    count = len(re.findall(r"<section\b[^>]*class=\"[^\"]*\bstory\b", page))
    folder = os.path.join(os.path.dirname(source), "look")
    os.makedirs(folder, mode=0o700, exist_ok=True)
    stem = os.path.splitext(os.path.basename(source))[0]
    for old in glob.glob(os.path.join(folder, glob.escape(stem) + "-*.png")):
        os.remove(old)
    jobs, per = [], COLUMNS * 2
    for i in range(0, count, per):
        rows = (min(per, count - i) + COLUMNS - 1) // COLUMNS
        jobs.append(("%s-%d-to-%d.png" % (stem, i + 1, min(count, i + per)), {"mode": "still", "from": i, "to": i + per, "at": 700}, (COLUMNS * 368, rows * 648)))
    jobs.append(("%s-grid.png" % stem, {"mode": "grid", "at": 700}, (500, 889)))
    if args.poked:
        parts = re.split(r"<section\b[^>]*class=\"[^\"]*\bstory\b", page)[1:]
        for i in range(0, count, per):
            if not any(" data-poke=" in part.split("</section>")[0] for part in parts[i:i + per]):
                continue
            rows = (min(per, count - i) + COLUMNS - 1) // COLUMNS
            jobs.append(("%s-poked-%d.png" % (stem, i + 1), {"mode": "poked", "from": i, "to": i + per, "at": 700}, (COLUMNS * 368, rows * 648)))
    if args.motion:
        for i in range(0, count, per):
            rows = (min(per, count - i) + COLUMNS - 1) // COLUMNS
            jobs.append(("%s-motion-%d.png" % (stem, i + 1), {"mode": "start", "from": i, "to": i + per, "at": 1100 if "yw-calm" in page else 260}, (COLUMNS * 368, rows * 648)))
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        audit = pool.submit(_run, exe, page, {"mode": "audit", "from": 0, "to": count, "at": 700}, (COLUMNS * 368, 900))
        shots = [(name, pool.submit(_run, exe, page, spec, size, os.path.join(folder, name))) for name, spec, size in jobs]
        for name, job in shots:
            job.result()
            path = os.path.join(folder, name)
            print("%s  %s" % ("IMAGE " if os.path.exists(path) else "FAILED", path))
        pattern = r"<pre id=\"yw-audit\">(.*?)</pre>"
        found = re.search(pattern, audit.result(), re.S)
        if not found:   # a busy machine can starve the first try
            found = re.search(pattern, _run(exe, page, {"mode": "audit", "from": 0, "to": count, "at": 700}, (COLUMNS * 368, 900)), re.S)
    if args.command == "kit":
        return 0
    if not found:
        print("REVIEW   measurements did not run, judge by eye")
        return 0
    rows = json.loads(html.unescape(found.group(1)))
    names = ["top left", "top", "top right", "left", "middle", "right", "bottom left", "bottom", "bottom right"]
    for row in rows:
        for item in row["bad"]:
            print("LAYOUT   story %d: %s" % (row["n"], item))
    for one, two, three in zip(rows, rows[1:], rows[2:]):
        if one["spot"] == two["spot"] == three["spot"]:
            print("SAME     stories %d, %d and %d all put the big text at the %s: rearrange one" % (one["n"], two["n"], three["n"], names[max(0, min(8, one["spot"]))]))
    for spot in {r["spot"] for r in rows}:
        same = [str(r["n"]) for r in rows if r["spot"] == spot]
        if len(same) > len(rows) / 2.0:
            print("SAME     stories %s have their big text at the %s: more than half share one layout" % (", ".join(same), names[max(0, min(8, spot))]))
    print("Now open every IMAGE and judge it with the self-review list of your mood.")
    return 0


def cmd_kit(args):
    """Build the kit sampler with invented numbers and photograph it."""
    from . import kit, wrap
    fake = {"year": args.year, "human": {"prompts": 1284, "active_days": 48}, "months": [
        {"month": i + 1, "prompts": n} for i, n in enumerate((20, 35, 30, 60, 90, 70, 40, 85, 110, 160, 120, 95))],
        "hours": [{"hour": h, "prompts": (h * 7) % 23 + (30 if h > 18 else 4)} for h in range(24)]}
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    with open(os.path.join(root, "assets", "kit", "sampler.html"), encoding="utf-8") as fh:
        raw = fh.read()
    cards = "".join('<p data-literal style="font-family:\'%s\';font-size:%dpx">%s <small>%s, %s</small></p>' % (f, 18, f, note, weight.replace(" ", " to ")) for f, (_n, weight, note) in kit.FONTS.items()
                    if args.mood is None or (f in kit.ELEGANT) == (args.mood == "elegant"))
    raw = raw.replace("<!-- FONTS -->", cards)
    if args.mood == "elegant":
        raw = re.sub(r"<section class=\"story[^>]*data-title=\"(?!Fonts|Shapes|Quiet)[^>]*>.*?</section>\n?", "", raw, flags=re.S)
    problems, styles, stories, extras, shared = wrap.lint(raw, args.year)
    body, wrong = kit.expand("\x00".join(["\n".join(styles), "".join(shared)] + stories + extras), fake, "en", wrap.show)
    body, missing = wrap.fill(body, fake, "en")
    parts = body.split("\x00")
    fonts, _used = kit.font_css(body)
    for p in problems + wrong + missing + wrap.wiring(parts[2:2 + len(stories)], parts[2 + len(stories):], [parts[1]]):
        print("FIX      %s" % p)
    page = wrap.assemble([parts[0]], parts[2:2 + len(stories)], "personal", "en", "Kit sampler", wrap.LABELS["en"], False,
                         parts[2 + len(stories):], [parts[1]], fonts)
    folder = os.path.join(args.base, "kit")
    os.makedirs(folder, mode=0o700, exist_ok=True)
    args.file, args.motion, args.poked = os.path.join(folder, "kit.html"), False, False
    with open(args.file, "w", encoding="utf-8") as fh:
        fh.write(page)
    return cmd_look(args)
