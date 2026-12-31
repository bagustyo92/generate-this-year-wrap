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
- Casual, dry, light roasting of my own habits only. No scores, no comparison with other people. Leave out health, money, relationships, religion, politics and other people.
- Work wrap: themes only, such as "payroll". Never repo, internal product, customer or coworker names, ticket numbers, incidents, security findings or credentials. Delete the block between SHARE-START and SHARE-END, and check every line against this list before you answer.
- Never repeat passwords, keys, emails, phone numbers, ID, bank or card numbers.

Design: simple but elegant, not too much, and never a bare template. The work wrap too.
1. Sketch six subjects in one line each that could carry my whole year and be looked at from several sides (a lake, a kite and its line, a glasshouse, a bicycle wheel…). Drop your first idea and everything that would fit another person just as well. No offices, paperwork, dashboards or toy boxes. No mascot, no faces: something quiet from the subject returns on every page.
2. Choose one way of drawing and keep it: hairlines, flat overlapping shapes, engraving, cut paper. Choose three to five related, real colours plus **one** accent that marks the one thing that matters on a page. No greys, no cream with a serif and terracotta, no black with neon. The background may move through the tones story by story.
- One idea per story, at most 30 words. One thing drawn extremely well in one `<svg class="scene" viewBox="0 0 360 640">`: real proportions, considered curves, fine detail. At least half of the page stays empty on purpose. If it feels bare, draw larger or finer, do not add objects.
- Compose every page anew: cropped by an edge, tiny in space, wide horizon, hanging from the top, from above, vertical, diagonal, extreme close-up. No two neighbours alike.
- At most two typefaces (name ones that exist on the device, such as Georgia, Didot, Futura, Avenir), three sizes in the whole wrap. Dry wit, short concrete lines, at most one exclamation mark.
- Slow movement, one or two per page. Ready-made classes, for a `<g>` without its own `transform`: enter with `k-fade k-settle k-unveil k-raise`, or `k-trace` on a `<path pathLength="1">`; stay alive with `k-drift k-tide k-lean k-glow k-orbit`.
- Exactly one quiet surprise in the whole wrap: `data-poke="what happens"` on an element makes it tappable; the story then has `data-poked="1"` until the next tap, and your CSS reacts to `.story[data-poked] .lid` with a slow transition.
- Avoid: sticker outlines, sunbursts, patterned backgrounds, crowds of small objects, tilted cards, frames, glass cards, glowing blobs, emoji or stock icons instead of drawings.

If I ask for the **playful** mood instead: a loud, colourful cartoon world with one invented character that acts differently in most stories and closes the last one, 6 to 8 saturated colours, full scenes, two or more surprises, and the lively classes `k-pop k-drop k-rise k-peek k-bob k-sway k-jelly k-stomp k-wiggle`.

Output one HTML file. Copy the shell below exactly and replace only three things: `STORY CSS HERE`, `STORIES HERE`, and the button texts in `YW_LABELS` if my language is not English. Write 7 to 9 stories like this:

`<section class="story" data-title="Short name"> … <p class="yw-memory">From the AI's memory, not from logs</p></section>`

Every story keeps that last line, translated. Each story is a fixed 360x640 px canvas: use px, HTML, CSS and inline SVG. Keep text out of the top 28 px and the bottom 64 px. No scripts, links or external files in a story. The base style is the final state; animations only animate *from* something. Before you answer, go through your stories once more and redraw the two weakest.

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

.story, .gallery { position: relative; box-sizing: border-box; width: 360px; height: 640px; overflow: hidden; margin: 0;
  background: #fff; color: #111; font: 16px/1.35 system-ui, sans-serif; text-align: left; }
.gallery { background: var(--yw-room, #fff); }
.story svg, .gallery svg { display: block; }
.story svg.scene, .gallery svg.scene { position: absolute; left: 0; top: 0; width: 360px; height: 640px; }
.story *, .story *::before, .story *::after, .gallery * { box-sizing: border-box; }
.yw-memory { position: absolute; left: 0; right: 0; bottom: 60px; margin: 0; text-align: center;
  font: 500 11px/1.3 system-ui, sans-serif; opacity: .85; }
.shared { position: absolute; width: 0; height: 0; overflow: hidden; }

/* Motion kit. Base style = finished picture. Put a k- class on a <g> WITHOUT its own transform attribute.
   --i staggers copies, --d delays, --t sets the duration, --a the amount. */
.k-blink, .k-bob, .k-sway, .k-breathe, .k-jelly, .k-spin, .k-float, .k-wiggle, .k-pop, .k-drop, .k-rise, .k-grow, .k-left,
.k-right, .k-peek, .k-stomp, .k-swim, .k-wave, .k-pulse, .k-drip, .k-tada, .k-zoom { transform-box: fill-box; transform-origin: 50% 50%; }
.k-sway, .k-breathe, .k-grow, .k-stomp { transform-origin: 50% 100%; }
.k-wave { transform-origin: var(--ox, 0%) var(--oy, 100%); }
/* Entrances: play once */
.k-pop { animation: k-pop var(--t, .6s) calc(var(--d, 0s) + var(--i, 0) * var(--gap, 40ms)) cubic-bezier(.2, 1.7, .4, 1) backwards; }
.k-drop { animation: k-drop var(--t, .9s) calc(var(--d, 0s) + var(--i, 0) * var(--gap, 25ms)) cubic-bezier(.3, 1.4, .5, 1) backwards; }
.k-rise { animation: k-rise var(--t, .7s) calc(var(--d, 0s) + var(--i, 0) * var(--gap, 50ms)) cubic-bezier(.2, 1.3, .4, 1) backwards; }
.k-grow { animation: k-grow var(--t, .8s) calc(var(--d, 0s) + var(--i, 0) * var(--gap, 60ms)) cubic-bezier(.2, 1.6, .4, 1) backwards; }
.k-left { animation: k-left var(--t, .7s) calc(var(--d, 0s) + var(--i, 0) * var(--gap, 60ms)) cubic-bezier(.2, 1.2, .4, 1) backwards; }
.k-right { animation: k-right var(--t, .7s) calc(var(--d, 0s) + var(--i, 0) * var(--gap, 60ms)) cubic-bezier(.2, 1.2, .4, 1) backwards; }
.k-peek { animation: k-peek var(--t, .8s) var(--d, .6s) cubic-bezier(.2, 1.5, .4, 1) backwards; }
.k-zoom { animation: k-zoom var(--t, .6s) var(--d, 0s) cubic-bezier(.2, .9, .3, 1) backwards; }
.k-draw path, path.k-draw { stroke-dasharray: 1; stroke-dashoffset: 0; animation: k-draw var(--t, 1.6s) var(--d, .2s) ease-out backwards; }
@keyframes k-pop { from { transform: scale(0) rotate(-25deg); } }
@keyframes k-drop { from { transform: translateY(-620px); } }
@keyframes k-rise { from { transform: translateY(300px); } }
@keyframes k-grow { from { transform: scaleY(0); } }
@keyframes k-left { from { transform: translateX(-380px); } }
@keyframes k-right { from { transform: translateX(380px); } }
@keyframes k-peek { from { transform: translateY(110%); } }
@keyframes k-zoom { from { transform: scale(2.6); opacity: 0; } }
@keyframes k-draw { from { stroke-dashoffset: 1; } }
/* Alive: loop forever */
.k-blink { animation: k-blink 4.3s calc(var(--i, 0) * -.7s + var(--d, 0s)) infinite; }
.k-bob { animation: k-bob var(--t, 1.8s) calc(var(--i, 0) * -.23s) ease-in-out infinite alternate; }
.k-float { animation: k-float var(--t, 5s) calc(var(--i, 0) * -.6s) ease-in-out infinite alternate; }
.k-sway { animation: k-sway var(--t, 2.4s) calc(var(--i, 0) * -.2s) ease-in-out infinite alternate; }
.k-breathe { animation: k-breathe var(--t, 1.6s) calc(var(--i, 0) * -.2s) ease-in-out infinite alternate; }
.k-jelly { animation: k-jelly var(--t, 2.6s) calc(var(--i, 0) * .09s) infinite; }
.k-wiggle { animation: k-wiggle var(--t, .5s) calc(var(--i, 0) * -.13s) ease-in-out infinite alternate; }
.k-stomp { animation: k-stomp var(--t, .5s) calc(var(--i, 0) * -.17s) cubic-bezier(.5, 0, .5, 1) infinite alternate; }
.k-wave { animation: k-wave var(--t, .55s) ease-in-out infinite alternate; }
.k-spin { animation: k-spin var(--t, 24s) linear infinite; }
.k-swim { animation: k-swim var(--t, 6s) calc(var(--i, 0) * -.9s) ease-in-out infinite alternate; }
.k-pulse { animation: k-pulse var(--t, 1s) calc(var(--i, 0) * -.1s) ease-in-out infinite alternate; }
.k-drip { animation: k-drip var(--t, 1.7s) ease-in infinite; }
.k-tada { animation: k-tada var(--t, 2.8s) var(--d, 0s) infinite; }
@keyframes k-blink { 0%, 94%, 100% { transform: none; } 97% { transform: scaleY(.08); } }
@keyframes k-bob { to { transform: translateY(calc(var(--a, 1) * -9px)); } }
@keyframes k-float { to { transform: translate(calc(var(--a, 1) * 10px), calc(var(--a, 1) * -14px)) rotate(calc(var(--a, 1) * 5deg)); } }
@keyframes k-sway { from { transform: rotate(calc(var(--a, 1) * -4deg)); } to { transform: rotate(calc(var(--a, 1) * 4deg)); } }
@keyframes k-breathe { to { transform: scale(1.03, .96); } }
@keyframes k-jelly { 0%, 60%, 100% { transform: none; } 68% { transform: scale(1.18, .8); } 78% { transform: scale(.86, 1.16) translateY(-6%); } 88% { transform: scale(1.05, .96); } }
@keyframes k-wiggle { from { transform: rotate(calc(var(--a, 1) * -3deg)); } to { transform: rotate(calc(var(--a, 1) * 3deg)); } }
@keyframes k-stomp { from { transform: scale(1.06, .92); } to { transform: translateY(calc(var(--a, 1) * -12px)) scale(.97, 1.05); } }
@keyframes k-wave { from { transform: rotate(calc(var(--a, 1) * -14deg)); } to { transform: rotate(calc(var(--a, 1) * 14deg)); } }
@keyframes k-spin { to { transform: rotate(360deg); } }
@keyframes k-swim { from { transform: translateX(calc(var(--a, 1) * -16px)); } to { transform: translateX(calc(var(--a, 1) * 16px)); } }
@keyframes k-pulse { to { transform: scale(calc(1 + var(--a, 1) * .1)); } }
@keyframes k-drip { 0% { transform: none; opacity: 1; } 85% { transform: translateY(26px); opacity: 1; } 100% { transform: translateY(30px); opacity: 0; } }
@keyframes k-tada { 0%, 70%, 100% { transform: none; } 76% { transform: scale(.9) rotate(-5deg); } 82%, 90% { transform: scale(1.14) rotate(5deg); } 86%, 94% { transform: scale(1.14) rotate(-5deg); } }
/* Quiet set: slow, small, no bounce. Entrances play once, the rest loops */
.k-fade, .k-settle, .k-unveil, .k-raise, .k-drift, .k-tide, .k-lean, .k-orbit, .k-glow { transform-box: fill-box; transform-origin: 50% 50%; }
.k-raise { transform-origin: 50% 100%; }
.k-lean { transform-origin: var(--ox, 50%) var(--oy, 100%); }
.k-fade { animation: k-fade var(--t, 1.6s) calc(var(--d, 0s) + var(--i, 0) * var(--gap, 30ms)) ease-out backwards; }
.k-settle { animation: k-settle var(--t, 1.8s) calc(var(--d, 0s) + var(--i, 0) * var(--gap, 30ms)) cubic-bezier(.2, .7, .2, 1) backwards; }
.k-unveil { animation: k-unveil var(--t, 2.2s) var(--d, .2s) cubic-bezier(.4, 0, .1, 1) backwards; }
.k-raise { animation: k-grow var(--t, 2.2s) calc(var(--d, 0s) + var(--i, 0) * var(--gap, 60ms)) cubic-bezier(.2, .7, .2, 1) backwards; }
.k-trace path, path.k-trace { stroke-dasharray: 1; stroke-dashoffset: 0; animation: k-draw var(--t, 3.2s) calc(var(--d, .2s) + var(--i, 0) * var(--gap, 70ms)) cubic-bezier(.4, 0, .2, 1) backwards; }
.k-drift { animation: k-drift var(--t, 14s) calc(var(--i, 0) * -1.7s) ease-in-out infinite alternate; }
.k-tide { animation: k-tide var(--t, 11s) calc(var(--i, 0) * -.8s) ease-in-out infinite alternate; }
.k-lean { animation: k-lean var(--t, 8s) calc(var(--i, 0) * -.6s) ease-in-out infinite alternate; }
.k-orbit { animation: k-spin var(--t, 160s) linear infinite; }
.k-glow { animation: k-glow var(--t, 6s) calc(var(--i, 0) * -.9s) ease-in-out infinite alternate; }
@keyframes k-fade { from { opacity: 0; } }
@keyframes k-settle { from { opacity: 0; transform: translateY(calc(var(--a, 1) * 14px)); } }
@keyframes k-unveil { from { clip-path: inset(0 100% 0 0); } to { clip-path: inset(0 0 0 0); } }
@keyframes k-drift { from { transform: translate(calc(var(--a, 1) * -5px), calc(var(--a, 1) * 3px)); } to { transform: translate(calc(var(--a, 1) * 5px), calc(var(--a, 1) * -3px)); } }
@keyframes k-tide { from { transform: translateX(calc(var(--a, 1) * -7px)); } to { transform: translateX(calc(var(--a, 1) * 7px)); } }
@keyframes k-lean { from { transform: rotate(calc(var(--a, 1) * -1.2deg)); } to { transform: rotate(calc(var(--a, 1) * 1.2deg)); } }
@keyframes k-glow { from { opacity: calc(1 - var(--a, 1) * .35); } }
/* Lettering */
.k-letters { display: inline; }
.k-word { display: inline-block; white-space: nowrap; }
.k-turn, .k-letters b { display: inline-block; font-weight: inherit; }
.k-letters b { transform-origin: 50% 100%; }
.k-label { font-size: 13px; font-weight: 700; }
/* Something to tap: a small nudge that invites a finger */
[data-poke] { cursor: pointer; }
.k-hint { transform-box: fill-box; transform-origin: 50% 50%; animation: k-tada 3.2s 1.6s infinite; }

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
  transform: translate(var(--yw-x), var(--yw-y)) rotate(calc(var(--yw-tilt, 0deg) * var(--yw-turn)));
  box-shadow: 0 0 0 var(--yw-edge, 0px) var(--yw-edge-ink, #fff), 0 4px 14px rgba(0, 0, 0, .3);
  animation: yw-deal .5s calc(var(--i) * 45ms) cubic-bezier(.2, 1.4, .4, 1) backwards; }
@keyframes yw-deal { from { opacity: 0; translate: 0 60px; scale: .6; } }
.yw-grid .yw-cell:hover { z-index: 2; scale: 1.06; }
.yw-grid .yw-cell:focus-visible { outline: 3px solid var(--yw-ink-now, #fff); outline-offset: 2px; }
.yw-grid .yw-scale { transform: scale(var(--yw-gs)); pointer-events: none; }
/* The backdrop may move, the thumbnails do not. */
.yw-grid .story, .yw-grid .story *, .yw-grid .story *::before, .yw-grid .story *::after {
  animation: none !important; transition: none !important; }
.yw-head { display: none; position: absolute; z-index: 2; left: 16px; right: 16px; top: 26px; margin: 0;
  font: 700 var(--yw-room-size, 22px)/1.1 var(--yw-room-font, system-ui, sans-serif); color: var(--yw-ink-now, #fff); }
.yw-grid .yw-head { display: block; }
.yw-back { display: none; position: absolute; left: 0; top: 0; }
.yw-grid .yw-back { display: block; transform: scale(var(--yw-s)); }
.yw-bit { position: absolute; width: 1px; height: 1px; overflow: visible; pointer-events: none; }
[data-poke]:focus-visible { outline: 3px solid var(--yw-ink-now, #fff); outline-offset: 3px; }
.yw-live { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
@media (prefers-reduced-motion: reduce) {
  .story, .story *, .story *::before, .story *::after, .gallery, .gallery *, .yw-grid .yw-cell {
    animation: none !important; transition: none !important; }
}
/* Elegant mood: the engine keeps quiet too. Straight, aligned thumbnails that fade in, a light heading. */
.yw-grid .yw-cell { border-radius: var(--yw-thumb, 4px); animation: yw-calm 1.1s calc(var(--i) * 90ms) ease-out backwards;
  transform: translate(var(--yw-x), var(--yw-y)); box-shadow: 0 0 0 var(--yw-edge, 0px) var(--yw-edge-ink, transparent), 0 6px 18px rgba(0, 0, 0, .14); }
.yw-grid .yw-cell:hover { scale: 1.02; }
@keyframes yw-calm { from { opacity: 0; } }
.yw-head { font-weight: var(--yw-room-weight, 400); }
.yw-bars { gap: 5px; }
.yw-bars i { height: 2px; background: color-mix(in srgb, currentColor 26%, transparent); }
.k-hint { animation: k-glow 3.4s 1.6s ease-in-out infinite alternate; }

.yw-share { position: absolute; z-index: 4; right: 12px; bottom: max(12px, env(safe-area-inset-bottom)); min-height: 44px;
  padding: 0 16px; border: 0; border-radius: var(--yw-radius, 22px); font: 600 14px/1 system-ui, sans-serif; cursor: pointer;
  color: var(--yw-share-ink, #111); background: var(--yw-share-bg, #fff); }
.yw-share:focus-visible { outline: 3px solid #1a73e8; outline-offset: 2px; }
.yw-share[aria-disabled="true"] { opacity: .7; cursor: progress; }
.yw-grid .yw-share { display: none; }
.yw-toast { position: absolute; z-index: 4; left: 12px; right: 12px; bottom: 68px; margin: 0; padding: 10px 14px;
  border-radius: 10px; font: 500 13px/1.35 system-ui, sans-serif; color: #fff; background: #111; }
.yw-toast:empty { display: none; }
/* Elegant mood: a thin outline in the story's own ink instead of a filled pill. */
#yw .yw-share { color: var(--yw-share-ink, var(--yw-ink-now, #fff)); background: var(--yw-share-bg, transparent);
  box-shadow: inset 0 0 0 1px currentColor; border-radius: var(--yw-radius, 22px); font-weight: 500; }

</style>
</head>
<body>
<main id="yw">
<!-- STORIES HERE -->
</main>
<script>window.YW_LABELS = {"share": "Share story", "working": "Rendering…", "saved": "PNG saved. Upload it to your story from there.", "failed": "Could not render this story.", "all": "All stories", "open": "Open story", "story": "Story", "memory": "From the AI's memory, not from logs", "player": "Year wrap stories"};</script>
<script>
/* Story engine: tap, hold, keys, pokes, progress and the preview grid. No network, no dependencies. */
(function () {
  'use strict';
  var L = window.YW_LABELS, root = document.documentElement, host = document.getElementById('yw');
  var stories = Array.prototype.slice.call(host.querySelectorAll('section.story'));
  var stills = stories.map(function (s) { return s.cloneNode(true); });   // the finished picture, for the PNG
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

  var gallery = host.querySelector('section.gallery');
  if (gallery) {   // the model's own backdrop for the last page
    make('div', 'yw-scale yw-back', frame).appendChild(gallery);
    head.textContent = gallery.getAttribute('data-title') || L.all;
  }

  var cells = stories.map(function (story) {
    var cell = make('div', 'yw-cell', frame);
    make('div', 'yw-scale', cell).appendChild(story);
    return cell;
  });
  var fills = cells.concat([0]).map(function () { return make('b', '', make('i', '', bars)); });

  // <b data-count>1,284</b> counts up when the story opens. The markup already holds the final text.
  var counts = stories.map(function (story) {
    return Array.prototype.map.call(story.querySelectorAll('[data-count]'), function (el) {
      var text = el.textContent, digits = text.replace(/[^0-9]/g, '');
      return { el: el, text: text, to: /^[0-9][0-9.,]*$/.test(text.trim()) ? Number(digits) : 0, sep: (/[.,]/.exec(text) || [''])[0] };
    });
  });

  function count(i, part) {
    counts[i].forEach(function (c) {
      var n = String(Math.round(c.to * (1 - Math.pow(1 - part, 3))));
      c.el.textContent = part >= 1 || !c.to ? c.text : n.replace(/\B(?=(\d{3})+$)/g, c.sep);
    });
  }

  // [data-poke] steps through data-poked="1", "2"… and back. The story carries the same value for CSS.
  function poke(el) {
    var story = el.closest('.story'), step = (Number(el.getAttribute('data-poked')) || 0) + 1;
    if (step > (Number(el.getAttribute('data-steps')) || 1)) { step = 0; }
    [el, story].forEach(function (x) {
      if (step) { x.setAttribute('data-poked', step); } else { x.removeAttribute('data-poked'); }
    });
    if (el.hasAttribute('data-burst') && !calm.matches) { burst(el, el.getAttribute('data-burst')); }
    spent = Math.min(spent, length(now) * 0.35);
  }

  function burst(el, ref) {
    var layer = el.closest('.yw-scale'), at = el.getBoundingClientRect(), box = layer.getBoundingClientRect(), k = box.width / 360;
    for (var i = 0; i < 16; i++) {
      var bit = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), use = document.createElementNS('http://www.w3.org/2000/svg', 'use');
      bit.setAttribute('class', 'yw-bit');
      bit.style.left = (at.left + at.width / 2 - box.left) / k + 'px';
      bit.style.top = (at.top + at.height / 2 - box.top) / k + 'px';
      use.setAttribute('href', ref);
      bit.appendChild(use);
      layer.appendChild(bit);
      var a = Math.PI * 2 * i / 16 + Math.random(), r = 90 + Math.random() * 120, x = Math.cos(a) * r, y = Math.sin(a) * r;
      var turn = 'rotate(' + Math.round(Math.random() * 720 - 360) + 'deg)', size = 0.35 + Math.random() * 0.4;
      bit.animate([{ transform: 'translate(0,0) scale(.1)' },
        { transform: 'translate(' + x + 'px,' + (y - 50) + 'px) ' + turn + ' scale(' + size + ')', offset: 0.5 },
        { transform: 'translate(' + x * 1.25 + 'px,' + (y + 330) + 'px) ' + turn + ' scale(' + size + ')' }],
      { duration: 1300 + Math.random() * 600, easing: 'cubic-bezier(.2,.7,.5,1)' }).onfinish = (function (b) { return function () { b.remove(); }; })(bit);
    }
  }

  function reset() {
    host.querySelectorAll('[data-poked]').forEach(function (el) { el.removeAttribute('data-poked'); });
    host.querySelectorAll('.yw-bit').forEach(function (el) { el.remove(); });
  }

  host.querySelectorAll('[data-poke]').forEach(function (el) {
    el.setAttribute('role', 'button');
    el.setAttribute('tabindex', '0');
    el.setAttribute('aria-label', el.getAttribute('data-poke'));
  });

  function name(i) {
    return stories[i].getAttribute('data-title') || L.story + ' ' + (i + 1);
  }

  function length(i) {
    return Math.max(2500, Number(stories[i].getAttribute('data-duration')) || 7000);
  }

  function layout() {
    var desk = innerWidth > 560 && innerHeight > 480, room = desk ? 48 : 0;
    var s = Math.min((innerWidth - room) / 360, (innerHeight - room) / 640, desk ? 1.4 : 9);
    var w = 360 * s, h = 640 * s, top = 66, pad = 14, gap = 10, best = 0, cols = 1;
    for (var c = 1; c <= last; c++) {
      var rows = Math.ceil(last / c);
      var cw = Math.min((w - pad * 2 - gap * (c - 1)) / c, ((h - top - pad - gap * (rows - 1)) / rows) * 9 / 16);
      if (cw > best) { best = cw; cols = c; }
    }
    root.classList.toggle('yw-desk', desk);
    var set = { w: w + 'px', h: h + 'px', s: s, gw: best + 'px', gh: best * 16 / 9 + 'px', gs: best / 360 };
    Object.keys(set).forEach(function (k) { frame.style.setProperty('--yw-' + k, set[k]); });
    var used = Math.ceil(last / cols), tall = best * 16 / 9, down = top + Math.max(0, h - top - pad - used * tall - (used - 1) * gap) / 2;
    cells.forEach(function (cell, i) {
      var row = Math.floor(i / cols), here = row === used - 1 ? last - row * cols : cols;   // a short last row sits in the middle
      cell.style.setProperty('--yw-x', (w - here * best - (here - 1) * gap) / 2 + (i % cols) * (best + gap) + 'px');
      cell.style.setProperty('--yw-y', down + row * (tall + gap) + 'px');
      cell.style.setProperty('--yw-turn', [-1, 0.7, -0.5, 1][i % 4]);
      cell.style.setProperty('--i', i);
    });
  }

  function paint(part) {
    fills.forEach(function (b, i) {
      b.style.transform = 'scaleX(' + (i < now ? 1 : i > now ? 0 : part) + ')';
    });
  }

  function go(to, focus) {
    if (now < last) { count(now, 1); }
    now = Math.max(0, Math.min(last, to));
    spent = 0;
    reset();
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
    if (!grid && !calm.matches) { count(now, 0); }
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
      if (spent >= length(now)) { go(now + 1); } else {
        paint(spent / length(now));
        if (spent < 1400) { count(now, Math.min(1, spent / 1200)); }
      }
    }
    requestAnimationFrame(run);
  }

  var press = null;
  frame.addEventListener('pointerdown', function (e) {
    if (e.button || e.target.closest('button') || now === last) { return; }
    press = { x: e.clientX, y: e.clientY, at: e.timeStamp, id: e.pointerId, poke: e.target.closest('[data-poke]') };
    hold('press', true);
  });
  addEventListener('pointerup', function (e) {
    if (!press || press.id !== e.pointerId) { return; }
    var p = press, box = frame.getBoundingClientRect();
    press = null;
    hold('press', false);
    if (e.timeStamp - p.at > 280 || Math.abs(e.clientX - p.x) + Math.abs(e.clientY - p.y) > 24) { return; }
    if (p.poke) { poke(p.poke); return; }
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
    else if ((e.key === 'Enter' || e.key === ' ') && now < last && e.target.closest && e.target.closest('[data-poke]')) { poke(e.target.closest('[data-poke]')); }
    else if (e.key === ' ' && !button) { hold('key', !holds.key); }
    else { return; }
    e.preventDefault();
  });
  document.addEventListener('visibilitychange', function () { hold('hidden', document.hidden); });
  addEventListener('resize', layout);

  window.YW = { stories: stories, stills: stills, frame: frame, hold: hold, go: go, index: function () { return now; } };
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
    var shared = document.querySelector('#yw > svg.shared');
    if (shared) { box.appendChild(shared.cloneNode(true)); }
    box.appendChild(YW.stills[i].cloneNode(true));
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
