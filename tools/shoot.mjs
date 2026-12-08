// 通过 Chrome DevTools Protocol 截图（支持整页）
// 用法: node tools/shoot.mjs <url> <out.png> [width] [height] [full=1] [waitMs]
import fs from "node:fs";

const [, , url, out, widthArg, heightArg, fullArg, waitArg] = process.argv;
const width = Number(widthArg || 1440);
const height = Number(heightArg || 1100);
const full = fullArg !== "0";
const waitMs = Number(waitArg || 1500);
const port = process.env.CDP_PORT || "9333";

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function getTarget() {
  for (let i = 0; i < 40; i++) {
    try {
      const res = await fetch(`http://127.0.0.1:${port}/json/list`);
      const list = await res.json();
      const page = list.find((t) => t.type === "page");
      if (page) return page;
    } catch (e) {
      /* retry */
    }
    await sleep(250);
  }
  throw new Error("CDP target not available");
}

const target = await getTarget();
const ws = new WebSocket(target.webSocketDebuggerUrl);
let seq = 0;
const pending = new Map();
const events = new Map();

ws.addEventListener("message", (event) => {
  const msg = JSON.parse(event.data);
  if (msg.id && pending.has(msg.id)) {
    const { resolve, reject } = pending.get(msg.id);
    pending.delete(msg.id);
    if (msg.error) reject(new Error(msg.error.message));
    else resolve(msg.result);
  } else if (msg.method && events.has(msg.method)) {
    const list = events.get(msg.method);
    events.delete(msg.method);
    list.forEach((fn) => fn(msg.params));
  }
});

await new Promise((resolve, reject) => {
  ws.addEventListener("open", resolve, { once: true });
  ws.addEventListener("error", reject, { once: true });
});

function send(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = ++seq;
    pending.set(id, { resolve, reject });
    ws.send(JSON.stringify({ id, method, params }));
  });
}

function once(method) {
  return new Promise((resolve) => {
    const list = events.get(method) || [];
    list.push(resolve);
    events.set(method, list);
  });
}

await send("Page.enable");
await send("Runtime.enable");
await send("Emulation.setDeviceMetricsOverride", {
  width,
  height,
  deviceScaleFactor: 1,
  mobile: width < 600,
});

const loaded = once("Page.loadEventFired");
await send("Page.navigate", { url });
await Promise.race([loaded, sleep(8000)]);
await sleep(400);
try {
  await send("Runtime.evaluate", {
    expression: "document.fonts && document.fonts.ready ? document.fonts.ready.then(()=>true) : true",
    awaitPromise: true,
  });
} catch (e) {
  /* ignore */
}

// 让所有滚动入场元素直接显示，便于整页截图
try {
  await send("Runtime.evaluate", {
    expression: `(() => {
      const style = document.createElement('style');
      style.textContent = '.reveal{opacity:1 !important;transform:none !important}';
      document.head.appendChild(style);
      window.scrollTo(0, 0);
    })()`,
  });
} catch (e) {
  /* ignore */
}

await sleep(waitMs);

try {
  const info = await send("Runtime.evaluate", {
    expression: `JSON.stringify({
      viewport: [innerWidth, innerHeight],
      body: document.body.scrollHeight,
      hero: (() => { const e = document.querySelector('.hero'); return e ? [Math.round(e.offsetTop), Math.round(e.offsetHeight)] : null; })(),
      cue: (() => { const e = document.querySelector('.scroll-cue'); return e ? [Math.round(e.getBoundingClientRect().top + scrollY), Math.round(e.offsetHeight)] : null; })(),
      marquee: (() => { const e = document.querySelector('.marquee'); return e ? Math.round(e.getBoundingClientRect().top + scrollY) : null; })()
    })`,
    returnByValue: true,
  });
  console.log("metrics", info.result.value);
} catch (e) {
  /* ignore */
}

let clip;
if (full) {
  const metrics = await send("Page.getLayoutMetrics");
  const size = metrics.cssContentSize || metrics.contentSize;
  clip = { x: 0, y: 0, width: Math.ceil(size.width), height: Math.ceil(size.height), scale: 1 };
}

const shot = await send("Page.captureScreenshot", {
  format: "png",
  fromSurface: true,
  ...(clip ? { clip, captureBeyondViewport: true } : {}),
});

fs.writeFileSync(out, Buffer.from(shot.data, "base64"));
console.log(`saved ${out} (${clip ? clip.width + "x" + clip.height : width + "x" + height})`);
ws.close();
process.exit(0);
