// Real-browser check of the demo wraps. Needs Node 22+ and Chrome or Chromium, no packages.
//   node tests/browser_check.mjs [output folder]      CHROME=/path/to/chrome to override
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = resolve(fileURLToPath(import.meta.url), '../..');
const out = resolve(process.argv[2] || join(root, 'demo/screenshots'));
mkdirSync(out, { recursive: true });
const chrome = [process.env.CHROME, '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome',
  '/usr/bin/chromium', 'C:/Program Files/Google/Chrome/Application/chrome.exe'].find((p) => p && existsSync(p));
if (!chrome) { console.error('No Chrome found, set CHROME.'); process.exit(2); }

const temp = mkdtempSync(join(tmpdir(), 'yw-browser-'));
const proc = spawn(chrome, ['--headless=new', '--remote-debugging-port=0', '--user-data-dir=' + join(temp, 'profile'),
  '--no-first-run', '--no-default-browser-check', '--disable-background-networking', '--hide-scrollbars', 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((ok) => setTimeout(ok, ms));
let failed = 0;
const check = (ok, label) => { console.log((ok ? 'ok    ' : 'FAIL  ') + label); if (!ok) { failed++; } };

async function port() {
  for (let i = 0; i < 100; i++) {
    try { return readFileSync(join(temp, 'profile/DevToolsActivePort'), 'utf8').split('\n')[0]; } catch { await sleep(100); }
  }
  throw new Error('Chrome did not start');
}

async function open(base, view, media) {
  const info = await (await fetch(base + '/json/new?about:blank', { method: 'PUT' })).json();
  const ws = new WebSocket(info.webSocketDebuggerUrl);
  await new Promise((ok, no) => { ws.onopen = ok; ws.onerror = no; });
  let id = 0;
  const wait = new Map(), page = { requests: [], errors: [] };
  ws.onmessage = (m) => {
    const d = JSON.parse(m.data);
    if (d.id) { const w = wait.get(d.id); wait.delete(d.id); d.error ? w.no(new Error(d.error.message)) : w.ok(d.result); }
    if (d.method === 'Network.requestWillBeSent') { page.requests.push(d.params.request.url); }
    if (d.method === 'Runtime.exceptionThrown') { page.errors.push(d.params.exceptionDetails.text); }
    if (d.method === 'Log.entryAdded' && d.params.entry.level === 'error') { page.errors.push(d.params.entry.text); }
  };
  page.send = (method, params = {}) => new Promise((ok, no) => { wait.set(++id, { ok, no }); ws.send(JSON.stringify({ id, method, params })); });
  page.eval = async (expression) => {
    const r = await page.send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true, userGesture: true });
    if (r.exceptionDetails) { throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); }
    return r.result.value;
  };
  page.shot = async (name) => writeFileSync(join(out, name), Buffer.from((await page.send('Page.captureScreenshot')).data, 'base64'));
  page.mouse = (type, x, y) => page.send('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1 });
  page.tap = async (fx, fy, held = 40) => {
    const b = await page.eval('(()=>{const r=YW.frame.getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()');
    const x = b[0] + b[2] * fx, y = b[1] + b[3] * fy;
    await page.mouse('mousePressed', x, y); await sleep(held); await page.mouse('mouseReleased', x, y);
  };
  page.key = async (key) => { for (const type of ['keyDown', 'keyUp']) { await page.send('Input.dispatchKeyEvent', { type, key, code: key }); } };
  page.bar = () => page.eval('Number(/scaleX\\(([^)]+)/.exec(document.querySelectorAll(".yw-bars b")[YW.index()].style.transform)[1])');
  page.close = () => ws.close();
  for (const d of ['Page', 'Runtime', 'Network', 'Log']) { await page.send(d + '.enable'); }
  await page.send('Emulation.setFocusEmulationEnabled', { enabled: true });
  await page.send('Emulation.setDeviceMetricsOverride', { ...view, mobile: view.width < 500 });
  await page.send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: media || 'no-preference' }] });
  page.go = async (file) => { await page.send('Page.navigate', { url: pathToFileURL(file).href }); await sleep(700); };
  return page;
}

const pngSize = (buf) => [buf.readUInt32BE(16), buf.readUInt32BE(20)];

async function scenario(base, kind, size) {
  const tag = `${kind} ${size}`, view = size === 'phone' ? { width: 390, height: 844, deviceScaleFactor: 2 } : { width: 1280, height: 860, deviceScaleFactor: 1 };
  const page = await open(base, view);
  await page.go(join(root, `demo/wrap-${kind}.html`));
  const count = await page.eval('YW.stories.length');
  await page.tap(0.8, 0.4); check(await page.eval('YW.index()') === 1, `${tag}: tap right goes on`);
  await page.tap(0.1, 0.4); check(await page.eval('YW.index()') === 0, `${tag}: tap left goes back`);
  await page.key('ArrowRight'); await page.key('ArrowRight'); await page.key('ArrowLeft');
  check(await page.eval('YW.index()') === 1, `${tag}: keyboard arrows`);
  const t0 = await page.bar(); await sleep(300);
  check(await page.bar() > t0, `${tag}: progress runs`);
  const box = await page.eval('(()=>{const r=YW.frame.getBoundingClientRect();return [r.left+r.width*.8,r.top+r.height*.4,r.width/r.height]})()');
  check(Math.abs(box[2] - 9 / 16) < 0.002, `${tag}: frame is 9:16`);
  await page.mouse('mousePressed', box[0], box[1]); await sleep(120);
  const held = await page.bar(); await sleep(900);
  const still = await page.bar(), paused = await page.eval('document.documentElement.classList.contains("yw-paused")');
  await page.mouse('mouseReleased', box[0], box[1]); await sleep(250);
  check(held === still && paused, `${tag}: hold pauses`);
  check(await page.eval('YW.index()') === 1 && await page.bar() > still, `${tag}: release resumes on the same story`);
  await page.eval('document.getAnimations().forEach(a=>a.finish())');
  // Every story: nothing readable may leave the canvas or sit under the share button.
  for (let i = 0; i < count; i++) {
    await page.eval(`YW.go(${i}); YW.hold('test', true); document.getAnimations().forEach(a=>a.finish())`);
    const spill = await page.eval(`(()=>{const s=YW.stories[${i}],b=s.getBoundingClientRect(),k=b.width/360,bad=[];
      const w=document.createTreeWalker(s,NodeFilter.SHOW_TEXT);while(w.nextNode()){if(!w.currentNode.data.trim())continue;
      const r=document.createRange();r.selectNodeContents(w.currentNode);for(const q of r.getClientRects()){
      if(q.left<b.left-1||q.right>b.right+1||q.top<b.top+20*k||q.bottom>b.bottom-60*k)bad.push(w.currentNode.data.trim().slice(0,30));}}return bad})()`);
    check(!spill.length, `${tag}: story ${i + 1} text inside the safe area ${spill.join(' | ')}`);
    await page.shot(`${kind}-${size}-${String(i + 1).padStart(2, '0')}.png`);
  }
  await page.eval("YW.hold('test', false)");
  await page.key('End'); await sleep(200);
  const grid = await page.eval(`(()=>{const f=YW.frame.getBoundingClientRect();const c=[...document.querySelectorAll('.yw-cell')].map(x=>x.getBoundingClientRect());
    return {n:c.length,fit:c.every(r=>r.width>40&&r.left>=f.left-1&&r.right<=f.right+1&&r.bottom<=f.bottom+1)}})()`);
  check(grid.n === count && grid.fit, `${tag}: last page shows all ${count} stories at once`);
  await page.shot(`${kind}-${size}-grid.png`);
  const at = await page.eval('(()=>{const r=document.querySelectorAll(".yw-cell")[3].getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()');
  await page.mouse('mousePressed', ...at); await page.mouse('mouseReleased', ...at);
  check(await page.eval('YW.index()') === 3, `${tag}: tapping a preview opens it`);
  await page.key('End'); await page.key('Enter');
  check(await page.eval('YW.index()') === 0, `${tag}: preview opens from the keyboard`);

  const buttons = await page.eval('document.querySelectorAll("[data-yw-share]").length');
  if (kind === 'work') {
    check(buttons === 0 && !/share/i.test(readFileSync(join(root, 'demo/wrap-work.html'), 'utf8')), `${tag}: no share button or code`);
  } else {
    let visible = 0;
    for (let i = 0; i < count; i++) {
      visible += await page.eval(`YW.go(${i}),document.querySelector('[data-yw-share]').getClientRects().length`);
    }
    check(visible === count, `${tag}: share button on every story`);
    const pick = size === 'phone' ? 3 : 5;   // the download folder is shared by all tabs
    await page.eval(`YW.go(${pick})`);
    const folder = join(temp, 'downloads'); mkdirSync(folder, { recursive: true });
    await page.send('Page.setDownloadBehavior', { behavior: 'allow', downloadPath: folder });
    await page.eval("Object.defineProperty(navigator,'canShare',{value:undefined,configurable:true});document.querySelector('[data-yw-share]').click()");
    let file; for (let i = 0; i < 60 && !file; i++) { await sleep(100); file = readdirSync(folder).find((f) => f === `year-wrap-${pick + 1}.png`); }
    const png = file ? readFileSync(join(folder, file)) : Buffer.alloc(24);
    check(file && pngSize(png).join('x') === '1080x1920', `${tag}: no share support, so a PNG downloads (${file}, ${pngSize(png).join('x')})`);
    if (file && size === 'phone') { writeFileSync(join(out, 'personal-shared-story-4.png'), png); }
    await page.eval(`window.got=null;navigator.canShare=()=>true;Object.defineProperty(navigator,'canShare',{value:()=>true,configurable:true});
      Object.defineProperty(navigator,'share',{value:(d)=>{window.got=[d.files[0].type,d.files[0].size];return Promise.resolve()},configurable:true});
      setTimeout(()=>document.querySelector('[data-yw-share]').click(),100)`);
    await sleep(1200);
    const got = await page.eval('window.got');
    check(got && got[0] === 'image/png' && got[1] > 5000, `${tag}: share sheet receives a PNG file`);
    const blank = await page.eval(`(async()=>{const o=[];for(let i=0;i<${count};i++){const b=await createImageBitmap(await YW.render(i));const c=new OffscreenCanvas(90,160),x=c.getContext('2d');
      x.drawImage(b,0,0,90,160);const d=x.getImageData(0,0,90,160).data,s=new Set();for(let p=0;p<d.length;p+=16)s.add(d[p]>>4<<8|d[p+1]>>4<<4|d[p+2]>>4);if(b.width!==1080||b.height!==1920||s.size<6)o.push(i+1)}return o})()`);
    check(!blank.length, `${tag}: all ${count} PNGs are 1080x1920 and not blank ${blank}`);
  }
  check(page.requests.every((u) => /^(file|data|blob|about):/.test(u)), `${tag}: no network requests`);
  check(!page.errors.length, `${tag}: no console errors ${page.errors.join(' | ')}`);
  page.close();
}

async function calm(base) {
  const page = await open(base, { width: 390, height: 844, deviceScaleFactor: 1 }, 'reduce');
  await page.go(join(root, 'demo/wrap-personal.html'));
  await page.key('ArrowRight'); await sleep(300);
  const moving = await page.eval('document.getAnimations().length');
  check(moving === 0 && await page.bar() === 1, 'reduced motion: no animations and no auto-advance');
  page.close();
}

try {
  const base = 'http://127.0.0.1:' + await port();
  await Promise.all([scenario(base, 'personal', 'phone'), scenario(base, 'personal', 'desktop'), scenario(base, 'work', 'phone'),
    scenario(base, 'work', 'desktop'), calm(base)]);
} catch (err) { console.error(err); failed++; }
proc.kill();
await sleep(400);
rmSync(temp, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
console.log(failed ? `${failed} failed` : 'all passed');
process.exit(failed ? 1 : 0);
