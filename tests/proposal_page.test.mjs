/**
 * 業務提案頁：用 proposal_kit.py 產一份最小的頁面，實際開 Chrome 跑 proposal_check.mjs（需要 Chrome 與 Python，找不到就略過）。
 * 執行：node --test tests/
 */
import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { findChrome } from "../scripts/chrome.mjs";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SKILL = path.resolve(HERE, "..");
const PY = process.env.PYTHON || (process.platform === "win32" ? "python" : "python3");
let chrome = true;
try { findChrome(); } catch { chrome = false; }
const hasPy = spawnSync(PY, ["--version"]).status === 0;

const CONTENT = `
import sys
sys.path.insert(0, sys.argv[1])
from proposal_kit import Proposal
p = Proposal(client="展示商行", by="小安", meeting="2026-12-05", made="2026-12-06")
p.hero("訂單都在**同一個地方**")
p.goal("每一張訂單都不會漏", outcomes=[("不漏單", "都在同一份"), ("找得到", "報名字就有")])
p.first("第一個月先看到的事", feels=[dict(when="第 2 週", title="預訂變成訂單", text="不用再抄")],
        weeks=[("第 1 週", "寫下驗收條件"), ("第 4 週", "同仁試跑")])
p.roadmap("先接單，再對帳", total="約 3 個月", basis="現場評估後確認", source="會議",
          phases=[("首月", "接單", ""), ("首月之後", "對帳", "")])
p.asks(["指定一位窗口"])
p.items([("A1", "預訂成單", "傳一句話就建好", "首月"), ("A2", "對帳單", "月底產出", "首月之後")])
p.questions([("哪個時段方便？", ["平日", "週末"])])
p.confirm(next_step="我會跟您約現場評估的時間。")
p.write(approved_by=sys.argv[3], out=sys.argv[2])
`;

function build(dir, name, approved) {
  const py = path.join(dir, "content.py"), out = path.join(dir, name);
  fs.writeFileSync(py, CONTENT);
  const r = spawnSync(PY, [py, path.join(SKILL, "scripts"), out, approved], { encoding: "utf8", env: { ...process.env, PYTHONIOENCODING: "utf-8" } });
  assert.equal(r.status, 0, r.stderr);
  return out;
}
const check = (...args) => spawnSync(process.execPath, [path.join(SKILL, "scripts", "proposal_check.mjs"), ...args], { encoding: "utf8" });

test("業務提案頁：正式檔通過檢查並產出預覽", { skip: !(chrome && hasPy) && "需要 Chrome 與 Python" }, () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "proposal-"));
  const out = build(dir, "ok.html", "測試 2026-12-06");
  const r = check("--html", out, "--png", path.join(dir, "preview"), "--final");
  assert.equal(r.status, 0, r.stdout + r.stderr);
  for (const s of ["結構：四章", "獨立檔案", "手機版面", "改 2 項", "小問題", "傳送（分享）", "傳送（複製）", "整頁沒有任何網路請求"]) assert.ok(r.stdout.includes(s), s + "\n" + r.stdout);
  assert.ok(fs.existsSync(path.join(dir, "preview", "m01.png")));
  assert.ok(fs.existsSync(path.join(dir, "preview", "m-items.png")));
  assert.ok(fs.existsSync(path.join(dir, "preview", "d01.png")));
});

test("業務提案頁：草稿在 --final 會被擋；頁面連外會被抓到", { skip: !(chrome && hasPy) && "需要 Chrome 與 Python" }, () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "proposal-"));
  const draft = build(dir, "draft.html", "");
  assert.equal(check("--html", draft).status, 0);
  const r = check("--html", draft, "--final");
  assert.equal(r.status, 1);
  assert.ok(r.stdout.includes("這是草稿"), r.stdout);
  const leaky = path.join(dir, "leaky.html");
  fs.writeFileSync(leaky, fs.readFileSync(build(dir, "base.html", "測試 2026-12-06"), "utf8")
    .replace("</body>", '<img src="http://127.0.0.1:9/pixel.png" alt="x"></body>'));
  const bad = check("--html", leaky);
  assert.equal(bad.status, 1);
  assert.ok(/不是獨立檔案|網路請求/.test(bad.stdout), bad.stdout);
});
