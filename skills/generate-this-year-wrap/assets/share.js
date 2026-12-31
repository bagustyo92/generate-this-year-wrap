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
