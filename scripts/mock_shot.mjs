/**
 * 示意畫面 → PNG（業務提案用；客戶還沒有 app 時，依他的情景畫「大概會長這樣」）。
 * 用法：node scripts/mock_shot.mjs mocks/            # 資料夾裡每個 .html
 *       node scripts/mock_shot.mjs mocks/board.html mocks/today.phone.html [--out mocks]
 *
 * 每個 .html 只要寫畫面本身（HTML 片段，用 scripts/mock.css 的積木：m-app、m-cols、m-card…；範本 templates/mock.example.html）。
 * 腳本會包上 mock.css、右下角押「示意畫面」，照內容大小裁切，輸出同名 .png（2 倍解析度）。
 * 檔案自己有 <html> 就照原樣轉（仍會加上「示意畫面」標記）。
 * 示意畫面只畫工作清單裡有的功能、只放編的示範資料（不放客戶的真實客人、電話、地址）。
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { launch, opt } from "./chrome.mjs";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2);
const outDir = opt(argv, "--out", null);
const inputs = argv.filter((a, i) => !a.startsWith("--") && argv[i - 1] !== "--out");
if (!inputs.length) { console.log("用法：node mock_shot.mjs <資料夾或 .html…> [--out 資料夾]"); process.exit(1); }

const files = inputs.flatMap((p) => (fs.statSync(p).isDirectory()
  ? fs.readdirSync(p).filter((f) => f.endsWith(".html")).sort().map((f) => path.join(p, f)) : [p]));
if (!files.length) { console.log("沒有 .html 可以轉"); process.exit(1); }
const css = fs.readFileSync(path.join(HERE, "mock.css"), "utf8");

const b = await launch();
let bad = 0;
for (const f of files) {
  const src = fs.readFileSync(f, "utf8");
  const whole = /<html[\s>]/i.test(src);
  const phone = /\.phone\.html$/i.test(f) || /class="[^"]*\bm-phone\b/.test(src);
  const p = await b.newPage();
  await p.setViewport({ width: phone ? 430 : 1100, height: 900, deviceScaleFactor: 2 });
  if (whole) {
    await p.goto(pathToFileURL(path.resolve(f)).href, { waitUntil: "networkidle0" });
    await p.addStyleTag({ content: css.match(/body\.mock::after \{[^}]+\}/)[0] });
    await p.evaluate(() => { document.body.classList.add("mock"); document.body.style.position = "relative"; });
  } else {
    await p.setContent(`<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><style>${css}</style></head><body class="mock">${src}</body></html>`,
      { waitUntil: "networkidle0" });
  }
  await p.evaluate(() => document.fonts.ready);
  const info = await p.evaluate(() => {
    const r = document.body.getBoundingClientRect();
    const ext = [...document.images].filter((i) => /^https?:/i.test(i.currentSrc || i.src)).length
      + document.querySelectorAll("iframe, video, script[src], link[rel=stylesheet][href^=http]").length;
    return { x: r.x, y: r.y, w: Math.ceil(r.width), h: Math.ceil(r.height), ext, text: document.body.innerText.length };
  });
  const out = path.join(outDir || path.dirname(f), path.basename(f).replace(/\.html$/i, ".png"));
  fs.mkdirSync(path.dirname(out), { recursive: true });
  if (!info.w || !info.h || !info.text) { console.log("✗", f, "：畫面是空的"); bad++; await p.close(); continue; }
  if (info.ext) { console.log("✗", f, `：用了 ${info.ext} 個外部資源（網路圖片／腳本／樣式）——示意畫面要能離線轉圖`); bad++; await p.close(); continue; }
  await p.screenshot({ path: out, clip: { x: info.x, y: info.y, width: info.w, height: info.h } });
  console.log("✓", out, `${info.w}×${info.h}` + (phone ? "（手機）" : ""));
  await p.close();
}
await b.close();
console.log(bad ? `${bad} 個沒轉成功` : `示意畫面 ${files.length} 張。每張都要看過：只畫工作清單裡有的功能、沒有真實客人資料（references/proposal.md PP3）`);
process.exit(bad ? 1 : 0);
