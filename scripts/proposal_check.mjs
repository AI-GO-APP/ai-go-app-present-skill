/**
 * 業務提案頁（proposal_kit.py 產的單一 HTML）的檢查與預覽。
 * 用法：node scripts/proposal_check.mjs --html "AI GO 客戶名 業務提案 YYYYMMDD.html" [--png preview] [--final]
 *
 * 檢查（任一項不過 exit 1）：
 *   - 結構：四章、上方進度列、畫面都載入而且都標了「示範畫面／示意畫面」
 *   - 獨立與隱私：整頁沒有任何網路請求、外部資源；按完所有按鈕（含傳送）之後仍然沒有——這一頁不送出任何資料
 *   - 手機版面（390 寬）：沒有左右捲動、沒有超出右緣的元素、按鈕夠大
 *   - 互動照客戶會做的走一遍：改一項、先不用一項、恢復、回答小問題、寫補充、傳送（分享／複製兩種路徑），回覆文字要對
 *   - --final：草稿（承諾清單還沒核准）算失敗；交付前用這個
 * --png：手機寬每一屏一張 m01.png…、工作清單展開 m-items.png、桌機寬 d01.png…；GP2 逐張看過。
 * 檢查通過不代表好看、也不代表內容對：一定要看預覽，並照承諾清單逐項對過。
 */
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { launch, opt } from "./chrome.mjs";

const argv = process.argv.slice(2);
const html = path.resolve(opt(argv, "--html", ""));
if (!argv.includes("--html") || !fs.existsSync(html)) { console.log("用法：node proposal_check.mjs --html <提案.html> [--png preview] [--final]"); process.exit(1); }
const pngDir = argv.includes("--png") ? path.resolve(opt(argv, "--png", "preview")) : null;
const final = argv.includes("--final");
const url = pathToFileURL(html).href;
const fails = [];
const fail = (m) => { fails.push(m); console.log("✗", m); };
const ok = (m) => console.log("✓", m);

const b = await launch();
async function open(width, height, dsf, init) {
  const p = await b.newPage();
  p._net = []; p._err = [];
  await p.setRequestInterception(true);
  p.on("request", (r) => { const u = r.url(); if (u !== url && !u.startsWith("data:") && !u.startsWith("blob:")) p._net.push(u); r.continue(); });
  p.on("pageerror", (e) => p._err.push(String(e.message || e)));
  p.on("console", (m) => { if (m.type() === "error") p._err.push(m.text()); });
  if (init) await p.evaluateOnNewDocument(init);
  await p.setViewport({ width, height, deviceScaleFactor: dsf, isMobile: width < 500, hasTouch: width < 500 });
  await p.goto(url, { waitUntil: "load" });
  await p.evaluate(() => Promise.all([...document.images].map((i) => (i.complete ? 0 : new Promise((r) => { i.onload = i.onerror = r; })))));
  return p;
}

// ── 1 手機寬：結構、獨立、版面 ──
const m = await open(390, 844, 2);
const s = await m.evaluate(() => {
  const vis = (e) => e.getClientRects().length && getComputedStyle(e).visibility !== "hidden";
  const de = document.documentElement;
  const IMGS = [...document.images].filter((i) => !i.closest("#p-zoom"));   // 放大用的空框不算
  document.querySelector("details.items").open = true;
  const wide = [...document.querySelectorAll("body *")].filter((e) => vis(e) && e.getBoundingClientRect().right > innerWidth + 1)
    .slice(0, 6).map((e) => e.tagName.toLowerCase() + (e.className ? "." + String(e.className).split(" ")[0] : ""));
  const small = [...document.querySelectorAll("button")].filter((e) => vis(e) && e.getBoundingClientRect().height < 36).map((e) => e.textContent.trim().slice(0, 12));
  const tiny = [...document.querySelectorAll("p, li, span, b, dd, div")].filter((e) => vis(e) && e.children.length === 0 && e.textContent.trim()
    && parseFloat(getComputedStyle(e).fontSize) < 11).length;
  const data = JSON.parse(document.getElementById("p-data").textContent);
  document.querySelector("details.items").open = false;
  return {
    chapters: document.querySelectorAll("section.ch").length, nav: document.querySelectorAll("#p-nav a").length,
    imgs: IMGS.length, broken: IMGS.filter((i) => !i.naturalWidth).length,
    unlabeled: IMGS.filter((i) => !/^(示範畫面|示意畫面)$/.test(i.closest("figure.screen")?.querySelector(".tag")?.textContent || "")).length,
    noalt: IMGS.filter((i) => !i.alt).length,
    external: [...document.querySelectorAll("link[href], script[src], iframe, video, audio, object, embed, form[action]")].map((e) => e.tagName.toLowerCase())
      .concat(IMGS.filter((i) => !/^data:/.test(i.src)).map(() => "img")),
    scrollW: de.scrollWidth, innerW: innerWidth, wide, small, tiny, draft: !!document.querySelector(".draft"), data,
    promise: /這一頁不會自動送出任何資料/.test(document.body.innerText), kinds: [...document.querySelectorAll(".screen .tag")].map((e) => e.textContent),
  };
});
s.chapters === 4 && s.nav === 4 ? ok("結構：四章＋上方進度列") : fail(`結構：章節 ${s.chapters}、進度列 ${s.nav}（都要是 4）——用 proposal_kit.py 產生，不要手刻`);
if (s.broken) fail(`畫面載入失敗 ${s.broken} 張`);
if (s.unlabeled) fail(`${s.unlabeled} 張畫面沒有標「示範畫面／示意畫面」`);
if (s.noalt) fail(`${s.noalt} 張畫面沒有替代文字`);
if (!s.broken && !s.unlabeled && !s.noalt) ok(s.imgs ? `畫面 ${s.imgs} 張都有標：${[...new Set(s.kinds)].join("、")}` : "沒有畫面（純文字提案）");
s.external.length ? fail("不是獨立檔案：" + [...new Set(s.external)].join("、") + "（外部資源，客戶手機離線或擋廣告時會壞）") : ok("獨立檔案：沒有外部資源");
s.scrollW > s.innerW + 1 || s.wide.length ? fail(`手機寬會左右捲動（內容寬 ${s.scrollW} > ${s.innerW}）：${s.wide.join("、")}`) : ok("手機版面：沒有超出右緣");
if (s.small.length) fail("按鈕太小（手指按不準）：" + s.small.join("、"));
if (s.tiny) fail(`有 ${s.tiny} 處文字小於 11px`);
if (!s.promise) fail("少了「這一頁不會自動送出任何資料」這句");

if (pngDir) {
  fs.mkdirSync(pngDir, { recursive: true });
  for (const f of fs.readdirSync(pngDir)) if (/^(m\d+|d\d+|m-items)\.png$/.test(f)) fs.unlinkSync(path.join(pngDir, f));
  const shoot = async (p, w, h, prefix) => {
    const total = await p.evaluate(() => document.documentElement.scrollHeight);
    await p.setViewport({ width: w, height: total, deviceScaleFactor: w < 500 ? 2 : 1 });
    const n = Math.ceil(total / h);
    for (let i = 0; i < n; i++) {
      await p.screenshot({ path: path.join(pngDir, `${prefix}${String(i + 1).padStart(2, "0")}.png`),
        clip: { x: 0, y: i * h, width: w, height: Math.min(h, total - i * h) } });
    }
    return n;
  };
  const nm = await shoot(m, 390, 844, "m");
  await m.evaluate(() => { document.querySelector("details.items").open = true; });
  await (await m.$("details.items")).screenshot({ path: path.join(pngDir, "m-items.png") });
  const d = await open(1280, 900, 1);
  const nd = await shoot(d, 1280, 900, "d");
  if (d._err.length) fail("桌機寬有腳本錯誤：" + d._err[0]);
  await d.close();
  console.log(`preview：手機 ${nm} 屏（m01…）、工作清單展開 m-items.png、桌機 ${nd} 屏（d01…）→ ${pngDir}`);
}
if (m._net.length) fail("載入時有網路請求：" + m._net.slice(0, 3).join("、"));
if (m._err.length) fail("腳本錯誤：" + m._err[0]);
await m.close();

// ── 2 互動走一遍（分享路徑）──
const items = s.data.items;
const p = await open(390, 844, 1, () => {
  // 只在第一次載入清掉舊狀態；之後 reload 要測「上次改的還在」
  try { if (!sessionStorage.getItem("chk")) { localStorage.clear(); sessionStorage.setItem("chk", "1"); } } catch { /* file:// 被擋就算了 */ }
  navigator.share = (d) => { window.__shared = d; return Promise.resolve(); };
});
const tap = (sel) => p.evaluate((q) => { const e = document.querySelector(q); if (!e) throw new Error("找不到 " + q); e.click(); }, sel);
const state = () => p.evaluate(() => ({ count: document.getElementById("p-count").textContent, msg: window.__proposal.message(),
  line: document.getElementById("p-state").textContent, sum: document.getElementById("p-sum").textContent }));
let st = await state();
st.count === "0" && /全部照這樣進行/.test(st.msg) ? ok("預設：0 項要改，回覆是「全部照這樣進行」") : fail(`預設狀態不對：${st.count} 項、${st.msg}`);
await p.evaluate(() => { document.querySelector("details.items").open = true; });
await tap(`.items li[data-id="${items[0].id}"] button[data-v="change"]`);
if (items[1]) await tap(`.items li[data-id="${items[1].id}"] button[data-v="skip"]`);
st = await state();
const want = items[1] ? 2 : 1;
st.count === String(want) && st.msg.includes(`${items[0].id} ${items[0].title}：這項要改`) && (!items[1] || st.msg.includes(`${items[1].id} ${items[1].title}：先不用`))
  ? ok(`改 ${want} 項：計數與回覆文字都帶到編號`) : fail(`改了 ${want} 項，但計數是 ${st.count}、回覆是：${st.msg}`);
if (s.data.questions.length) {
  const o = await p.evaluate(() => { const e = document.querySelector(".chips button[data-q]"); e.click(); return e.getAttribute("data-o"); });
  st = await state();
  st.msg.includes(s.data.questions[0] + " " + o) ? ok("小問題：答案帶進回覆") : fail("小問題的答案沒有帶進回覆：" + st.msg);
}
if (s.imgs) {
  await tap(".screen img");
  const z1 = await p.evaluate(() => { const z = document.getElementById("p-zoom"); return !z.hidden && z.querySelector("img").naturalWidth > 0; });
  await tap("#p-zoom");
  const z2 = await p.evaluate(() => document.getElementById("p-zoom").hidden);
  z1 && z2 ? ok("點圖放大：打得開、關得掉") : fail(`點圖放大不對：開 ${z1}、關 ${z2}`);
}
await p.type("#p-note", "週三下午比較方便");
st = await state();
st.msg.includes("補充：週三下午比較方便") ? ok("補充：帶進回覆") : fail("補充的文字沒有帶進回覆");
await tap("#p-send");
await new Promise((r) => setTimeout(r, 200));
const shared = await p.evaluate(() => window.__shared && window.__shared.text);
shared === st.msg ? ok("傳送（分享）：交給分享選單的文字＝畫面上的回覆") : fail("按傳送後，分享的文字不對：" + shared);
await p.reload({ waitUntil: "load" });
st = await state();
st.count === String(want) ? ok("重新打開：上次改的還在") : console.log("－ 重新打開後沒有記住上次的選擇（這個瀏覽器擋了本機儲存；不影響傳送）");
await p.evaluate(() => { document.querySelector("details.items").open = true; });
await tap("#p-reset");
st = await state();
st.count === "0" ? ok("全部恢復：回到 0 項") : fail("按「全部恢復」後還有 " + st.count + " 項");
if (p._net.length) fail("互動過程有網路請求（這一頁不該送出任何資料）：" + p._net.slice(0, 3).join("、"));
if (p._err.length) fail("互動時有腳本錯誤：" + p._err[0]);
await p.close();

// ── 3 不能分享時：複製路徑 ──
const c = await open(390, 844, 1, () => {
  try { localStorage.clear(); } catch { /* 同上 */ }
  Object.defineProperty(navigator, "share", { value: undefined, configurable: true });
  Object.defineProperty(navigator, "clipboard", { value: { writeText: (t) => { window.__copied = t; return Promise.resolve(); } }, configurable: true });
});
await c.evaluate(() => document.getElementById("p-send").click());
await new Promise((r) => setTimeout(r, 200));
const cp = await c.evaluate(() => ({ copied: window.__copied, shown: !document.getElementById("p-msg").hidden, box: document.getElementById("p-msg").value,
  toast: document.getElementById("p-toast").textContent, msg: window.__proposal.message() }));
cp.copied === cp.msg && cp.shown && cp.box === cp.msg && cp.toast ? ok("傳送（複製）：文字已複製、畫面上看得到要貼的內容") : fail("不能分享時，複製路徑不對：" + JSON.stringify(cp).slice(0, 200));
if (c._net.length) fail("傳送後有網路請求：" + c._net.slice(0, 3).join("、"));
if (!c._net.length && !fails.some((f) => /網路請求/.test(f))) ok("隱私：從打開到傳送，整頁沒有任何網路請求");
await c.close();
await b.close();

const mb = fs.statSync(html).size / 1048576;
console.log(`大小 ${mb.toFixed(2)} MB` + (mb > 3 ? "（超過 3 MB，手機網路慢時要等）" : ""));
if (s.draft) (final ? fail : (x) => console.log("－", x))("這是草稿：承諾清單核准後用 p.write(approved_by=…) 出正式檔，再跑一次 --final");
console.log(fails.length ? `\n${fails.length} 項沒過。` : "\n檢查通過。" + (pngDir ? "接著逐張看 preview（GP2）。" : ""));
process.exit(fails.length ? 1 : 0);
