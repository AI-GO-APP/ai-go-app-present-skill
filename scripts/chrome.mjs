/**
 * 開一個無頭 Chrome（給不需要登入 AI GO 的腳本用：示意畫面轉圖、業務提案檢查）。
 * 需要登入與 shadow DOM 查找的截圖／測試／錄影用 lib.mjs 的 createSession。
 */
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));

export function findChrome() {
  const hit = [process.env.CHROME_PATH, "C:/Program Files/Google/Chrome/Application/chrome.exe",
    "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome", "/usr/bin/chromium",
    "/usr/bin/chromium-browser"].filter(Boolean).find((p) => fs.existsSync(p));
  if (!hit) throw new Error("找不到 Chrome：設環境變數 CHROME_PATH（python <skill>/scripts/doctor.py 會列出怎麼裝）");
  return hit;
}

export async function launch(extraArgs = []) {
  let puppeteer;
  for (const d of [process.cwd(), path.resolve(HERE, "..")]) {
    try { puppeteer = createRequire(path.join(d, "package.json"))("puppeteer-core"); break; } catch { /* 下一個 */ }
  }
  if (!puppeteer) throw new Error("找不到 puppeteer-core：在 skill 目錄執行 npm install（python <skill>/scripts/doctor.py 會檢查）");
  return puppeteer.launch({ executablePath: findChrome(), headless: "new",
    args: ["--no-sandbox", "--lang=zh-TW", "--font-render-hinting=none", "--allow-file-access-from-files", ...extraArgs] });
}

export const opt = (argv, k, d) => { const i = argv.indexOf(k); return i < 0 ? d : argv[i + 1]; };
