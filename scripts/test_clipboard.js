#!/usr/bin/env node
/**
 * test_clipboard.js — end-to-end check of a "公众号一键复制版.html" page in headless Edge/Chrome via CDP.
 *
 * Verifies (real browser, real clipboard):
 *   1. page loads; #wx-article has N <img> that are all data:image/jpeg and decoded ok; no horizontal overflow
 *   2. clicking #btn-copy succeeds (status shows success) and the clipboard's text/html
 *      - contains N <img> and N base64 JPEG payloads
 *      - has inline styles on blocks, and NO <style>/<script>/class=/id=/position:/transform:/var(--/
 *        linear-gradient/display:flex/display:grid
 *      - text/plain is non-empty
 *   3. #btn-title and #btn-summary copy the exact title / summary text
 *   4. #btn-select selects the article text + N images
 *
 * Requirements: Node >= 22 (native fetch + WebSocket), Microsoft Edge or Google Chrome installed.
 * Usage:
 *   node test_clipboard.js --page "D:\path\公众号一键复制版.html"
 *   node test_clipboard.js --page ./公众号一键复制版.html --browser "C:\...\msedge.exe" --port 9333
 * Exit code 0 = all passed, 1 = at least one check failed.
 */
'use strict';
const { spawn, execFileSync } = require('child_process');
const path = require('path');
const fs = require('fs');
const os = require('os');
const { pathToFileURL } = require('url');

function parseArgs(argv) {
  const out = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith('--')) {
      const key = a.slice(2);
      const val = argv[i + 1] && !argv[i + 1].startsWith('--') ? argv[++i] : 'true';
      out[key] = val;
    }
  }
  return out;
}

function findBrowser(explicit) {
  const candidates = [
    explicit,
    process.env.CDP_BROWSER,
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
    '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser', '/usr/bin/microsoft-edge',
  ].filter(Boolean);
  for (const c of candidates) {
    if (fs.existsSync(c)) return c;
  }
  throw new Error('No Edge/Chrome found. Pass --browser <exe> or set CDP_BROWSER.');
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (!args.page) throw new Error('Missing --page <path to 公众号一键复制版.html>');
  const pagePath = path.resolve(args.page);
  if (!fs.existsSync(pagePath)) throw new Error('Page not found: ' + pagePath);
  const browser = findBrowser(args.browser);
  const port = Number(args.port || 9333) + Math.floor(Math.random() * 200);
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'wx-cdp-'));
  const pageUrl = pathToFileURL(pagePath).href;

  const proc = spawn(browser, [
    '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
    `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, '--window-size=1280,900',
    'about:blank',
  ], { stdio: 'ignore' });

  let targets = null;
  for (let i = 0; i < 60; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${port}/json/list`);
      targets = await r.json();
      if (targets.some((t) => t.type === 'page')) break;
    } catch (e) { /* not up yet */ }
    await sleep(250);
  }
  if (!targets || !targets.some((t) => t.type === 'page')) {
    try { proc.kill(); } catch (e) {}
    throw new Error('CDP endpoint did not start on port ' + port);
  }
  const page = targets.find((t) => t.type === 'page');
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });

  let id = 0;
  const pending = new Map();
  ws.onmessage = (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.id && pending.has(msg.id)) {
      const { res, rej } = pending.get(msg.id);
      pending.delete(msg.id);
      msg.error ? rej(new Error(JSON.stringify(msg.error))) : res(msg.result);
    }
  };
  const send = (method, params = {}) => new Promise((res, rej) => {
    const mid = ++id;
    pending.set(mid, { res, rej });
    ws.send(JSON.stringify({ id: mid, method, params }));
  });
  const evaluate = async (expression, userGesture = true) => {
    const r = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true, userGesture });
    if (r.exceptionDetails) throw new Error('JS exception: ' + JSON.stringify(r.exceptionDetails).slice(0, 600));
    return r.result.value;
  };

  const checks = [];
  const check = (name, ok, detail = '') => {
    checks.push({ name, ok: !!ok, detail });
    console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail ? '  — ' + detail : ''}`);
  };

  try {
    await send('Browser.grantPermissions', { permissions: ['clipboardReadWrite', 'clipboardSanitizedWrite'] }).catch(() => {});
    await send('Page.enable');
    await send('Runtime.enable');
    await send('Emulation.setFocusEmulationEnabled', { enabled: true });
    await send('Page.bringToFront');
    await send('Page.navigate', { url: pageUrl });
    let ready = '';
    for (let i = 0; i < 80; i++) {
      await sleep(250);
      ready = await evaluate('document.readyState + "|" + !!document.getElementById("btn-copy")', false).catch(() => '');
      if (ready === 'complete|true') break;
    }
    await send('Page.bringToFront');
    await sleep(600);
    check('page ready (#btn-copy exists)', ready === 'complete|true', ready);

    const info = JSON.parse(await evaluate(`JSON.stringify({
      focus: document.hasFocus(),
      imgs: document.querySelectorAll('#wx-article img').length,
      allData: Array.from(document.querySelectorAll('#wx-article img')).every(i => i.src.startsWith('data:image/')),
      loaded: Array.from(document.querySelectorAll('#wx-article img')).every(i => i.complete && i.naturalWidth > 0),
      imgCountInBtn: (document.getElementById('btn-copy').textContent.match(/\\d+/) || [''])[0],
      scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth,
      title: (document.getElementById('title-text') || {}).textContent || '',
      summary: (document.getElementById('summary-text') || {}).textContent || ''
    })`, false));
    const N = info.imgs;
    check('article has images', N > 0, `${N} imgs`);
    check('all images are embedded data URIs', info.allData);
    check('all images decoded in browser', info.loaded);
    check('button shows image count', String(N) === String(info.imgCountInBtn), `btn="${info.imgCountInBtn}" imgs=${N}`);
    check('no horizontal overflow at 1280px', info.scrollW <= info.innerW + 1, `scrollW=${info.scrollW} innerW=${info.innerW}`);
    if (!info.focus) console.log('WARN  document.hasFocus() is false — clipboard may be flaky in some environments');

    // 1) one-click copy
    await evaluate('document.getElementById("btn-copy").click()', true);
    await sleep(1800);
    const status = JSON.parse(await evaluate(`JSON.stringify({cls: document.getElementById('status').className, text: document.getElementById('status').textContent})`, false));
    check('copy button reports success', /\bshow\b/.test(status.cls) && !/\bwarn\b/.test(status.cls) && /已复制/.test(status.text), status.text.slice(0, 60));

    const clip = JSON.parse(await evaluate(`(async () => {
      const items = await navigator.clipboard.read();
      const out = {};
      for (const it of items) {
        if (it.types.includes('text/html')) {
          const t = await (await it.getType('text/html')).text();
          out.htmlLen = t.length;
          out.imgTags = (t.match(/<img\\b/g) || []).length;
          out.dataImgs = (t.match(/src="data:image\\/jpeg;base64,/g) || []).length;
          out.hasStyleTag = /<style[\\s>]/i.test(t);
          out.hasScript = /<script[\\s>]/i.test(t);
          out.hasClass = /\\sclass\\s*=/i.test(t);
          out.hasId = /\\sid\\s*=/i.test(t);
          out.hasPosition = /position\\s*:/i.test(t);
          out.hasTransform = /(^|[;{"\\s])transform\\s*:/i.test(t);
          out.transformSamples = (t.match(/.{0,25}transform.{0,35}/g) || []).slice(0, 3);
          out.hasVar = /var\\(--/i.test(t);
          out.hasGradient = /linear-gradient/i.test(t);
          out.hasFlexGrid = /display\\s*:\\s*(flex|grid)/i.test(t);
          out.nakedTags = (t.match(/<(?:p|section)\\b(?![^>]*\\bstyle=)[^>]*>/g) || []).slice(0, 3);
          out.styledSections = (t.match(/<section[^>]*style="/g) || []).length;
          out.start = t.slice(0, 200);
        }
        if (it.types.includes('text/plain')) {
          const t = await (await it.getType('text/plain')).text();
          out.textLen = t.length;
          out.textStart = t.slice(0, 80);
        }
      }
      return JSON.stringify(out);
    })()`, true));
    check('clipboard text/html present', clip.htmlLen > 0, `${clip.htmlLen} chars`);
    check('clipboard html has all <img>', clip.imgTags === N, `imgs=${clip.imgTags}/${N}`);
    check('clipboard html embeds all jpeg payloads', clip.dataImgs === N, `dataImgs=${clip.dataImgs}/${N}`);
    check('no <style> in clipboard html', !clip.hasStyleTag);
    check('no <script> in clipboard html', !clip.hasScript);
    check('no class= in clipboard html', !clip.hasClass);
    check('no id= in clipboard html', !clip.hasId);
    check('no position: in clipboard html', !clip.hasPosition);
    check('no transform: in clipboard html', !clip.hasTransform, clip.hasTransform ? JSON.stringify(clip.transformSamples) : '');
    check('no var(--) in clipboard html', !clip.hasVar);
    check('no linear-gradient in clipboard html', !clip.hasGradient);
    check('no display:flex/grid in clipboard html', !clip.hasFlexGrid);
    check('every p/section carries inline style', clip.nakedTags.length === 0, clip.nakedTags.join(' '));
    check('clipboard text/plain present', clip.textLen > 50, `${clip.textLen} chars`);

    // 2) title + summary buttons
    await evaluate('document.getElementById("btn-title").click()', true);
    await sleep(700);
    const titleClip = await evaluate('navigator.clipboard.readText()', true);
    check('title button copies exact title', titleClip === info.title.trim(), titleClip.slice(0, 40));
    await evaluate('document.getElementById("btn-summary").click()', true);
    await sleep(700);
    const sumClip = await evaluate('navigator.clipboard.readText()', true);
    check('summary button copies exact summary', sumClip === info.summary.trim(), sumClip.slice(0, 40));

    // 3) select-only fallback
    await evaluate('document.getElementById("btn-select").click()', true);
    await sleep(300);
    const sel = JSON.parse(await evaluate(`JSON.stringify({
      selLen: String(window.getSelection()).length,
      selImgs: window.getSelection().rangeCount ? window.getSelection().getRangeAt(0).cloneContents().querySelectorAll('img').length : 0
    })`, false));
    check('select-only selects article text', sel.selLen > 200, `${sel.selLen} chars`);
    check('select-only includes all images', sel.selImgs === N, `${sel.selImgs}/${N}`);
  } finally {
    try { ws.close(); } catch (e) {}
    try { execFileSync('taskkill', ['/PID', String(proc.pid), '/T', '/F'], { stdio: 'ignore' }); } catch (e) { try { proc.kill(); } catch (e2) {} }
    await sleep(400);
    try { fs.rmSync(profile, { recursive: true, force: true }); } catch (e) {}
  }

  const failed = checks.filter((c) => !c.ok);
  console.log(`\n${checks.length - failed.length}/${checks.length} checks passed` + (failed.length ? ` — FAILED: ${failed.map((c) => c.name).join('; ')}` : ' — ALL PASSED'));
  if (failed.length) process.exit(1);
}

main().then(() => process.exit(0)).catch((e) => { console.error('FAILED:', e.message || e); process.exit(1); });
