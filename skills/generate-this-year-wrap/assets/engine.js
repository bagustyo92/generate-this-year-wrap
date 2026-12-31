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
