# Changelog

## 0.22.0 — 2026-12-22

**行為變更**：業務提案不再放價格方案頁（「建議用『…』」與「AI GO 不只有線上版：N 種方案」兩頁都拿掉），概要頁也不寫建議方案。
不用改既有的 `proposal_content.py`：寫了 `p.plan()` 會略過並提示，可以刪掉。

- 價格、方案比較、各方案的條件與成本一律留給報價單；承諾清單不再列方案
- `p.plan()` 不再必填、沒有作用；`Proposal(plans=…)` 參數移除
- `references/plans.md`、`scripts/plans.py` 保留，改為內部對方案、做報價單時用
- 文件與範本同步：`proposal.md`、`prompts.md` §15／§16、`SKILL.md`、README、內容檔與大綱範例

## 0.21.0 — 2026-12-22

**行為變更**：業務提案自動多一頁「現在大家怎麼做」（公版市場數據），排在「您要的結果」之後。不用改既有的 `proposal_content.py`；
這位客戶不適合放時寫 `p.market(skip="原因")`。

### 業務提案：現在大家怎麼做

和標準介紹簡報（2026-12-22 版）同一套數據：企業、新創和沒有程式背景的員工，已經在用 AI 自己做工具；難的是做完之後管不管得到。

- **`references/market.md`（新）**：公版市場數據表——數字、分母（說的是誰）、說法、來源、樣本、被追問時怎麼答；
  附「為什麼不放別的數字」。取代「95% 的 AI 投資沒有回報」這組舊開場數字，不再使用
- **`scripts/market.py`（新）**：讀數據表、查詢（`python market.py`）；少了分母、來源或樣本就擋下
- 頁面數字一律讀公版，不在提案裡改；五個數字與來源自動列進承諾清單（類型「市場數據」）

### 文件與測試

- `proposal.md`（一定有、頁序表、「現在大家怎麼做」一節）、`prompts.md` §15／§16、`SKILL.md`、README、範本與大綱範例
- `tests/test_proposal.py`：自動出現、分母與來源同頁、承諾清單、skip 要原因、數據表格式

## 0.20.0 — 2026-12-12

業務提案新增選配的「算給您看」。不用改既有的 `proposal_content.py`。

### 業務提案：算給您看（`Proposal.savings()`，選配）

照 AI GO Sales Demo 首頁「算算能省多少」的邏輯：先不用數字看以前和之後，再估成時間和錢。放在「第一個月」之後、「怎麼走」之前。

- **算式同 Sales Demo**：新增 `scripts/savings.py`，算式、常數（一年 264 個工作天、被問一次 3 分鐘）、公版假設
  （系統接手 60%、人力成本 260 元／小時、毛利率 20%）都照 `SavingsCalculator.tsx` 的 `compute()`
- **依使用者給的情境估算，不一定要有具體數字**：客戶講過的用 `said()`；沒講的依情境推估範圍用 `guess(低, 高, why=…)`
  （一律給範圍、`why` 必填）；推不出來的那一格不放。範圍一路算到結果（例：16,000–31,500 元）
- **第 1 頁「以前和之後差在哪」**：1～4 個痛點（題目、客戶的回答、以前、之後），不用數字。沒給任何數字時只出這一頁
- **第 2 頁「照您的情況估」**：每格數字標「您說的／依情境推估／公版假設」與怎麼來的；結果（每人每天多出的時間、一年省下的時數、
  人力成本、救回的毛利、每月效益）；頁尾印算法與公版假設的來源
- **回本門檻（有價格與來源才放）**：`price=dict(amount, per, source)` → 每月要省下幾小時、要救回幾張單才打平
- 情境、每格數字、結果、價格自動列進承諾清單；沒呼叫 `impact()` 時，每月效益自動放進第 2 頁概要的數字列

### 文件與測試

- `proposal.md`「算給您看」一節、頁序表、`write()` 會擋的；`prompts.md` §15 第 5 點改成問情境；範本與大綱範例
- `tests/test_savings.py`：算式與 Sales Demo 相同、部分輸入、範圍、來源必填、回本門檻、提案頁面與承諾清單

## 0.19.0 — 2026-12-09

**行為變更**：業務提案的第 2 頁變成「概要」，目錄移到第 3 頁（其他簡報不變）。不用改 `proposal_content.py`。

### 業務提案第 2 頁：概要（一頁看完）

老闆可能只看一頁。概要自動從後面的內容組出來，不用另外寫：

- 封面那句話 → **最先感受到的幾件事**（標題＋一句少掉什麼麻煩＋哪一週看得到）→ **省多少**（選配）→
  **怎麼走**（各階段、整體多久與什麼時候確定、建議方案）→ **下一步**（怎麼回覆、回覆之後會發生什麼）
- `first()` 的每件事多一個選配欄位 `short`：概要用的那一句（≤ 44 字）；省略就用 `text` 的第一句，太長則不放、不截斷
- **`Proposal.impact(total, unit, rows, basis, source)`（新，選配）**：量化的好處，顯示成概要頁的深色數字列
  （總數＋現在 → 之後的對比＋預估註記）。`basis`、`source` 必填，數字自動列進承諾清單；沒有講得出來源的數字就不要放
- 概要頁不列進目錄

### 文件與測試

- `proposal.md`（頁序表、寫法：第 2 頁要能單獨看懂、省多少有來源才放）、`prompts.md` §15／§16、`brand.md`、範本與大綱範例
- `tests/test_proposal.py`：概要頁內容與位置、`short`、沒有方案頁時、`impact()` 的顯示／承諾清單／必填／用語檢查

## 0.18.0 — 2026-12-06

**破壞性**：業務提案現在一定要有 `p.plan()`。照 0.17.0 寫的 `proposal_content.py` 會被擋下，補上
`p.plan(fit="方案名", why="為什麼適合")`，或確定不放時寫 `p.plan(skip="原因")`。

### 業務提案預設放「適合的方案」

AI GO 不只有線上版；提案沒講，客戶可能因為「資料不能上雲」就直接不考慮。

- **`references/plans.md`（新）**：公版方案表——線上版、地端安裝版＋AI 仍用線上、私有雲安裝版＋AI 仍用線上、
  地端安裝版＋AI 也用地端、私有雲安裝版＋AI 私有雲部署，各自的前置準備、額外固定成本（不含 AI GO）、AI 運算成本、
  流量與容量限制、適合對象、資安政策、FDE 加購規定；附「怎麼依資安政策與現有設備選方案」對照表與版本日期
- **`scripts/plans.py`（新）**：讀方案表、查詢（`python plans.py "線上版"`）
- **`Proposal.plan(fit, why, alt=None, alt_why="", skip="")`（新，必填）**：`fit` 是建議的方案名、`why` 是客戶的情況。
  產生兩頁（排在「怎麼走」之後）：「建議用『…』」（條件與成本、適合對象與資安政策、另一個選擇）＋
  「AI GO 不只有線上版：N 種方案」（整張公版比較表，建議欄標出來）
- **數字只從公版來**：條件與成本不在提案裡寫，方案頁註明公版日期、金額為概估、不含 AI GO 本身的費用；
  建議方案與比較表都列進承諾清單（來源：公版方案表＋版本）。`why` 裡自己寫金額一樣會被擋
- 公版名詞表加「LLM」，方案頁自動附解釋
- 文件：`proposal.md`（PP0 問資安政策與現有設備、新增「適合的方案」一節、頁序表）、`prompts.md` §15／§16、
  `SKILL.md` 原則 19、範本與大綱範例

### 測試

`tests/test_proposal.py` 加方案頁（預設必填、建議欄標示、整張表、承諾清單、skip 要原因、方案名與 alt 檢查、數字不能寫在 why）與方案表讀取

## 0.17.0 — 2026-12-06

**破壞性**：業務提案的產出從「手機單頁網頁（單一 HTML）」改成**另一份 16:9 簡報 PDF**（和其他簡報同一套 AI GO 母版）。
0.16.0 當天改版，網頁版不保留。照 0.16.0 寫的 `proposal_content.py` 要改三處：拿掉 `nav=`、`also` 補 `title`、
`questions(rows, title=…)` 的 `title` 拿掉；輸出改跑 `render.mjs`。

### 業務提案改成 16:9 簡報 PDF

- **`scripts/proposal_kit.py`**：`Proposal` 改成沿用 `Deck`（母版、目錄、頁尾、版面檢查都一樣），頁序固定：
  封面 → 目錄 → 您要的結果 → 第一個月（總覽）→ 有畫面的事各一頁 → 怎麼走 → 誰來幫您 → 想請您幫忙的 → 名詞說明
  → 完整工作清單（每頁最多 8 項、各頁平均）→ 確認與回覆 → 封底。頁面由 `write()` 產生，不接受手排的頁
- **回覆方式**：改成文字回覆——回一句「照這樣進行」，或告訴顧問項目編號（例：「A2 要改、C3 先不用」）；最後一頁寫明兩種回覆與下一步
- **畫面**：用相對路徑引用（`render.mjs` 轉 PDF 時內嵌），深色框上標「示範畫面／示意畫面」，旁邊放哪一週看得到、要先知道的事與公版說明
- **草稿**：檔名接「草稿」、封面製作日旁有草稿章、每頁右上角有草稿標記；`write(approved_by=…)` 才出正式檔
- **輸出與檢查**：`render.mjs`（同名 PDF、版面／目錄／獨立性檢查、超過 20 MB 自動壓縮）＋ G4 逐頁目視，和其他簡報一致
- 頁標題（目標、第一個月、怎麼走、每件事）限 30 字；`p.term()` 改名 `p.explain()`（原名和 `Deck.term()` 終端框衝突）
- 承諾清單、每件事掛時間、用語檢查、公版名詞自動解釋、`mock_shot.mjs` 示意畫面都不變；示意畫面寬度預設 760px
- **移除**：`scripts/proposal.js`、`scripts/proposal_check.mjs`、`tests/proposal_page.test.mjs`（網頁版專用）
- 文件：`references/proposal.md` 改寫（PP4／PP5、頁序表、G4），`SKILL.md`、`prompts.md` §0／§16、`brand.md`、`writing-guide.md`、README 同步

### 測試

`tests/test_proposal.py` 改寫（固定頁序、目錄四組、手排頁會擋、工作清單平均分頁、畫面各一頁與標示、草稿標記與檔名、頁標題長度）

## 0.16.0 — 2026-12-06

**行為變更**：Phase 0 第二題「其他文件」從單選（都不用／測試指引／進度報告／兩者都要）改成多選
（測試指引／進度報告／業務提案；都不需要就不選）。

### 業務提案（第七種用途）

會議後給還沒簽約的客戶決策者的**手機單頁網頁**（單一 HTML）。和功能展示分開：功能展示只寫現在做得到的事，
業務提案寫的是還沒做的事，所以另有一套依據與關卡。**不需要已經有 app**。

- **`scripts/proposal_kit.py`（新）**：`Proposal` 固定四章——您要的結果 → 第一個月 → 怎麼走、誰來幫您、想請您幫忙的 → 確認與回覆。
  工作清單預設「照這樣」，客戶只改例外（這項要改／先不用），上方有「N 項要改」計數；按傳送時把回覆組成文字（含項目編號）
  交給手機分享，不能分享就複製。**頁面沒有任何外部資源、不連任何伺服器**
- **每件事掛時間**：工作項目一定要標在 `roadmap()` 的哪個階段；第一個月的每件事要寫哪一週；整體時間要配「什麼時候確定」
- **承諾清單**：文字裡的時間、日期、金額、保障、頻率都要用 `p.commit(原文, source=…)` 登記來源，沒登記、或登記了文件裡卻沒有的都會擋；
  `write()` 印出清單並另存「… 承諾清單.md」。**沒給 `approved_by` 只出草稿**（檔名接「草稿」、頁首草稿條）
- **畫面三種來源**：`p.demo()`（demo app 截圖，標「示範畫面」）、`p.mock()`（依客戶情景畫的，標「示意畫面」並自動附「系統還沒做」的說明）、不放。
  圖片內嵌；手機上可以點圖放大
- **`scripts/mock_shot.mjs` ＋ `mock.css`（新）**：示意畫面——用積木寫 HTML 片段，轉成 PNG，右下角押「示意畫面」
- **`scripts/proposal_check.mjs`（新）**：結構、獨立檔案、手機寬版面、互動走一遍（改項目、小問題、補充、分享／複製兩種傳送）、
  從打開到傳送沒有任何網路請求；`--png` 產手機與桌機每屏預覽，`--final` 擋草稿
- 用語檢查：內部講法（`glossary.md`「統一說法」）、開發用語（沿用進度報告的清單）、推銷語、疑似密碼；作者文字一律跳脫
- 檔名：`AI GO 客戶名 [App名] 業務提案 YYYYMMDD.html`
- 文件：`references/proposal.md`（PP0～PP5、GP1 承諾清單核准、GP2 逐屏目視）、`prompts.md` §15／§16、
  `writing-guide.md`「業務提案」、範本 `proposal_content.example.py`／`proposal.outline.example.md`／`mock.example.html`

### 公版名詞表

- **`references/glossary.md`（新）**：所有對客戶的文件共用。要解釋的詞（FDE、現場評估、驗收條件、回覆時間、示範畫面、示意畫面、試跑）
  各有公版解釋與「不是什麼」；直接用的詞（首月、專屬群組、窗口…）；內部講法的統一說法；**時間的寫法**（寫日期含星期、
  相對時間加起算點、範圍帶條件、每件工作掛時間）。初版，待業務與 FDE 主管確認
- **`scripts/glossary.py`（新）**：讀名詞表、查詢、掃描文字。業務提案裡出現要解釋的詞，沒放在指定位置的會自動收進「名詞說明」
- `writing-guide.md`：名詞表有列的詞照公版寫

### 其他

- `scripts/chrome.mjs`（新）：不需要登入的腳本共用的 Chrome 啟動
- `Deck(purposes=["業務提案"])` 會報錯並指向 `proposal_kit`

### 測試

`tests/test_proposal.py`（章節與必填、工作掛階段、承諾沒來源／過期會擋、序數與會議日不算承諾、草稿與核准、用語與密鑰、
跳脫、公版名詞自動解釋、畫面內嵌與標示、名詞表讀取）、`tests/proposal_page.test.mjs`（實際開頁面跑 `proposal_check.mjs`，需要 Chrome）

## 0.15.3 — 2026-11-17

### 修正

- **元素描述只給字串會找不到**：`c.click(".sel")`、`c.expectVisible(".sel")` 這類只傳選擇器字串的寫法，
  內部查找把字串當物件讀 `s.sel`，結果變成查 `*`、點到第一個元素。現在字串自動當成 `{ sel }`
- **整合測試文件**：`c.run` 的 `root` 是 shadow root 時沒有 `innerText`，要用 `textContent`（否則文字檢查永遠不成立）

## 0.15.2 — 2026-11-15

### 修正

- **doctor 誤報「npm 套件要重裝」**：原本比 `package-lock.json` 與 `node_modules/.package-lock.json` 的修改時間，
  但 skill 自動更新（git reset）會更新 lock 的時間，內容沒變也被判成要重裝——每個使用者每次同步後都會誤報。
  改成比內容：lock 要的每個套件版本跟已裝的不同或沒裝才算，並列出是哪些套件；其他平台的選配套件、開發用套件不算

## 0.15.1 — 2026-11-15

### 環境檢查與安裝引導

- **`scripts/doctor.py`（新）**：一次檢查 Node 18+、npm 套件（puppeteer-core）、Chrome、Python 套件（pillow、pypdf）、
  ffmpeg（`--video` 時必要）、Ghostscript（選配）；缺的印出用途與這台電腦適用的安裝指令，結束碼 1。
  零相依，什麼都還沒裝也能跑；skill 自動更新換了 `package-lock.json` 但沒重裝時也會抓到
- **SKILL.md**：選完用途接著跑 doctor，缺東西先引導使用者裝好再開始，不要做到一半才失敗；
  `npm install` 被 agent 權限擋下時請使用者核准或自己執行，不繞過
- `check_update.py` 提示依賴有變時，同樣說明被擋下怎麼辦，並提示裝完跑 doctor
- 找不到 puppeteer-core／ffmpeg 的錯誤訊息都指向 doctor；`references/video.md` 錄影前先跑 `doctor.py --video`
- `package-lock.json` 補上 0.14.0 加的 `ffmpeg-static`（之前沒同步）

### 測試

`tests/test_doctor.py`（npm 套件未裝／已裝／過期、ffmpeg 尋找順序與安裝提示、ffmpeg 只在影片時必要）

## 0.15.0 — 2026-11-15

**行為變更**：功能展示影片的鏡頭預設會動（推近／拉回）；錄功能展示時建議加 `--dsf 1.8`。操作說明影片維持固定全景。
所有錄影的游標改成沿弧線移動。舊的錄影資料夾可以直接重跑後製。

### 功能展示影片：鏡頭推近與拉回、貝茲曲線

- **游標沿貝茲弧線移動**（`scripts/motion.mjs`，新）：三次貝茲曲線、往上拱的不對稱弧線，速度用 cubic-bezier 緩動（慢 → 快 → 慢），
  不再走直線；真的滑鼠跟著同一條路徑，hover 效果和畫面上的游標同步
- **鏡頭推近與拉回**（`scripts/video_zoom.py`，新；`video_post.py --zoom auto|on|off`、`--zoom-scale`，預設 1.5 倍）：
  - 每一步在讀字幕的停格裡推近到要操作的地方；點下去（打字、選值則是做完）才拉回全景看結果
  - 接下來的變化都還在近景裡（同一張表單連續填欄位）就留在近景、跟著游標橫移；有大變化跑到近景外（彈出視窗、換頁、
    列表更新）就拉回——用既有的逐格變化偵測判斷
  - 推近、拉回、橫移都用 cubic-bezier 緩動；裁切範圍帶小數逐格算（Pillow），不會一格一格抖
  - 點擊圈跟著畫面放大；字幕、字卡、快轉標示在推近之後才燒，固定不動
  - 母片用原始解析度（最多輸出的 2 倍）渲染：`record.mjs --dsf 1.8` 錄 2880×1620，推近 1.5 倍後仍是原生解析度
- `record.mjs`：打字、選值的事件多記 `end`（做完的時刻），鏡頭等它做完才拉回
- `record.mjs` 新增 `v.fill(spec, 值, 字幕)`：日期、時間欄位用鍵盤打會落在錯的欄段，改用原生 setter 直接填值
- `record.mjs`：`events.jsonl`／`session.json` 改在組片之前寫；ffmpeg 失敗時畫格留在 `_frames`，補好 ffmpeg 手動組片即可，
  不必重錄（重錄會再建一次測試資料）
- 字幕自動避開操作點：要點的按鈕落在畫面最下面 20%（例：對話框右下角的「儲存」）時，這一步的字幕改放上方；
  推近時用近景裡的位置判斷（`video_post.caption_on_top`）

### 實測

standardsme 租戶：業務管理「我的名單」新增客戶 → 商機詳情「開立合約」→ 合約管理填項目、儲存草稿、開立，
同一份計畫錄成操作說明（95 秒）與功能展示（77 秒，`--dsf 1.8`）。跨兩個 App 的影片在 `present.config.json` 設 `app_name`
（否則片名取錄完當下的頁面標題）。
- GV 多一項：推近時目標在畫面裡、結果在全景看得到、不會頻繁推拉

### 測試

`tests/test_video_zoom.py`（緩動、推近範圍、鏡頭關鍵格、連續步驟橫移、變化是否跑出近景、原始秒 → 成片秒、字幕避開操作點、zoom_pass 合成影片）、
`tests/motion.test.mjs`（弧線、緩動、控制點不出畫面、移動時間）。

## 0.14.0 — 2026-11-15

**行為變更**：選了操作說明或功能展示，Phase 0 多問一題「格式：簡報 PDF／影片／兩者都要」。只選影片的用途不放進
`Deck(purposes=[…])`。其他用途、既有的 deck_content.py 都不受影響。

### 新的交付格式：操作影片（MP4）

操作說明與功能展示可以輸出成有字卡與字幕的 1920×1080 MP4（＋同名 SRT）。一個用途一支影片，不像 PDF 合成一份；
操作說明一支 ≤ 10 分鐘（超過就拆，`--part`），功能展示 1～3 分鐘。

- **`scripts/record.mjs`**（新，主要錄法）：沿用 `lib.mjs` 的登入與元素查找，照錄影計畫（`video.plan.mjs`）操作網頁，
  用 Chrome screencast 錄 1920×1080（視窗 1600×900 × dsf 1.2）。畫面上有游標、點擊圈、逐字輸入；每一步的字幕時間精確到格。
  計畫 API：`chapter`／`go`／`click`／`type`／`select`／`say`／`scroll`／`waitFor`／`hold`，spec 穿過 shadow DOM。
  計畫中斷照樣存下錄到的部分並回傳 1
- **`scripts/video_post.py`**（新，後製）：
  - 太慢：靜止 > 1.2 秒壓成 0.6 秒；> 4 秒壓成 1.2 秒並標「快轉 ▶▶ 略過 N 秒」；一小塊轉圈的載入圖示也算靜止
  - 太快：每一步前凍結「動作前」那一格 1～3 秒，字幕和藍圈先出現，依字數（`--cps`）讀得完才動
  - 片頭（用途、App、租戶、製作日）→ 章節字卡（功能展示多一行「這能幫你做什麼」）→ 內容 → 片尾（AI GO、Urfit）
  - 操作說明字幕帶步驟編號、功能展示不編號；MP4 內嵌章節；同名 SRT；`sheet.png` 成片總表（GV 用）
  - 檔名照規則：`AI GO 租戶名 App名 操作說明 YYYYMMDD.mp4`（租戶名、App 名錄影時自動取得）
- **`scripts/record_desktop.py`**（新，退路）：ffmpeg 錄桌面視窗／螢幕／區域，給瀏覽器以外的畫面或 computer use；
  `say`（動作前）／`did`（動作後）／`chapter`／`stop`，後製自動對到畫面變化。目前只支援 Windows
- **ffmpeg**：`npm install` 會裝 `ffmpeg-static`（optionalDependencies）；也可用 PATH 上的 ffmpeg 或環境變數 `FFMPEG`

### 文件與範本

新增 `references/video.md`（格式表、V1 計畫～V4 交付、字幕寫法、關卡 GV 成片檢查、桌面錄影）、
`templates/video.plan.example.mjs`；`templates/outline.example.md` 加「影片分鏡」（G1 一起核准）；SKILL.md（description、
用途總表、Phase 0 第三題、快速開始、核心原則 18、檔案表）、`prompts.md` §0、`workflow.md`、README。

### 測試

`tests/test_video.py`（檔名、錨點、靜止偵測與轉圈判斷、剪輯表與凍結時間、時間格式；有 ffmpeg 時跑合成影片 probe）、
`tests/fixtures/video-demo.html`＋`video.plan.mjs`（端到端錄影用的示範頁）。

## 0.13.0 — 2026-11-02

**行為變更**：Phase 0 第二題從「進度報告 要／不用」改成「其他文件：都不用／測試指引／進度報告／兩者都要」；
第一題改叫「簡報 PDF」。舊的 deck_content.py 不用改。`render.mjs` 改成照 HTML 的頁面尺寸輸出（16:9 簡報輸出不變）。

### 第六種用途：測試指引

給客戶端**要動手測系統的人**（店長、客服、QA、驗收人員）一份 A4 直式、可列印填寫的 PDF：用哪個身分登入、照什麼步驟做、
每一步應該看到什麼畫面、怎麼打勾、不對時怎麼回報。參考 Bauerfeind 智能客服中心「AI 自動回覆測試指引」（2026-10-16）的結構，
做成任何 app 都能用的版本。和整合測試（我們跑完交結果）分開。

- **`scripts/guide_kit.py`**（新）：`Guide` 沿用 `Deck` 的截圖、元件與品牌，頁序固定——封面 → 目錄 → 測試準備 → 身分與帳號 →
  怎麼執行 → 測試流程（一條一頁）→ 權限檢查 → 判定標準 → 回報方式 → 總檢查清單 → 問題回報單 → 送出前確認。
  `roles()`、`flow()`（至少一條）、`report()` 必填；目錄、怎麼執行、判定標準、兩張表單、封底自動產生
- **流程頁**：身分／帳號代碼／前置條件／預估時間 → 步驟表「操作｜預期畫面｜✓」→ 預期畫面截圖（≤ 2 張）→ 通過／不通過判準 → 整條結果列（P M F B N、測試者、日期、回報單）
- **權限檢查**：功能 × 身分矩陣，每格一個勾選框；總檢查清單每個身分自動多一列
- **判定與回報**：P 通過／M 需改善／F 不通過／B 卡住／N 不適用、嚴重度高中低、重大問題（發現就回報）；回報到／給誰／期限、
  一則回報的 8 個欄位、回覆時效（`sla` 有寫才放）、自動用第一條流程產填空範例
- **擋錯**：缺身分／流程／回報方式、流程用了沒列的身分、步驟沒寫預期畫面、流程名 > 20 字或 > 12 步、權限表欄數不對、文件裡出現「密碼：…」這類密鑰
- **`scripts/guide.css`**（新）：疊在 `deck.css` 之後，A4 畫布、可列印字級、勾選框、填空線、表單格
- **`render.mjs`**：頁面尺寸讀第一個 `.slide`（簡報 1600×900、測試指引 A4）；A4 預覽 PNG 用 2 倍解析度
- **`deck_kit.py`**：用途加「測試指引」；`Deck(purposes=[…"測試指引"])` 會報錯並指向 `guide_kit`；檔名規則支援 `AI GO 租戶名 App名 測試指引 YYYYMMDD`

### 文件與範本

新增 `references/test-guide.md`（TG0～TG6、關卡 GH1 大綱核准／GH2 照指引親自走一遍、頁序與 API、判定與統計）、
`templates/guide_content.example.py`、`templates/guide.outline.example.md`；SKILL.md（description、用途總表、Phase 0、快速開始、
核心原則 17、檔案表）、`prompts.md`（§0 兩題改版、§13 範圍、§14 走一遍）、`workflow.md`、`writing-guide.md`「測試指引」、
`layout-guide.md`「測試指引頁」、`pitfalls.md`「測試指引」、`brand.md`、README

### 測試

- `tests/test_guide.py`（13 項）：檔名、Deck 擋測試指引、必填、固定頁序、目錄連結、流程／身分／權限驗證、回報頁內容、密鑰攔截、清單與目錄分頁、封面範圍；共 137 項
- 以範本實際渲染 13 頁 A4 PDF：目錄頁碼、版面檢查通過；16:9 簡報渲染不變

## 0.12.0 — 2026-10-07

**行為變更**：Phase 0 從一題四選改成**一次問兩題**——「PDF 文件」（操作說明／測試報告／功能展示／整合測試，多選）＋
「進度報告」（要／不用）。AskUserQuestion 每題最多 4 個選項，五種用途放不下一題。舊的 deck_content.py 不用改。

### 第五種用途：整合測試

交付前把 app **每一頁、每個可點的 UI、每條端到端流程都實際點跑一次**，判斷有沒有壞、畫面與訊息合不合理。
PDF 報告裡**通過的逐條文字描述、免截圖；未通過與疑慮逐項截圖＋說明**。和「測試報告」（只整理既有數據）分開。

- **測試架構**（`references/integration-test.md`）：IT0 範圍與安全 → IT1 盤點 → IT2 測試計畫（**GT1 使用者核准**）→ IT3 準備資料 →
  IT4 執行 → IT5 判讀（**GT2 每個問題看過截圖**）→ IT6 報告 → IT7 交付、問要不要修。四個測試層：冒煙（每頁載入）、
  UI 巡檢（每個可點元素）、端到端（核心流程，結果對回後端）、表單驗證；另可加權限等群組
- **`scripts/itest.mjs`**（新）：照 `itest.plan.mjs` 執行。`t.smoke()`、`t.sweep({ route, prepare })`、`t.case({...}, fn)`、`t.skip({ reason })`；
  案例 API 有 `expectVisible／expectGone／expectText／expectNoText／expectUrl／doubt／note／allow／api／acceptDialogs`，操作自動記成報告上的步驟。
  `--list` 不開瀏覽器列出案例（給 GT1）；指定群組只重跑那幾組、其他組結果保留
- **自動偵測**（`scripts/itest_core.mjs`）：JS 例外、API 5xx（未通過）／4xx（疑慮）、console 錯誤、連線失敗、畫面露出堆疊／錯誤名稱／
  `[object Object]`（未通過）、`undefined`／`NaN`／`null`／`Invalid Date`／JSON 錯誤原文／沒代換的變數（疑慮）、錯誤提示框、空白頁、
  卡在載入中、橫向捲軸、**點了沒有任何反應**、原生對話框（預設按取消）。未通過自動重跑一次判斷偶發或重現
- **安全**：巡檢只點不會改資料的元素——刪除、儲存、送出、確定、匯出、登出、付款等字、submit、開關與勾選、外部連結一律略過，改由端到端在測試資料上測
- **證據**：每個案例截一張全頁 `shots/it-<編號>.png`，問題處（出錯的字、點的按鈕、斷言對象）自動編號標框；元素被重繪掉時標點擊前的位置
- **判讀檔 `itest/review.json`**：執行後自動補未判讀的骨架；每個未通過／疑慮要寫一句白話 `judgement`（≤ 90 字），未通過要寫 `severity`（高／中／低）；
  可改判（誤判 → 通過、看了不合理 → 疑慮）；重跑過的判讀自動過期；修好重測通過的填 `fixed`
- **`Deck.itest()`**（新）：一行產生測試範圍與結果（數字卡、測試層統計、環境）→ 問題一覽 → 每個問題一頁（截圖＋步驟／預期／實際／建議）→
  通過項目（文字逐條、分頁）→ 未測項目與原因。沒判讀完不出報告。`write()` 印出問題清單供交付回報
- 用途順序：功能展示 → 測試報告 → **整合測試** → 操作說明；檔名例 `AI GO 展示公司 訂單中心 整合測試 20261007.pdf`
- **`lib.mjs`**：新增 `mode: "url"`（不登入，直接開 base＋route，本機開發伺服器用）與 `api(path, {method, body})`（用同一登入身分打平台 API）；
  圖解標號可直接給視窗座標 `{n, rect}`

### 文件與範本

SKILL.md（description、用途總表、Phase 0、快速開始、核心原則 16）、新增 `references/integration-test.md`、`prompts.md`（§0 兩題、§10 範圍與安全、
§11 盤點、§12 判讀）、`workflow.md`、`writing-guide.md`「整合測試」、`layout-guide.md`「整合測試頁」、`pitfalls.md`「整合測試」、`brand.md`、README；
新增 `templates/itest.plan.example.mjs`、`templates/itest.outline.example.md`，`present.config.example.json` 加 `itest` 區塊

### 測試

- `tests/test_deck_itest.py`（8 項）：頁序、改判、fixed、GT2 未判讀／過期、嚴重度、分頁、與操作說明合成
- `tests/itest_runner.test.mjs`（`node --test tests/*.test.mjs`）：規則單元測試＋對 `tests/fixtures/itest-app.html`（故意放了例外、NaN、
  沒反應的按鈕、刪除鈕、表單驗證）實跑一次並核對每一個判定

## 0.11.0 — 2026-10-04

**行為變更**：PDF／HTML 檔名加上用途。之前照舊檔名寫好的 `render.mjs --html "…"` 指令要換成 `write()` 印出的新檔名。

### 檔名加上用途

- 規則改為 **「AI GO 租戶名 App名 用途 YYYYMMDD」**：用途照 Phase 0 選的 PDF 類，依「功能展示 → 測試報告 → 操作說明」
  用「・」串。例：`AI GO 展示公司 訂單中心 功能展示・操作說明 20261004.pdf`。同一天分開產不同用途不會再撞名
- `deck_filename(tenant, app, made, ext, purposes=())`；`Deck.filename()`／`write()` 依 `purposes` 自動帶入，HTML `<title>` 同步
- 進度報告存檔建議同一規則：`AI GO 租戶名 App名 進度報告 YYYYMMDD.txt`，附圖接「_附圖1.png」…
- 文件：SKILL.md、`brand.md`「檔名」、`workflow.md`、`progress-report.md`、README、範本與腳本說明
- 測試：`test_deck_purposes.py` 加檔名測試（單選、多選順序、同日不撞名、`write()` 預設路徑與 `<title>`）；共 116 項

## 0.10.0 — 2026-10-04

⚠️ **破壞性**：(1) `Deck(...)`／`Deck.from_meta(...)` 必須給 `purposes=[…]`（舊的 deck_content.py 加上
`purposes=["操作說明"]` 即可，輸出不變）；`acceptance()` 拿掉 `after_toc`，且要 purposes 有「測試報告」。
(2) 交付通知改名進度報告：`scripts/handoff.py` → `scripts/progress.py`、`handoff.json` → `progress.json`，
只給 FDE（拿掉 `audience: rd`），`meeting` 必填。

### 第一步一定先選用途（Phase 0）

Skill 定位從「操作手冊產生器」改成「AI GO 交付文件產生器」。每次製作的第一步，用 AskUserQuestion（多選、至少一種）
讓使用者選用途，不從需求推測、不沿用上次：

| 用途 | 產出 |
|---|---|
| 操作說明 | 原本的手冊流程（P0～P7） |
| 進度報告 | 文字訊息（issue #8 收斂在這裡），只給 FDE、一週一則、週會前 48 小時 |
| 測試報告 | 原本的「驗收數據章」搬過來，只用既有數據 |
| 功能展示 | 新：每個重點功能一頁、全頁截圖＋一句「這能幫你做什麼」，不教操作 |

- **deck_kit**：`Deck(purposes=…)` 必填、只收 PDF 類；多選合成一份 PDF，內容頁自動排成
  「功能展示 → 測試報告 → 操作說明」（同用途照呼叫順序；封面、目錄、封底不動）。
  選了卻沒內容頁、或有頁屬於沒選的用途 → `write()` 報錯。`d.section(用途)` 切換自訂頁的歸屬。
  封面標題、眉標依用途產生（只有操作說明仍是「後台操作手冊」）；沒選操作說明時目錄不放讀法列
- **`d.showcase(feature, value, shot, notes)`**（新）：功能展示頁。value ≤ 40 字、notes ≤ 5、整段 ≤ 12 頁；
  沒有 notes 時截圖放大、不畫編號
- **測試報告**：`acceptance()` 只在選了測試報告時能用；不再於大綱階段問「要不要放」——選了就做，
  找不到既有數據就請使用者提供或拿掉這個用途，仍不另外跑測試
- **目錄**：同一欄疊多組時，組標題改算 3 列（實測約 2.6 列；功能展示＋測試報告＋開始之前疊三組時原本會超出下緣）

### 進度報告（原交付通知）

- 只給 FDE：拿掉 RD 用法與「今天起第 2 個工作日」的期限；`meeting` 必填，回覆期限預設週會開始前
- **附圖**（新）：`items[].images` 放截圖路徑，訊息寫「畫面：附圖 1、附圖 2」（有 AI 時標在上段），檔案不存在或不是圖片就報錯；
  `--out 進度報告.txt` 會把附圖複製成「進度報告_附圖1.png」…；有附圖時提醒逐張過 G2。下段給 AI 的不提附圖
- 改名：`references/handoff.md` → `references/progress-report.md`、`templates/handoff.example.json` → `progress.example.json`、
  刪除 `handoff.rd.example.json`、`tests/test_handoff.py` → `test_progress.py`

### 文件

SKILL.md（description、用途總表、Phase 0、核心原則 0／13～15）、`workflow.md`（Phase 0 與各用途對照）、
`prompts.md`（§0 選用途、§1、§8 測試報告、§9）、`writing-guide.md`（功能展示、測試報告）、`layout-guide.md`、
`pitfalls.md`、`brand.md`、`progress-report.md`、README；範本 `deck_content.example.py`（purposes、功能展示頁）、`outline.example.md`

### 測試

新增 `tests/test_deck_purposes.py`（用途必填與驗證、排序、section、showcase 上限與版面、讀法列）；
`test_deck_acceptance.py`、`test_progress.py` 依新規則改寫；全部 115 項

## 0.9.1 — 2026-10-04

### 交付通知修正（審查發現）

- **對方有 AI、這週有好幾件事時**：上段原本只列功能名，看不到每件做了什麼，需求方無從判斷「是不是我要的」。
  改成一件一行「一、「功能」：做了什麼」
- **安全檢查漏看預期結果**：「按「儲存」→ 預期：客人收到推播」原本會過。`expect` 也檢查危險動作
- **週會時間帶時區會當掉**（`2026-10-07T14:00:00+08:00`）：改成換算成台灣時間
- **週會當天開過了還不算過期**：期限改用時間點比（只寫日期＝那天結束前）；`meeting` 已過但 `reply_by` 還沒到時提醒確認週會日。
  `reply_by` 也可以寫到時間（`2026-10-06 18:00`）
- **禁用詞回到 issue 清單**：拿掉自行加的「後端、前端、資料庫、伺服器、快取、原始碼、資料結構、錯誤代碼、資料中心」等
  （「資料中心」是客戶畫面看得到的名稱）；英文叫法照樣由英文通則擋。「分支機構」不再被「分支」誤擋
- **危險動作拿掉「移除」「封存」**：「按「移除」把篩選條件拿掉」這類無害操作不再被擋
- **「404 頁面」漏擋**：「頁」「行」不再當數量單位
- **整則超過 10 步提醒**（FDE 一週一則後總步數沒上限）
- `handoff.md` 範例改成範本的實際輸出（原本少第 4 步與單件連結）
- 補記 0.9.0 漏寫的：測試用參數 `--today` 改名 `--now`（可寫到時間）
- 測試：`tests/test_handoff.py` 32 項

## 0.9.0 — 2026-10-04

⚠️ **破壞性（交付通知輸入檔）**：`handoff.json` 格式改了——拿掉 `site`、`mode`、`ai_helper`、`changes`，
改成 `items`（每件事＋步驟）＋必填 `with_ai`；FDE 必填 `meeting`。0.8.0 的輸入檔要照
`templates/handoff.example.json` 重寫。手冊流程不受影響。

### 交付通知修正（issue #8 回饋）

- **不分測試站、正式站**：`url` 就是交付站，每次問使用者要連結。拿掉 `site` 與「只在測試站才產 AI 段」的規則；
  給 AI 的規則改成「只在這個網址上操作」
- **不讀客戶資料**：拿掉「看客戶資料『會用 AI 開發的人』那一欄」。改成每次問使用者對方有沒有會用 AI 的人，
  填 `with_ai: true／false`；沒填直接報錯（不能預設、不能猜）
- **FDE 一週一則**：一則涵蓋這週所有做好的事（每件 1～5 步）＋要對方決定的事，週會前 **48 小時**交
  （`meeting` 寫到時間，不到 48 小時提醒）；回覆期限預設＝週會開始前。本週薄版併進這則，拿掉 `mode: weekly`
- RD 照舊做完就交；只有一件事時版面同 0.8.0
- 有 AI 時：決定的事放上段給人，不給 AI；下段多件事分「一、二、」，回報「每個功能的每一步」
- 範本：`handoff.example.json` 改成 FDE 週交付、新增 `handoff.rd.example.json`、刪除 `handoff.weekly.example.json`
- 文件：`handoff.md` 重寫、`prompts.md` §9 改成每次要問的兩件事、`pitfalls.md`、SKILL.md、README
- 測試：`tests/test_handoff.py` 改寫（28 項）

## 0.8.0 — 2026-10-04

### 交付通知（新入口，issue #8）

RD 或 FDE 做完一件事，產出一則可以直接貼給需求方的短訊息，不再只回「做好了」、不再靠人轉述。
和操作手冊是兩個入口：不走 P0～P7。**只產文字，不自動發送。**

- **`scripts/handoff.py`**（標準函式庫）：讀 `handoff.json` 組訊息，固定五段——做好了什麼／在哪裡看（測試站或
  正式站＋連結）／驗什麼怎麼驗（1～5 步）／何時回覆「可以」或「不行」（日期含星期）／不行回給誰、附什麼
- **需求方有 AI 時**：`ai_helper` 有填且在測試站 → 上下兩段。上段給人看（不列步驟、看完 AI 回報後回覆），
  下段整段貼給對方的 AI：只在測試站、不刪資料、不送訊息、用已登入的瀏覽器；每步「做什麼。預期：…」；
  固定回報格式（通過／不通過＋截圖＋看到什麼）。在正式站就只產給人看的版本
- **本週薄版**（`mode: weekly`）：只放本週變動和要對方決定的事（問句＋選項）
- **用語檢查**：開發用語、英文與縮寫（白名單外一律擋）、錯誤代碼、內部叫法；「」裡（照畫面抄的字）與網址不檢查。
  `--ui disc/ui.json` 把畫面上的英文加進白名單，並核對「」裡的字在畫面上找得到
- **安全檢查**：步驟不能有刪除、清空、發送、推播、退款…；訊息不能有帳號密碼、金鑰、帶 token 的網址
- **回覆期限**：`reply_by`；沒寫時 FDE 用週會前一天，其他用今天起第 2 個工作日；FDE 沒在週會前 2 天交會提醒
- 檢查沒過 exit 1、只印哪一句哪個詞，不印訊息（避免把沒改好的版本貼出去）
- 文件：`references/handoff.md`（新）、`prompts.md` §9、`pitfalls.md`「交付通知」、SKILL.md 入口與 description 觸發詞、README
- 範本：`templates/handoff.example.json`、`templates/handoff.weekly.example.json`
- 測試：`tests/test_handoff.py`（26 項：五段、上下兩段切換、正式站退回、期限、用語、白名單、ui.json、安全、薄版、CLI）

## 0.7.0 — 2026-09-29

### 驗收數據章（選配）

開發歷程有重要測試數據（例：OCR 辨識準確度、AI 判斷正確率）時，大綱階段問使用者要不要放進手冊；
同意才放，預設是**目錄後第一章**、1～2 頁，只寫指標、定義、結果、樣本、日期與測試範圍。
沒找到就不問、不出這章；不為了手冊另外跑測試。

- **`Deck.acceptance(cards, rows, note, sources)`**：上方 ≤ 4 張指標卡（大數字＋名稱＋一句定義）、
  下方「指標｜定義｜結果｜樣本｜測試日期」表 ≤ 8 列、底部一句測試範圍。最多 2 頁，超過上限直接報錯。
  寫在哪都會被移到目錄後（`after_toc=False` 照呼叫順序）
- **`sources` 必填**：來源不印進手冊，`write()` 時印出來供 G3 查證與 P7 交付回報
- **目錄**：分隔頁之前的頁依 part 分組；「驗收數據」與「開始之前」疊在第一欄，四個 PART 仍一頁放完
- 流程：`workflow.md` P1 盤點、P2 詢問、P5 查證、P7 回報；`prompts.md` §1 第 6 問、新增 §8 盤點與詢問範本
- 寫作：`writing-guide.md`「不插播」加驗收數據例外（範圍很窄）、新節「驗收數據」、頁型表；
  `layout-guide.md` 版面規格；`pitfalls.md` 四條（沒問就放、美化數字、工程測試當品質、另外跑測試）
- 範本：簡報範本加一頁發票 OCR 示範；大綱範本加選配章與固定詢問；SKILL.md 核心原則 13
- 測試：`tests/test_deck_acceptance.py`（8 項：位置、順序、上限與必填檢查、來源不入 HTML、目錄疊欄）

## 0.6.1 — 2026-09-29

### 修正

- **`render.mjs` 大份手冊產 PDF 逾時**：`page.pdf()` 沿用 puppeteer 預設 30 秒，頁多、全頁截圖多時
  （回報案例：52 頁、11.7 MB，約需 1 分鐘）會丟 `TimeoutError`，PDF 與預覽 PNG 都沒產生。
  改為預設 10 分鐘，可用 `--pdf-timeout <秒>` 調整；CDP 指令上限（`protocolTimeout`，預設 180 秒）一併拉高，
  否則實際上限仍卡在 3 分鐘

## 0.6.0 — 2026-09-29

**行為變更**：每份手冊一定有目錄頁；交付的 PDF 超過 20 MB 會自動整份壓縮。
⚠️ **破壞性（依賴）**：新增 Python 依賴 **pypdf**，請執行 `pip install pypdf`（Ghostscript 選配）。
沒裝的話，PDF 超過 20 MB 時壓縮會失敗、`render.mjs` exit 1。

### 目錄頁（必備、自動產生）

- **`Deck.toc()`**：`write()` 時依實際頁序產生——分隔頁＝分組（PART 標籤＋標題）、每頁標題＝一列＋頁碼、
  底部讀法列（原本導讀頁的編號／情境 → 結果／注意）。沒呼叫也會**自動插在封面後面**，不能省略
- 列多時自動切 dense 字級；一個 PART 超過 18 頁拆成「（續）」欄，4 欄放不下拆成「目錄（續）」頁；讀法列放不下就省略
- 每頁帶 `id="pNN"`，目錄列是可點的內部連結；PDF 另依分隔頁與頁標題產生**書籤側欄**（`outline: true`）
- **分隔頁頁目自動列**：`divider(..., items=None)` 自動列出本部分每頁標題與頁碼；手寫 `items` 照舊
- `raw(..., title=)`：自訂頁給標題才會列進目錄
- `render.mjs` 檢查目錄存在、每列頁碼等於連到的頁，不過就 exit 1
- 範本：導讀頁併入目錄頁、前置頁移到第一個分隔頁之前、B／C 補分隔頁；`writing-guide.md` 頁型表「導讀」改「目錄」

### PDF 大小與獨立性

- **`scripts/compress_pdf.py`**（新）：整份 PDF 壓縮。有 Ghostscript 用 pdfwrite `/printer`→`/ebook`；
  否則 pypdf 無損整理＋把內嵌圖片重編 JPEG（品質 85 → 75 → 65 → 60，後兩階長邊縮到 2560／1920）。
  每一階都驗證頁數、頁面尺寸、每頁圖片數、內部連結、書籤不變，且無外部參照、字型已內嵌，取第一個壓進上限的版本
- **`render.mjs`**：PDF 超過 `--max-mb`（預設 20）自動呼叫壓縮；原檔搬到 `disc/…original.pdf`。
  壓到底線仍超過 → **exit 2**：正式檔名已換成最小版，交付前要問使用者（直接交付／分冊／減頁），同意即可交付。
  `--no-compress` 可關閉。預覽 PNG 用原始畫質產生
- **獨立性檢查**：`render.mjs` 擋下網路圖片、背景圖網址、iframe／video／object（exit 1）；
  `compress_pdf.py --check` 確認成品圖片與字型都內嵌、沒有外部參照
- `workflow.md` P6／P7、`layout-guide.md`（目錄規格、G4、常見修法）、`brand.md` 固定頁、`pitfalls.md`、SKILL.md 核心原則 11、12
- 測試：`tests/test_deck_toc.py`（目錄位置、頁碼、續頁、分隔頁頁目、跳脫）、
  `tests/test_compress_pdf.py`（壓縮、超標 exit 2、原檔保留、連結與書籤保留；需 pypdf＋Pillow，沒裝跳過）

## 0.5.0 — 2026-09-29

### 瀏覽器以外的畫面：終端框、桌面視窗截圖、桌面操作工具退路

- **`Deck.term()` 終端框**：終端指令不截圖，把指令與實際輸出渲染成品牌深色終端（`redact` 遮密鑰）；
  新頁型「指令」
- **`scripts/desktop_shot.py`**（新，標準函式庫）：依視窗標題／整個螢幕／區域截圖，寫進同一份 `shots.json`
  （`kind: "desktop"`），整個視窗／螢幕 `Deck.shot()` 自動包**視窗框**（深色列＋視窗標題），`--region`／`--from`
  裁的局部不包框；`fig()` 新增 `frame` 參數。Windows 用 Win32／GDI 零相依、
  已處理 DPI；macOS 走 osascript＋screencapture、Linux 走 xdotool＋import，盡力支援；`--from` 裁既有圖
  （agent 桌面操作工具存下來的）需要 Pillow；`--list` 列可見視窗
- **`s.desktop(name, opts)`**：截圖計畫裡直接呼叫，桌面截圖與瀏覽器截圖同一份計畫、可單獨重跑
- `screenshot-guide.md` 新節「瀏覽器以外的畫面」：決策表（能渲染就不截圖、能腳本就不手動、手動只當退路）、
  桌面截圖的 G2 額外檢查、桌面操作工具的限制；`prompts.md` §1 加問「有沒有瀏覽器以外的步驟」；
  `pitfalls.md` 補終端入鏡、通知入鏡、標題找不到、DPI；範本補指令頁、桌面視窗頁、desktop 群組
- `tests/test_desktop_shot.py`：PNG 編碼、參數解析、manifest 併寫、deck_kit 視窗框與終端框；Windows 上另測真實擷取

## 0.4.0 — 2026-09-29

**行為變更**：截圖時發現 app 的 bug，過確認清單後**直接修好上線、重拍、繼續**，不再徵詢；
只有改資料結構、改對客人的外送行為、修法不確定、平台問題四種例外才停下來問。

- **只寫功能與操作，不插播**（`writing-guide.md` 新節、SKILL.md 核心原則 10）：禁寫開發歷史、設計理由、
  技術架構、比較與評價、查證依據、製作過程；介紹只在封面一句話與導讀頁；附刪除測試。
  G3 查證加「🚫 插播」結論；大綱不設簡介章；`pitfalls.md` 記「探勘讀過的設計脈絡會滲進手冊」
- **截圖中順帶驗收**（`workflow.md` P4 新節、SKILL.md 核心原則 6）：五項確認清單（重現、對照後端、
  非資料問題、非平台規則、非截圖方式）→ 用 aigo-builder 修 → 發布 → 只重拍受影響群組 → 繼續。
  修了什麼記進 app 評估紀錄、交付時在對話裡列出，不寫進手冊。`screenshot-guide.md`／`pitfalls.md`
  補「看起來像 bug 其實不是」：簽核攔截、冷啟動 503、空資料、程式點擊；G2 回報格式加「確認依據」欄

## 0.3.0 — 2026-09-28

📣 **0.2.0 以前的安裝沒有自動更新**：請手動更新一次（git 安裝在 skill 目錄執行
`git pull`；複製式安裝重新下載），之後的新版就會自動同步。

### Skill 自我更新機制（移植自 aigo-builder）

- 新增 `scripts/check_update.py`（零相依）：比對本地與遠端 `VERSION`，遠端較新時**不詢問、
  直接把本機所有已註冊安裝強制同步到遠端 main**（git：`fetch` → `reset --hard` → `clean -fd`；
  複製式：`main.zip` 鏡像覆蓋）。本地版本高於遠端或不在 main／master 的 git 副本視為開發副本，略過
- 檢查頻率：遠端 `VERSION` 快取 3 小時、版本比對每次都做、同步失敗 3 小時內不重試；
  沒新版時靜默
- 狀態檔 `~/.aigo/present_update_check.json`，與 aigo-builder 分開（共用會被 builder 的 main 覆蓋）
- 同步後比對 npm 依賴（`package.json` 依賴欄位＋`package-lock.json` 套件清單，排除版本號），
  有變就要求執行 `npm install`
- SKILL.md 新增「Phase -1：Skill 自我更新」；README 新增「保持更新」
- 新增 SessionStart hook 範本 `resources/hooks/`（Claude Code、Codex）
- 新增 `tests/test_check_update.py`（29 項，零相依，Python 3.9＋）

## 0.2.0 — 2026-09-28

- **樣式統一為 AI GO 品牌 B2B 母版**（`references/brand.md`）：品牌藍 #1F80FF、Inter＋Noto Sans TC、每頁左緣藍條、
  母版三欄卡片與表格樣式、深底封面／分隔頁／封底、注意框改深底收束卡；移除自訂品牌色參數
- **封面押製作日**（`Deck(made=…)`，預設今天台灣時間）；封面帶 AI GO 圖標與租戶／App／版本資訊列；新增 `back_cover()`
- **檔名固定為「AI GO 租戶名 App名 YYYYMMDD」**：`Deck.filename()`／`write()` 自動套用，PDF 與 HTML 同名
- `discover.mjs` 自動取租戶名（/auth/me）與 App 名（頁面標題）寫進 `disc/meta.json`；`Deck.from_meta()` 讀取
- 全頁截圖自動包深色瀏覽器框（品牌規則：產品截圖不裸貼）；`slide(bg="soft")` 淺灰襯底
- `render.mjs` 新增「擠壓重疊」檢查（flex 壓扁造成截圖與表格重疊）
- 版面規格改為內容區 1392×650、並排圖每張 ≤ 680

## 0.1.0 — 2026-09-28

- 初版：七階段流程與四道關卡（需求確認、大綱核准、截圖驗收、說法查證、逐頁目視）
- 腳本：`lib.mjs`（登入、shadow DOM 查找、全頁／局部聯集截圖與圖解座標、mouseClick）、`discover.mjs`、`shoot.mjs`、`prep_state.py`、`deck_kit.py`＋`deck.css`、`render.mjs`（含溢出檢查）、`contact_sheet.py`
- 範本：設定檔、截圖計畫、11 種頁型的簡報內容、大綱提案
- 指引：寫作（情境 → 結果）、截圖、版面、提示詞、踩雷清單
- 來源：一支 LINE AI 客服後台 40 頁操作手冊的實作經驗
