// Open a local page in headless Chrome and test, photograph or print it.
// node shot.mjs PAGE.html JOBS.json   JOBS: [{w,h,dpr,js,now,out,full,sel,pdf,url}]  url: a live page instead of PAGE.html, sel: photograph one element, pdf: print to this file
import { spawn } from 'node:child_process'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
const [, , page, jobsFile] = process.argv, jobs = JSON.parse(fs.readFileSync(jobsFile, 'utf8'));
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'shot-'));
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--hide-scrollbars', '--remote-debugging-port=0', `--user-data-dir=${dir}`, 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
const wsUrl = await new Promise((ok, no) => { let b = ''; chrome.stderr.on('data', d => { b += d; const m = b.match(/ws:\/\/\S+/); if (m) ok(m[0]); }); setTimeout(() => no(new Error('chrome start timeout')), 20000).unref(); });
const port = new URL(wsUrl).port, sleep = ms => new Promise(r => setTimeout(r, ms));
const top = new WebSocket(wsUrl); await new Promise(r => { top.onopen = r; }); let tn = 0; const tw = new Map(); top.onmessage = e => { const m = JSON.parse(e.data); tw.get(m.id)?.(m); };
const openWindow = () => new Promise(r => { tw.set(++tn, m => r(m.result.targetId)); top.send(JSON.stringify({ id: tn, method: 'Target.createTarget', params: { url: 'about:blank', newWindow: true } })); });
async function run(job) {
  const tid = await openWindow(), ws = new WebSocket(`ws://127.0.0.1:${port}/devtools/page/${tid}`);
  await new Promise(r => { ws.onopen = r; }); let id = 0; const wait = new Map(), logs = []; let loaded;
  const load = new Promise(r => { loaded = r; });
  ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id) { wait.get(m.id)(m); wait.delete(m.id); } else if (m.method === 'Runtime.exceptionThrown') logs.push('EXC ' + (m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text)); else if (m.method === 'Runtime.consoleAPICalled') logs.push(m.params.type + ' ' + m.params.args.map(a => a.value ?? a.description).join(' ')); else if (m.method === 'Page.loadEventFired') loaded(); };
  const send = (method, params = {}) => new Promise(r => { wait.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
  await send('Page.enable'); await send('Runtime.enable'); await send('Emulation.setFocusEmulationEnabled', { enabled: true });
  await send('Emulation.setDeviceMetricsOverride', { width: job.w, height: job.h || 900, deviceScaleFactor: job.dpr || 1.5, mobile: job.w < 600 });
  if (job.now) await send('Page.addScriptToEvaluateOnNewDocument', { source: `{const R=Date,off=new R('${job.now}T12:00:00').getTime()-R.now();globalThis.Date=class extends R{constructor(...a){a.length?super(...a):super(R.now()+off)}static now(){return R.now()+off}}}` });
  await send('Page.navigate', { url: job.url || 'file://' + encodeURI(path.resolve(page)) }); await load; await sleep(job.wait ?? 1400);
  let value; if (job.js) { const r = await send('Runtime.evaluate', { expression: `(async()=>{${job.js}})()`, awaitPromise: true, returnByValue: true, userGesture: true }); value = r.result.exceptionDetails ? 'JS ERROR ' + r.result.exceptionDetails.exception?.description : r.result.result.value; await sleep(job.after ?? 1200); }
  if (job.pdf) { const r = await send('Page.printToPDF', { printBackground: true, preferCSSPageSize: true, marginTop: 0, marginBottom: 0, marginLeft: 0, marginRight: 0 }); fs.writeFileSync(job.pdf, Buffer.from(r.result.data, 'base64')); }
  if (job.out) {
    const box = job.sel && (await send('Runtime.evaluate', { returnByValue: true, expression: `(()=>{const b=document.querySelector(${JSON.stringify(job.sel)}).getBoundingClientRect();const p=${job.pad || 0};return {x:b.x+scrollX-p,y:b.y+scrollY-p,width:b.width+2*p,height:Math.min(b.height,${job.max || 6000})+2*p,scale:1}})()` })).result.result.value;
    const m = (await send('Page.getLayoutMetrics')).result.cssContentSize, clip = box || (job.full ? { x: 0, y: 0, width: job.w, height: Math.min(m.height, job.max || 6000), scale: 1 } : undefined);
    const s = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: !!(job.full || box), clip }); fs.writeFileSync(job.out, Buffer.from(s.result.data, 'base64'));
    if (m.width > job.w) logs.push(`OVERFLOW ${m.width} > ${job.w}`);
  }
  ws.close(); return { name: job.name || job.out, value, logs };
}
try { for (const r of await Promise.all(jobs.map(run))) console.log(JSON.stringify(r)); } finally { chrome.kill(); await sleep(300); fs.rmSync(dir, { recursive: true, force: true }); }
