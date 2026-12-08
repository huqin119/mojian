// 页面功能冒烟测试（CDP）
// 用法: node tools/test.mjs

const port = process.env.CDP_PORT || "9337";
const base = process.env.SITE_BASE || "file:///C:/Users/Administrator/Desktop/12-8";
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
const target = list.find((t) => t.type === "page");
if (!target) throw new Error("no page target");
const ws = new WebSocket(target.webSocketDebuggerUrl);
let seq = 0;
const pending = new Map();
const events = new Map();
const errors = [];

ws.addEventListener("message", (event) => {
  const msg = JSON.parse(event.data);
  if (msg.id && pending.has(msg.id)) {
    const { resolve, reject } = pending.get(msg.id);
    pending.delete(msg.id);
    msg.error ? reject(new Error(msg.error.message)) : resolve(msg.result);
    return;
  }
  if (msg.method === "Runtime.exceptionThrown") {
    errors.push("exception: " + (msg.params.exceptionDetails.text || "unknown"));
  }
  if (msg.method === "Log.entryAdded" && msg.params.entry.level === "error") {
    errors.push("log: " + msg.params.entry.text);
  }
  if (msg.method && events.has(msg.method)) {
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

async function nav(url, width = 1440, height = 1000) {
  await send("Emulation.setDeviceMetricsOverride", {
    width,
    height,
    deviceScaleFactor: 1,
    mobile: width < 600,
  });
  const loaded = once("Page.loadEventFired");
  await send("Page.navigate", { url });
  await Promise.race([loaded, sleep(8000)]);
  await sleep(500);
}

async function js(expression) {
  const res = await send("Runtime.evaluate", {
    expression,
    returnByValue: true,
    awaitPromise: true,
  });
  if (res.exceptionDetails) throw new Error(res.exceptionDetails.text);
  return res.result.value;
}

const results = [];
function check(name, ok, detail = "") {
  results.push({ name, ok: !!ok, detail });
}

await send("Page.enable");
await send("Runtime.enable");
await send("Log.enable");

// --- 文章页：搜索 / 标签 / 主题 ---
await nav(`${base}/articles.html?theme=tech`);
check("文章卡片数量", (await js("document.querySelectorAll('#postGrid .post-card').length")) === 6);

await js(`(() => { const s = document.getElementById('searchInput'); s.value = '庄子'; s.dispatchEvent(new Event('input', { bubbles: true })); })()`);
check("搜索“庄子”命中 1 篇", (await js("document.querySelectorAll('#postGrid .post-card:not([hidden])').length")) === 1);
check("搜索计数更新", (await js("document.getElementById('resultCount').textContent")) === "01");
check("空状态隐藏", (await js("document.getElementById('emptyState').hidden")) === true);

await js("document.getElementById('resetFilter').click()");
check("清除筛选恢复 6 篇", (await js("document.querySelectorAll('#postGrid .post-card:not([hidden])').length")) === 6);

await js(`document.querySelector('.tag-btn[data-tag="前端"]').click()`);
check("标签“前端”筛选 2 篇", (await js("document.querySelectorAll('#postGrid .post-card:not([hidden])').length")) === 2);

await js(`document.querySelector('[data-set-theme="ink"]').click()`);
check("主题切换为 ink", (await js("document.documentElement.dataset.theme")) === "ink");
check("主题写入 localStorage", (await js("localStorage.getItem('mojian-theme')")) === "ink");
check("theme-color 同步", (await js("document.querySelector('meta[name=theme-color]').content")) === "#f1e9da");
check("无横向溢出（1440）", (await js("document.documentElement.scrollWidth <= innerWidth + 1")) === true);

// --- 首页：移动端菜单 + 无横向溢出 ---
await nav(`${base}/index.html?theme=tech`, 390, 844);
check("手机端无横向溢出", (await js("document.documentElement.scrollWidth <= innerWidth + 1")) === true);
check("手机端主题切换可见", (await js("getComputedStyle(document.querySelector('.theme-switch')).display")) !== "none");
await js("document.getElementById('navToggle').click()");
check("移动菜单打开", (await js("document.querySelector('[data-header]').classList.contains('nav-open')")) === true);
check("移动菜单 aria 展开", (await js("document.getElementById('navToggle').getAttribute('aria-expanded')")) === "true");
await js("document.getElementById('navToggle').click()");

// --- 文章详情：阅读进度 / 目录 ---
await nav(`${base}/posts/writing-in-noise.html?theme=tech`, 1440, 900);
check("目录条目 4 条", (await js("document.querySelectorAll('.toc ol a').length")) === 4);
await js("document.documentElement.style.scrollBehavior = 'auto'; window.scrollTo(0, document.body.scrollHeight * 0.55)");
await sleep(900);
check("阅读进度条有宽度", (await js("parseFloat(document.getElementById('readingBar').style.width) > 0")) === true);
check("目录存在高亮项", (await js("document.querySelectorAll('.toc ol a.active').length >= 1")) === true);

// --- 标签深链接 ---
await nav(`${base}/articles.html?theme=min&tag=技术`, 1200, 900);
check("URL 标签深链接生效", (await js("document.querySelectorAll('#postGrid .post-card:not([hidden])').length")) === 1);

check("无 JS 运行时错误", errors.length === 0, errors.join(" | "));

for (const r of results) {
  console.log(`${r.ok ? "PASS" : "FAIL"}  ${r.name}${r.detail ? "  -> " + r.detail : ""}`);
}

const failed = results.filter((r) => !r.ok);
console.log(`\n${results.length - failed.length}/${results.length} passed`);
ws.close();
process.exit(failed.length ? 1 : 0);
