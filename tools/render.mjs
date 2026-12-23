// Renders the #x element of each page to a transparent PNG with headless Edge.
// node render.mjs jobs.json  ->  jobs: [{ url, out, width }], writes sizes back into the same file.
import { spawn } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const file = process.argv[2];
const jobs = JSON.parse(readFileSync(file, 'utf8'));
const port = 9340;
const edge = spawn(
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run', `--remote-debugging-port=${port}`,
    `--user-data-dir=${mkdtempSync(join(tmpdir(), 'render-'))}`, 'about:blank'],
  { stdio: 'ignore' },
);
const sleep = (ms) => new Promise((done) => setTimeout(done, ms));

try {
  let target;
  for (let i = 0; i < 50 && !target; i++) {
    await sleep(300);
    target = await fetch(`http://127.0.0.1:${port}/json`).then((r) => r.json())
      .then((list) => list.find((t) => t.type === 'page'), () => undefined);
  }
  const socket = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((done) => socket.addEventListener('open', done, { once: true }));
  let id = 0;
  const waiting = new Map();
  socket.addEventListener('message', ({ data }) => {
    const message = JSON.parse(data);
    waiting.get(message.id)?.(message);
  });
  const send = (method, params = {}) =>
    new Promise((done) => {
      waiting.set(++id, done);
      socket.send(JSON.stringify({ id, method, params }));
    });
  const run = async (expression) =>
    (await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })).result.result.value;

  await send('Emulation.setDefaultBackgroundColorOverride', { color: { r: 0, g: 0, b: 0, a: 0 } });
  for (const job of jobs) {
    await send('Emulation.setDeviceMetricsOverride', { width: job.width, height: 900, deviceScaleFactor: 2, mobile: false });
    await send('Page.navigate', { url: job.url });
    await sleep(250);
    const size = await run(`new Promise((done) => {
      const ready = async () => {
        await document.fonts.ready;
        await Promise.all([...document.images].map((i) => i.decode().catch(() => {})));
        const r = document.getElementById('x').getBoundingClientRect();
        done({ w: Math.ceil(r.width), h: Math.ceil(r.height) });
      };
      document.readyState === 'complete' ? ready() : addEventListener('load', ready);
    })`);
    await sleep(150);
    const { result } = await send('Page.captureScreenshot', {
      format: 'png', captureBeyondViewport: true, clip: { x: 0, y: 0, width: size.w, height: size.h, scale: 1 },
    });
    writeFileSync(job.out, Buffer.from(result.data, 'base64'));
    Object.assign(job, size);
  }
  writeFileSync(file, JSON.stringify(jobs));
  socket.close();
} finally {
  edge.kill();
}
