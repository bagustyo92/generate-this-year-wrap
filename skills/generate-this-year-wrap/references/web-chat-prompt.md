# Prompt for web chats that cannot run scripts

For ChatGPT, Claude, Gemini and similar on the web. **Untested on those sites.** There is no log to count, so this wrap has no numbers and says that it comes from the AI's memory. Copy everything below the line into a chat that knows you, then save the answer as `wrap.html` and open it in a browser.

This file is generated: `python3 tests/make_web_prompt.py`.

---

Make my year wrap: a Spotify Wrapped style recap in Instagram Story format, from what you remember about me and our chats this year. Write in my language.

First, in a short message:
1. Tell me in a few lines what you actually remember. If that is thin, ask me up to three questions. Never invent memories.
2. Ask whether this is a **personal** or a **work** wrap, and wait for my answer.

Rules:
- No numbers or statistics at all, also not in words such as "hundreds". You have no log to count. Only the year may appear.
- Casual, hyped, light roasting of my own habits only. No scores, no comparison with other people. Leave out health, money, relationships, religion, politics and other people.
- Work wrap: themes only, such as "payroll". Never repo, internal product, customer or coworker names, ticket numbers, incidents, security findings or credentials. Delete the block between SHARE-START and SHARE-END, and check every line against this list before you answer.
- Never repeat passwords, keys, emails, phone numbers, ID, bank or card numbers.

Design:
- Choose one specific visual world first, based on something concrete in my year: an object or place with its own rules, such as a tide table, seed packets or a stamp album. Tell me in one sentence.
- Avoid: purple to blue gradients, glass cards, glowing blobs, dark mode with one neon accent, cream paper with a serif, emoji as icons, gradient text, the same centred layout on every page.

Output one HTML file. Copy the shell below exactly and replace only three things: `STORY CSS HERE`, `STORIES HERE`, and the button texts in `YW_LABELS` if my language is not English. Write 6 to 9 stories like this:

`<section class="story" data-title="Short name"> … <p class="yw-memory">From the AI's memory, not from logs</p></section>`

Every story keeps that last line, translated. Each story is a fixed 360x640 px canvas: use px, HTML, CSS and inline SVG. Keep text out of the top 28 px and the bottom 64 px. No scripts, links or external files in a story. The base style is the final state; animations only animate *from* something.

```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data: blob:; font-src data:">
<title>My year wrap</title>
<style id="yw-story-css">
.story { position: relative; box-sizing: border-box; width: 360px; height: 640px; overflow: hidden; margin: 0;
  background: #fff; color: #111; font: 16px/1.35 system-ui, sans-serif; text-align: left; }
.story *, .story *::before, .story *::after { box-sizing: border-box; }
.yw-memory { position: absolute; left: 0; right: 0; bottom: 60px; margin: 0; text-align: center;
  font: 500 11px/1.3 system-ui, sans-serif; opacity: .85; }

/* STORY CSS HERE */
</style>
<style>
/* Themed from story CSS: set --yw-ink, --yw-room and --yw-radius on .story or :root. */
html, body { margin: 0; background: var(--yw-room, #17181a); }
.yw-on, .yw-on body { height: 100%; overflow: hidden; overscroll-behavior: none; }
#yw { display: grid; justify-content: center; gap: 24px; }
.yw-on #yw { position: fixed; inset: 0; display: grid; place-items: center; gap: 0; }
.yw-frame { position: relative; overflow: hidden; width: var(--yw-w); height: var(--yw-h); outline: none;
  background: var(--yw-room, #17181a); user-select: none; -webkit-user-select: none; -webkit-touch-callout: none;
  touch-action: manipulation; }
.yw-desk .yw-frame { border-radius: 34px; box-shadow: 0 0 0 9px #050505, 0 0 0 10px #55585e; }
.yw-cell { position: absolute; left: 0; top: 0; width: var(--yw-w); height: var(--yw-h); overflow: hidden;
  display: none; padding: 0; border: 0; }
.yw-cell.yw-now { display: block; }
.yw-scale { width: 360px; height: 640px; transform-origin: 0 0; transform: scale(var(--yw-s)); }
.yw-bars { position: absolute; z-index: 3; left: 10px; right: 10px; top: max(10px, env(safe-area-inset-top));
  display: flex; gap: 4px; color: var(--yw-ink-now, #fff); pointer-events: none; }
.yw-bars i { flex: 1; height: 3px; border-radius: 2px; overflow: hidden; background: rgba(127, 127, 127, .45); }
.yw-bars b { display: block; height: 100%; background: currentColor; transform: scaleX(0); transform-origin: 0 50%; }
.yw-paused .story, .yw-paused .story *, .yw-paused .story *::before, .yw-paused .story *::after {
  animation-play-state: paused !important; }
.yw-grid .yw-cell { display: block; width: var(--yw-gw); height: var(--yw-gh); border-radius: 8px; cursor: pointer;
  transform: translate(var(--yw-x), var(--yw-y)); outline: 1px solid rgba(127, 127, 127, .4); }
.yw-grid .yw-cell:focus-visible { outline: 3px solid var(--yw-ink-now, #fff); outline-offset: 2px; }
.yw-grid .yw-scale { transform: scale(var(--yw-gs)); pointer-events: none; }
.yw-grid .story, .yw-grid .story *, .yw-grid .story *::before, .yw-grid .story *::after {
  animation: none !important; transition: none !important; }
.yw-head { display: none; position: absolute; z-index: 2; left: 16px; right: 16px; top: 26px; margin: 0;
  font: 700 18px/1.2 system-ui, sans-serif; color: var(--yw-ink-now, #fff); }
.yw-grid .yw-head { display: block; }
.yw-live { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
@media (prefers-reduced-motion: reduce) {
  .story, .story *, .story *::before, .story *::after { animation: none !important; transition: none !important; }
}

.yw-share { position: absolute; z-index: 4; right: 12px; bottom: max(12px, env(safe-area-inset-bottom)); min-height: 44px;
  padding: 0 16px; border: 0; border-radius: var(--yw-radius, 22px); font: 600 14px/1 system-ui, sans-serif; cursor: pointer;
  color: var(--yw-share-ink, #111); background: var(--yw-share-bg, #fff); }
.yw-share:focus-visible { outline: 3px solid #1a73e8; outline-offset: 2px; }
.yw-share[aria-disabled="true"] { opacity: .7; cursor: progress; }
.yw-grid .yw-share { display: none; }
.yw-toast { position: absolute; z-index: 4; left: 12px; right: 12px; bottom: 68px; margin: 0; padding: 10px 14px;
  border-radius: 10px; font: 500 13px/1.35 system-ui, sans-serif; color: #fff; background: #111; }
.yw-toast:empty { display: none; }

</style>
</head>
<body>
<main id="yw">
<!-- STORIES HERE -->
</main>
<script>window.YW_LABELS = {"share": "Share story", "working": "Rendering…", "saved": "PNG saved. Upload it to your story from there.", "failed": "Could not render this story.", "all": "All stories", "open": "Open story", "story": "Story", "memory": "From the AI's memory, not from logs", "player": "Year wrap stories"};</script>
<script>
/* Story engine: tap, hold, keys, progress and the preview grid. No network, no dependencies. */
(function () {
  'use strict';
  var L = window.YW_LABELS, root = document.documentElement, host = document.getElementById('yw');
  var stories = Array.prototype.slice.call(host.querySelectorAll('section.story'));
  var last = stories.length, now = 0, spent = 0, tick = 0, holds = {};
  var calm = matchMedia('(prefers-reduced-motion: reduce)');

  function make(tag, cls, parent) {
    var el = document.createElement(tag);
    el.className = cls;
    parent.appendChild(el);
    return el;
  }

  var frame = make('div', 'yw-frame', host);
  frame.tabIndex = 0;
  frame.setAttribute('role', 'region');
  frame.setAttribute('aria-roledescription', 'carousel');
  frame.setAttribute('aria-label', L.player);
  var bars = make('div', 'yw-bars', frame), head = make('h2', 'yw-head', frame), live = make('p', 'yw-live', frame);
  bars.setAttribute('aria-hidden', 'true');
  live.setAttribute('aria-live', 'polite');
  head.textContent = L.all;

  var cells = stories.map(function (story) {
    var cell = make('div', 'yw-cell', frame);
    make('div', 'yw-scale', cell).appendChild(story);
    return cell;
  });
  var fills = cells.concat([0]).map(function () { return make('b', '', make('i', '', bars)); });

  function name(i) {
    return stories[i].getAttribute('data-title') || L.story + ' ' + (i + 1);
  }

  function length(i) {
    return Math.max(2500, Number(stories[i].getAttribute('data-duration')) || 7000);
  }

  function layout() {
    var desk = innerWidth > 560 && innerHeight > 480, room = desk ? 48 : 0;
    var s = Math.min((innerWidth - room) / 360, (innerHeight - room) / 640, desk ? 1.4 : 9);
    var w = 360 * s, h = 640 * s, top = 60, pad = 14, gap = 10, best = 0, cols = 1;
    for (var c = 1; c <= last; c++) {
      var rows = Math.ceil(last / c);
      var cw = Math.min((w - pad * 2 - gap * (c - 1)) / c, ((h - top - pad - gap * (rows - 1)) / rows) * 9 / 16);
      if (cw > best) { best = cw; cols = c; }
    }
    root.classList.toggle('yw-desk', desk);
    var set = { w: w + 'px', h: h + 'px', s: s, gw: best + 'px', gh: best * 16 / 9 + 'px', gs: best / 360 };
    Object.keys(set).forEach(function (k) { frame.style.setProperty('--yw-' + k, set[k]); });
    var left = (w - cols * best - (cols - 1) * gap) / 2;
    cells.forEach(function (cell, i) {
      cell.style.setProperty('--yw-x', left + (i % cols) * (best + gap) + 'px');
      cell.style.setProperty('--yw-y', top + Math.floor(i / cols) * (best * 16 / 9 + gap) + 'px');
    });
  }

  function paint(part) {
    fills.forEach(function (b, i) {
      b.style.transform = 'scaleX(' + (i < now ? 1 : i > now ? 0 : part) + ')';
    });
  }

  function go(to, focus) {
    now = Math.max(0, Math.min(last, to));
    spent = 0;
    var grid = now === last;
    root.classList.toggle('yw-grid', grid);
    cells.forEach(function (cell, i) {
      cell.classList.toggle('yw-now', i === now);
      ['role', 'tabindex', 'aria-label'].forEach(function (a) { cell.removeAttribute(a); });
      if (grid) {
        cell.setAttribute('role', 'button');
        cell.setAttribute('tabindex', '0');
        cell.setAttribute('aria-label', L.open + ' ' + (i + 1) + ': ' + name(i));
      }
    });
    var ink = getComputedStyle(stories[grid ? 0 : now]).getPropertyValue('--yw-ink').trim();
    frame.style.setProperty('--yw-ink-now', grid ? 'var(--yw-room-ink, #fff)' : ink || '#fff');
    live.textContent = grid ? L.all : name(now) + ' (' + (now + 1) + '/' + last + ')';
    paint(grid || calm.matches ? 1 : 0);
    if (focus) { (grid ? cells[0] : frame).focus({ preventScroll: true }); }
    document.dispatchEvent(new CustomEvent('yw:change', { detail: { index: grid ? -1 : now } }));
  }

  function hold(why, on) {
    if (on) { holds[why] = 1; } else { delete holds[why]; }
    root.classList.toggle('yw-paused', Object.keys(holds).length > 0);
  }

  function run(t) {
    var gone = Math.min(100, t - (tick || t));
    tick = t;
    if (now < last && !calm.matches && !Object.keys(holds).length) {
      spent += gone;
      if (spent >= length(now)) { go(now + 1); } else { paint(spent / length(now)); }
    }
    requestAnimationFrame(run);
  }

  var press = null;
  frame.addEventListener('pointerdown', function (e) {
    if (e.button || e.target.closest('button') || now === last) { return; }
    press = { x: e.clientX, y: e.clientY, at: e.timeStamp, id: e.pointerId };
    hold('press', true);
  });
  addEventListener('pointerup', function (e) {
    if (!press || press.id !== e.pointerId) { return; }
    var p = press, box = frame.getBoundingClientRect();
    press = null;
    hold('press', false);
    if (e.timeStamp - p.at > 280 || Math.abs(e.clientX - p.x) + Math.abs(e.clientY - p.y) > 24) { return; }
    go(now + (p.x - box.left < box.width * 0.34 ? -1 : 1));
  });
  addEventListener('pointercancel', function () { press = null; hold('press', false); });
  addEventListener('blur', function () { press = null; hold('press', false); });
  frame.addEventListener('contextmenu', function (e) { e.preventDefault(); });
  frame.addEventListener('click', function (e) {
    var cell = now === last && e.target.closest('.yw-cell');
    if (cell) { go(cells.indexOf(cell), true); }
  });
  addEventListener('keydown', function (e) {
    if (e.altKey || e.ctrlKey || e.metaKey) { return; }
    var button = e.target.closest && e.target.closest('button'), cell = e.target.closest && e.target.closest('.yw-cell');
    if (e.key === 'ArrowRight') { go(now + 1, now + 1 === last); }
    else if (e.key === 'ArrowLeft') { go(now - 1, now === last); }
    else if (e.key === 'Home') { go(0, true); }
    else if (e.key === 'End') { go(last, true); }
    else if ((e.key === 'Enter' || e.key === ' ') && cell && now === last) { go(cells.indexOf(cell), true); }
    else if (e.key === ' ' && !button) { hold('key', !holds.key); }
    else { return; }
    e.preventDefault();
  });
  document.addEventListener('visibilitychange', function () { hold('hidden', document.hidden); });
  addEventListener('resize', layout);

  window.YW = { stories: stories, frame: frame, hold: hold, go: go, index: function () { return now; } };
  root.classList.add('yw-on');
  layout();
  go(0);
  requestAnimationFrame(run);
})();

</script>
<!-- SHARE-START -->
<script>
/* Personal wrap only: render the open story to a 1080x1920 PNG, then share it or save it. */
(function () {
  'use strict';
  var L = window.YW_LABELS, YW = window.YW, made = {}, busy = false, timer = 0;
  var button = document.createElement('button'), toast = document.createElement('p');
  button.type = 'button';
  button.className = 'yw-share';
  button.setAttribute('data-yw-share', '');
  button.textContent = L.share;
  toast.className = 'yw-toast';
  toast.setAttribute('role', 'status');
  YW.frame.appendChild(button);
  YW.frame.appendChild(toast);

  function render(i) {
    if (made[i]) { return made[i]; }
    var box = document.createElement('div'), css = document.createElement('style');
    box.setAttribute('style', 'width:360px;height:640px;overflow:hidden');
    css.textContent = document.getElementById('yw-story-css').textContent +
      '.story,.story *,.story *::before,.story *::after{animation:none!important;transition:none!important}';
    box.appendChild(css);
    box.appendChild(YW.stories[i].cloneNode(true));
    var svg = '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920" viewBox="0 0 360 640">' +
      '<foreignObject x="0" y="0" width="360" height="640">' + new XMLSerializer().serializeToString(box) +
      '</foreignObject></svg>';
    var img = new Image();
    made[i] = new Promise(function (ok, no) {
      img.onload = ok;
      img.onerror = function () { no(new Error('render')); };
      img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
    }).then(function () {
      // Safari reports load before embedded images are decoded.
      return new Promise(function (ok) { setTimeout(ok, 80); });
    }).then(function () {
      var canvas = document.createElement('canvas');
      canvas.width = 1080;
      canvas.height = 1920;
      canvas.getContext('2d').drawImage(img, 0, 0, 1080, 1920);
      return new Promise(function (ok, no) {
        canvas.toBlob(function (blob) { if (blob) { ok(blob); } else { no(new Error('blob')); } }, 'image/png');
      });
    }).catch(function (err) { delete made[i]; throw err; });
    return made[i];
  }

  function save(file) {
    var a = document.createElement('a'), url = URL.createObjectURL(file);
    a.href = url;
    a.download = file.name;
    a.click();
    setTimeout(function () { URL.revokeObjectURL(url); }, 30000);
    say(L.saved);
  }

  function say(text) {
    toast.textContent = text;
    clearTimeout(timer);
    timer = setTimeout(function () { toast.textContent = ''; }, 5000);
  }

  function done() {
    busy = false;
    button.removeAttribute('aria-disabled');
    button.textContent = L.share;
    YW.hold('share', false);
  }

  button.addEventListener('click', function () {
    var i = YW.index();
    if (busy || !YW.stories[i]) { return; }
    busy = true;
    button.setAttribute('aria-disabled', 'true');
    button.textContent = L.working;
    YW.hold('share', true);
    render(i).then(function (blob) {
      var file = new File([blob], 'year-wrap-' + (i + 1) + '.png', { type: 'image/png' });
      if (!navigator.canShare || !navigator.canShare({ files: [file] })) { return save(file); }
      return navigator.share({ files: [file] }).catch(function (err) {
        if (err.name !== 'AbortError') { save(file); }   // closing the share sheet is not an error
      });
    }).catch(function () { say(L.failed); }).then(done);
  });

  // Phones only open the share sheet shortly after a tap, so have the PNG ready before it.
  document.addEventListener('yw:change', function (e) {
    var i = e.detail.index;
    if (i >= 0) { setTimeout(function () { if (YW.index() === i) { render(i).catch(function () {}); } }, 600); }
  });
  render(0).catch(function () {});
  window.YW.render = render;
})();
</script>
<!-- SHARE-END -->
</body>
</html>
```
