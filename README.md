# ai-go-app-present-skill

AI GO custom app 從簽約前到交付、給客戶的文件的 Agent Skill。每次製作**第一步一定先選用途**（七種，可多選、至少一種）：

| 用途 | 產出 |
|---|---|
| **操作說明** | 16:9 閱讀式簡報 PDF：真實後台截圖（全頁圖解＋局部操作）、一個流程一頁、每個設定「情境 → 結果」；**也可以出操作影片 MP4**（或兩者都要） |
| **測試指引** | A4 直式 PDF、可列印填寫：給客戶的測試人員照身分登入、照步驟操作；每條流程一頁（操作｜**預期畫面**｜✓）、權限檢查、判定標準（P／M／F／B／N）、**回報方式**、總檢查清單與問題回報單（[references/test-guide.md](references/test-guide.md)） |
| **進度報告** | FDE 給客戶的文字訊息，一週一則、週會前 48 小時交：做好了什麼／連結／怎麼驗／要決定的事／何時回覆；可補附圖；自動擋掉開發用語與危險步驟；客戶有 AI 時分上下兩段（[references/progress-report.md](references/progress-report.md)） |
| **測試報告** | PDF 1～2 頁：開發過程已有的測試數據（例：OCR 準確度），照來源抄 |
| **功能展示** | PDF 約 5～10 頁：每個重點功能一頁，全頁截圖＋一句「這能幫你做什麼」，不教操作；**也可以出 1～3 分鐘的 demo 影片** |
| **整合測試** | PDF：實際把每一頁（冒煙）、每個可點 UI（巡檢）、每條核心流程（端到端）與表單驗證點跑一次，自動抓錯＋人工判讀合理性；通過的逐條文字、未通過與疑慮逐項截圖（[references/integration-test.md](references/integration-test.md)） |
| **業務提案** | 另一份 16:9 簡報 PDF：會議後給還沒簽約的客戶——**第 2 頁概要**（一頁看完：最先看到的事、省多少、怎麼走、建議方案、下一步）、您要的結果、**現在大家怎麼做**（公版市場數據，自動放）、第一個月（哪一週看到什麼、每張畫面一頁）、**算給您看**（選配：依情境估能省多少，算式同 Sales Demo，每格數字標來源）、怎麼走、**適合的方案**（AI GO 不只有線上版：建議方案＋公版方案比較，預設要放）、誰來幫忙、完整工作清單（每項掛時間，預設照這樣、回覆編號就能調整）、回覆方式與下一步。**不需要已經有 app**（demo 截圖標「示範畫面」、依情景畫的標「示意畫面」，或純文字）；每個時間、數字、保障都要登記來源，沒核准只出草稿（[references/proposal.md](references/proposal.md)） |

16:9 簡報類多選時合成一份，順序固定：功能展示 → 測試報告 → 整合測試 → 操作說明；測試指引是 A4 另一份；業務提案是 16:9 簡報另一份。
對客戶的用詞有一份共用的**公版名詞表**（[references/glossary.md](references/glossary.md)）：FDE、現場評估、驗收條件、回覆時間…怎麼解釋、時間怎麼寫。
AI GO 的方案（線上版、地端／私有雲安裝版、AI 用線上或自己跑）在**公版方案表**（[references/plans.md](references/plans.md)），提案的方案頁直接讀它。
企業、新創、員工用 AI 自己做工具的調查數據在**公版市場數據表**（[references/market.md](references/market.md)），提案的「現在大家怎麼做」頁直接讀它。

**操作影片**（操作說明／功能展示選了影片格式）：腳本照分鏡操作 app 並錄影（假游標、點擊圈、逐字輸入），後製自動快轉等待、每一步前停住讓字幕讀得完，加片頭／章節／片尾字卡、燒入字幕、MP4 章節與 SRT（[references/video.md](references/video.md)）。游標沿貝茲弧線移動；功能展示影片的鏡頭會在每一步推近到要操作的地方、做完拉回（zoom in／out，貝茲緩動）。

適用：客服後台、CRM、POS、ERP 等任何掛在 AI GO runtime 或 developer 預覽頁的 app。

## 安裝

```bash
# 專案內（或 ~/.claude/skills/ 供全域使用）
git clone https://github.com/AI-GO-APP/ai-go-app-present-skill.git .claude/skills/ai-go-app-present
cd .claude/skills/ai-go-app-present
npm install            # puppeteer-core；ffmpeg-static（影片用，optional）
pip install pillow pypdf   # 總表、PDF 壓縮（有 Ghostscript 會優先用它，選配）
python scripts/doctor.py --video   # 檢查還缺什麼（macOS/Linux 用 python3）；缺的會印出安裝指令
```

還需要 Google Chrome（或設 `CHROME_PATH`）與 Node 18+。不確定裝齊了沒，跑 `doctor.py` 就知道：
✓ 齊了、✗ 缺（附用途與安裝指令）、－ 選配。skill 自動更新後若提示依賴有變，也是在 skill 目錄重跑 `npm install`。
用 Claude Code 等 agent 時，agent 會在選完用途後自己跑這個檢查並引導你安裝；權限設定擋下 `npm install` 時，
agent 會請你核准或自己執行。

- Claude Code：放進 `.claude/skills/` 即可被觸發（說「幫 XX 做操作手冊」「這週的進度報告」「做份功能展示」「交付前跑一次整合測試」「出一份測試指引給客戶測」「昨天談完，幫我出一份提案給老闆確認」）
- 其他 agent：把 `SKILL.md` 與 `references/` 加進 rules／context
- 建議加裝自動更新 hook，見下方「保持更新」

> ⚠️ **工作資料夾不要放在 skill 安裝目錄裡**。自動更新會把安裝目錄強制同步成遠端 main，
> 裡面多出來的檔案（`present.config.json`、`shots/`、產出的 PDF…）會被清掉。

## 保持更新

Skill 內含版本標記（`VERSION`）與更新腳本（`scripts/check_update.py`），
比對本地與 GitHub 上的 `VERSION`；**遠端較新時直接把本機所有已註冊安裝強制同步到
遠端 main，不詢問、不保留本地修改**。腳本零相依（只用 Python 標準函式庫），
離線或逾時一律靜默略過。機制移植自 aigo-builder skill，行為與其一致。

**檢查頻率**

| 項目 | 頻率 |
|---|---|
| 觸發 | 每次 session 啟動或恢復（SessionStart hook）；沒裝 hook 時每次 skill 觸發（SKILL.md Phase -1） |
| 抓遠端 `VERSION` | 快取 3 小時（狀態存在 `~/.aigo/present_update_check.json`） |
| 本地 vs 遠端比對 | **每次都做**，不受節流影響 |
| 同步失敗重試 | 同一份安裝、同一個遠端版本 3 小時內只重試一次 |

沒有新版時 3 秒內結束、不輸出任何東西。

**強制同步的做法**：git 安裝（`git clone` 來的）執行 `git fetch origin main` →
`git reset --hard FETCH_HEAD` → `git clean -fd`（gitignore 的 `node_modules/` 不動）；
複製式安裝則下載遠端 `main.zip` 鏡像覆蓋——遠端有的檔案全部寫入，
本地多出來的檔案刪除（`.git`／`node_modules`／`.aigo`／`.claude`／`.env` 例外）。
**你在安裝目錄裡做的任何修改都會被覆蓋**；要改 skill 內容請對本 repo 開 PR。
同步後若 `package.json`／`package-lock.json` 的依賴有變，腳本會要求在該安裝執行 `npm install`。

**唯一不碰的是開發用副本**：本地版本高於遠端（維護者已 bump 尚未發布），或 git 副本
不在 `main`／`master` 分支（功能分支、worktree），腳本視為正在改 skill 的工作區而略過。
這是保護維護者未合併的工作，不是給使用者保留本地修改的開關。

**多安裝同步**：本機每份安裝執行檢查時會把自身路徑登記進共用狀態檔，累積成安裝清單；
任一安裝發現新版時，清單裡所有落後的安裝一起被同步。
限制：只認得「至少跑過一次檢查」的安裝——從未在任何 session 觸發過的副本無從發現。
狀態檔與 aigo-builder 的 `~/.aigo/update_check.json` **刻意分開**，兩者互不干擾。

**Claude Code / Codex（推薦加裝）**：用 SessionStart hook 在 skill 載入**之前**完成同步，
新版當下就生效。範本在 `resources/hooks/`，把 `<SKILL_DIR>` 換成本機 skill 路徑後合併進設定
（已有 aigo-builder 的 hook 時，加在同一個 `SessionStart` 陣列裡即可）：

| Agent | 設定檔 | 範本 |
|-------|--------|------|
| Claude Code | `~/.claude/settings.json` 或 `<專案>/.claude/settings.json` | `resources/hooks/claude-code.settings.example.json` |
| Codex CLI（>= v0.124.0） | `~/.codex/config.toml` 或 `<repo>/.codex/config.toml` | `resources/hooks/codex.config.example.toml` |

手動執行：

```bash
python scripts/check_update.py               # 檢查並同步（macOS/Linux 用 python3）；沒動作就沒輸出
python scripts/check_update.py --force       # 忽略節流（含失敗重試抑制）
python scripts/check_update.py --json        # 機器可讀輸出，含每份安裝的同步結果
python scripts/check_update.py --check-only  # 只報告不同步（維護者／CI 用）
```

### 維護者注意

- **所有變更一律走 PR**：功能分支 → PR → merge 進 main，不直接推 main（比照 aigo-builder；
  不設分支保護，靠這條慣例）。main 一有新版，所有安裝都會自動同步，合併前請確認內容可發布。
- 改動 skill 內容後要同步 bump `VERSION`（與 `package.json` 的 `version`），並在
  `CHANGELOG.md` 補一節，標題格式固定為 `## <版本> — <日期>`，否則使用者端不會收到更新。
- 舊版腳本只會讀到新版那一節的**前 20 行**：破壞性變更的警語要寫在該節最前面，
  並帶「破壞性」或「BREAKING」字樣。
- 開發請在功能分支上做。本機在 `main` 上的 clone 會被當成安裝，一有新版就被強制同步。
- 測試：`python -m unittest discover -s tests -v`（零相依，網路全部 mock）；整合測試執行器：`node --test tests/*.test.mjs`
  （規則單元測試＋對 `tests/fixtures/itest-app.html` 實跑一次，沒有 Chrome 會略過實跑）。

## 憑證

不放在 repo 裡。擇一：

| 模式 | 需要 |
|---|---|
| runtime（已安裝在租戶的 app） | `AIGO_EMAIL`／`AIGO_PASSWORD`，或 `AIGO_TOKEN` |
| preview（developer 預覽頁） | `DEVPORTAL_PAT` |

放環境變數，或放在 `present.config.json` 的 `env_file` 指向的檔案（預設 `~/.aigo/.env`）。

## 用法

見 [SKILL.md](SKILL.md) 的「快速開始」。完整流程與關卡在 [references/workflow.md](references/workflow.md)。

整合測試：

```bash
cp templates/itest.plan.example.mjs itest.plan.mjs
node scripts/itest.mjs --config present.config.json --list   # 列案例，給使用者核准
node scripts/itest.mjs --config present.config.json          # 執行 → itest/results.json、itest/review.json
```

測試指引：

```bash
cp templates/guide_content.example.py guide_content.py   # 照核准的大綱改寫；每一步都要有預期畫面
python guide_content.py                                   # →「AI GO 租戶名 App名 測試指引 YYYYMMDD.html」
node scripts/render.mjs --html "AI GO 租戶名 App名 測試指引 YYYYMMDD.html" --png preview   # 同名 A4 PDF
```

進度報告：

```bash
cp templates/progress.example.json progress.json
python scripts/progress.py progress.json --out "AI GO 租戶名 App名 進度報告 YYYYMMDD.txt"   # 檢查沒過 exit 1
```

## 產出長什麼樣

- 樣式：AI GO 品牌 B2B 母版（深底封面押製作日、每頁左緣品牌藍條、全頁截圖包瀏覽器框、深底封底）
- 檔名：`AI GO 租戶名 App名 用途 YYYYMMDD.pdf`（租戶名與 App 名自動取得；多選的用途用「・」串，例 `功能展示・操作說明`）
- 獨立檔案、小於 20 MB：圖片與字型全部內嵌；超過自動整份壓縮，壓到底仍超過會先問你要不要照樣交付
- 封面（標題依用途）→ **目錄**（自動產生、頁碼可點、PDF 附書籤）→ 功能展示 → 測試報告 → 整合測試 → 操作說明（只出選了的）
- 測試指引（A4）：封面 → 目錄 → 測試準備 → 身分與帳號 → 怎麼執行 → 每條流程一頁 → 權限檢查 → 判定標準 → 回報方式 → 總檢查清單 → 問題回報單 → 送出前確認
- 整合測試：測試範圍與結果 → 問題一覽 → 每個問題一頁（截圖標框＋步驟／預期／實際／建議）→ 通過項目（文字逐條）→ 未測項目
- 操作說明：後台地圖 → 前置設定
- A 核心工作：全景圖解、找資料、狀態機、一個流程一頁、讀懂系統資訊、側欄面板、每天的節奏
- B 控制 AI：控制點地圖、每組參數「設定（目前值）｜情境 → 結果」、測試方法、症狀 → 改哪裡
- C 其他與維護：其他頁面、維護節奏、目前設定值附錄 → 封底

## 版本

見 [CHANGELOG.md](CHANGELOG.md)。
