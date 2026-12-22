# -*- coding: utf-8 -*-
"""ai-go-app-present：業務提案——會議後給客戶決策者的 16:9 簡報 PDF（AI GO 品牌母版，另一份、不和交付文件合成）。

讀者是還沒簽約的客戶決策者（老闆、店長）：看完知道「我們聽到的目標 → 第一個月會看到什麼 → 接下來怎麼走、誰來幫忙
→ 照這樣進行就回覆」。和功能展示不同：這份寫的是**還沒做的事**，所以每個時間、數字、保障都要有來源（承諾清單），
沒核准只會出草稿。**不需要已經有 app**：畫面可以用 demo app 的截圖（示範畫面）、依客戶情景畫的示意畫面，或完全不放。

內容檔（見 templates/proposal_content.example.py）這樣用：

    from proposal_kit import Proposal
    p = Proposal(client="晴天烘焙坊", by="王小明", meeting="2026-12-05", reply_via="LINE")
    p.hero("訂單都在同一個地方，**不靠誰的記憶**", lead="…")
    p.goal(title=…, outcomes=[(標題, 說明), …])                       # 您要的結果（必填）
    p.market(skip="原因")                                              # 現在大家怎麼做（公版市場數據，**自動放**；不放才寫這行）
    p.first(title=…, feels=[dict(when="第 2–3 週", title=…, text=…, screen=p.mock("mocks/a.png", "…"),
                                 limit="…不是…")], weeks=[("第 1 週", "…"), …])      # 第一個月（必填）
    p.roadmap(title=…, total="約 4–6 個月", basis="現場評估後確認各階段細節", source="12/5 會議",
              phases=[("第一步", "現場評估", "…"), ("首月", "…", "…"), …])           # 怎麼走（必填）
    p.plan(fit="地端安裝版＋AI 仍用線上", why="您提到資料要留在店裡的主機…")        # 適合的方案（預設要放；不放寫 skip=原因）
    p.impact(total="42–81", unit="小時／每月", rows=[("更新交期", "每天 2 小時", "15 分鐘")],
             basis="預估，以實際使用後的數字確認", source="12/5 會議")          # 省多少（選配；放在概要頁）
    p.savings(scene="三位同仁處理訂單，旺季一天三四十張…", source="12/5 會議＋依情境推估",    # 算給您看（選配）
              pains=[dict(q="同一張單要打幾次？", answer="三次以上", before="…", after="…")],     # 不用數字
              inputs=dict(orders=said(30, 40), minutes=guess(8, 12, why="同類客戶一張約十分鐘")))  # 依情境估，每格標來源
    p.who(cards=[dict(title="專屬工程師", term="FDE", points=[…]), …])   # 誰來幫您（選配）
    p.asks([("指定一位窗口", "平常由他和我們對接"), …])                  # 想請您幫忙的（必填）
    p.items([("A1", 標題, 說明, "首月"), …])                            # 完整工作清單（必填；每項掛一個階段）
    p.questions([("現場評估哪個時段方便？", ["平日白天", "平日晚上", "週末"])])   # 選配
    p.confirm(next_step="收到後，我會跟您約現場評估的時間，接著送上報價單。")       # 確認與回覆（必填）
    p.commit("30 分鐘內有人回覆", source="公版：技術支援條款")           # 承諾清單：文字裡的每個時間／數字／保障
    p.write()                         # 草稿；承諾清單經使用者核准後 p.write(approved_by="王小明 2026-12-06")

頁序固定（寫的順序不影響）：封面 → 概要（一頁看完）→ 目錄 → 您要的結果 → 現在大家怎麼做（公版數據，自動）→ 第一個月（總覽＋每張畫面一頁）→ 算給您看（選配）→ 怎麼走 → 適合的方案（建議＋方案比較）
→ 誰來幫您 → 想請您幫忙的
→ 名詞說明 → 完整工作清單 → 確認與回覆 → 封底。

write() 會擋：缺必填章節、工作項目沒掛階段、文字裡有沒登記來源的承諾、登記了卻沒寫進文件的承諾、內部講法與推銷語、
密碼金鑰。公版名詞（references/glossary.md）出現就自動附解釋。輸出 HTML，PDF 用 render.mjs 產同名 .pdf
（版面、目錄、獨立性檢查與 20 MB 壓縮都和其他簡報一樣）。
"""
import datetime as _dt
import os
import re
import sys
from html import escape
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import glossary as _gl  # noqa: E402
import market as _mk  # noqa: E402
import plans as _pl  # noqa: E402
import savings as _sv  # noqa: E402
from deck_kit import LOGO, PROPOSAL, Deck  # noqa: E402
from progress import BANNED, BANNED_OK  # noqa: E402
from savings import guess, said  # noqa: E402,F401  （內容檔用：from proposal_kit import Proposal, said, guess）

DEMO, MOCK = "示範畫面", "示意畫面"
P_GOAL, P_FIRST, P_ROAD, P_CONFIRM = "您要的結果", "第一個月", "怎麼走", "確認與回覆"
P_SAVE, PAINS, SCENE_MAX = "算給您看", (1, 4), 90
HYPE = ("強大", "無縫", "大幅提升", "顛覆", "賦能", "業界領先", "領先業界", "完美", "革命性", "一站式", "最先進")
OUTCOMES, FEELS, WEEKS, PHASES, WHO, IMPACT_ROWS = (2, 5), (1, 4), (2, 5), (2, 5), (1, 4), (1, 4)
SHORT_MAX = 44          # 概要頁每件事底下那一句的長度上限
ITEMS_MAX, ITEMS_PER_PAGE, ASKS_MAX, QUESTIONS_MAX, OPTIONS, TERMS_PER_PAGE = 20, 8, 4, 3, (2, 4), 6
HERO_MAX, TITLE_MAX, ITEM_TITLE_MAX = 30, 30, 26
_BAD = set('<>:"/\\|?*')
_BOLD = re.compile(r"\*\*(.+?)\*\*")
_ID = re.compile(r"[A-Z][0-9]{1,2}")
_SECRET = re.compile(r"(密碼|password|passwd|pwd|token|api[ _-]?key|secret)\s*[:：=]\s*[^\s<＿_]", re.I)
_QUOTE = re.compile(r"「[^」]*」")
_N = r"[0-9０-９]+(?:\.[0-9]+)?"
_C = r"[一二兩三四五六七八九十半]+"
# 序數（第 2–3 週、第一個月、第 3 步）是在講順序，不算承諾：先遮掉再找
_ORDINAL = re.compile(rf"第\s*(?:{_N}|{_C})(?:\s*[–\-~～至到]\s*(?:{_N}|{_C}))?\s*(?:個)?(?:週|星期|天|個月|月|年|步|階段|次|章|站|件|項)")
PROMISES = (
    ("時間", re.compile(rf"(?:{_N}(?:\s*[–\-~～至到]\s*{_N})?|{_C})\s*(?:分鐘|小時|個工作天|工作天|天|週|個星期|星期|個月|年)")),
    ("日期", re.compile(r"[0-9]{1,2}\s*/\s*[0-9]{1,2}(?!\s*[0-9])|[0-9]{1,2}\s*月\s*[0-9]{1,2}\s*[日號]")),
    ("金額", re.compile(rf"(?:NT\$|＄|\$)\s*[0-9,]+|{_N}\s*(?:元|萬|億|%|％|折)")),
    ("保障", re.compile(r"退款|退費|不收費|免費|保證|保固|賠償|無條件|(?<!不)一定|絕對|零風險|永久|不限次")),
    # 頻率只抓「我們多久做一次」的服務（每週回報、每天備份）；「每天的生產單」這種功能描述不算
    ("頻率", re.compile(r"每(?:天|日|週|月|季)(?:都)?(?:會)?(?:備份|回報|更新|檢查|巡檢|開會|報告|對帳|維護|拜訪)|隨時|全天候|全年無休|24\s*小時")),
)


def proposal_filename(client, made, ext=".pdf", app="", draft=False):
    """檔名規則：「AI GO 客戶名 [App名] 業務提案 YYYYMMDD」；承諾清單還沒核准時後面接「草稿」。"""
    clean = lambda t: "".join("_" if ch in _BAD else ch for ch in str(t)).strip()
    mid = f"{clean(app)} " if app else ""
    return f"AI GO {clean(client)} {mid}{PROPOSAL} {made:%Y%m%d}{' 草稿' if draft else ''}{ext}"


class ProposalError(ValueError):
    pass


class Proposal(Deck):
    """業務提案。16:9（1600×900），樣式沿用 deck.css＋proposal.css；內容區約 1392×650。"""

    def __init__(self, client, by, meeting, by_title="AI GO 系統顧問", company="適才科技 URFiT", reply_via="LINE",
                 app="", made=None, doc="需求確認表", allow=(), glossary=None, plans=None, market=None):
        """client＝客戶名（照客戶自己的叫法）；by＝署名的顧問（收回覆的人）；meeting＝這份提案依據的那次會議日期（ISO）。
        reply_via＝客戶用什麼回覆（LINE、Email…）；app＝已有 demo app 時的 App 名（沒有就不填）；
        doc＝這份文件對客戶的名稱；allow＝這次放行的詞（客戶自己會講的內部講法）。"""
        for k, v in (("client", client), ("by", by), ("meeting", meeting)):
            if not str(v or "").strip():
                raise ProposalError(f"Proposal() 要給 {k}")
        super().__init__(tenant=client, app=app, purposes=[PROPOSAL], shots=".", made=made, title=doc)
        self.client, self.by, self.by_title, self.company = client, by, by_title, company
        self.reply_via, self.doc, self.allow = reply_via, doc, tuple(allow)
        self.meeting = _dt.date.fromisoformat(meeting) if isinstance(meeting, str) else meeting
        if self.meeting > self.made:
            raise ProposalError(f"會議日 {self.meeting} 在製作日 {self.made} 之後：提案是會議後整理的")
        self.glossary = glossary or _gl.load()
        self.plans = plans or _pl.load()
        self.marketdata = market or _mk.load()
        self._plan, self._market_skip = None, ""
        self._hero = self._goal = self._first = self._road = self._who = self._asks = self._confirm = None
        self._items, self._questions, self._commits = [], [], []
        self._prose, self._explained, self._screens, self._draft = [], set(), [], True
        self._impact, self._lintonly, self._savings = None, [], None

    @staticmethod
    def _check_purposes(purposes):
        return (PROPOSAL,)

    @property
    def name(self):
        return f"{self.app} {self.doc}" if self.app else self.doc

    def filename(self, ext=".pdf"):
        return proposal_filename(self.client, self.made, ext, self.app, self._draft)

    # 頁序固定、頁面由 write() 產生：不接受手排的頁
    def slide(self, *a, **kw):
        raise ProposalError("業務提案的頁序固定：用 p.goal()／p.first()／p.roadmap()…，不手排頁面")

    raw = divider = cover = back_cover = toc = section = slide

    # ───────────── 文字 ─────────────
    @staticmethod
    def _plain(s):
        return _BOLD.sub(r"\1", str(s or "")).strip()

    def _t(self, s, where=None, hl=False):
        """作者寫的文字 → HTML：一律跳脫，**粗體**（hl＝標題裡的重點色），換行變 <br>。where 有給就列入檢查。"""
        s = str(s or "").strip()
        if where and s:
            self._prose.append((where, self._plain(s)))
        tag = '<span class="hl">\\1</span>' if hl else "<b>\\1</b>"
        return _BOLD.sub(tag, escape(s)).replace("\n", "<br>")

    def _need(self, where, **fields):
        for k, v in fields.items():
            if not self._plain(v):
                raise ProposalError(f"{where} 要寫 {k}")

    def _short(self, where, title, limit=TITLE_MAX):
        if len(self._plain(title)) > limit:
            raise ProposalError(f"{where} 的標題 ≤ {limit} 字（是頁標題，也會進目錄）：{self._plain(title)}")

    @staticmethod
    def _count(where, rows, lo_hi, what):
        lo, hi = lo_hi
        if not lo <= len(rows) <= hi:
            raise ProposalError(f"{where} 的{what}要 {lo}～{hi} 個（現在 {len(rows)} 個）")

    # ───────────── 畫面：示範畫面（demo app 截圖）／示意畫面（依情景畫的）─────────────
    def demo(self, path, caption):
        """demo app 的截圖（shoot.mjs 拍的）。圖上會標「示範畫面」。"""
        return self._screen(path, caption, DEMO)

    def mock(self, path, caption):
        """依客戶情景畫的示意畫面（mock_shot.mjs 轉的圖）。圖上會標「示意畫面」，圖旁自動附「系統還沒做」的說明。"""
        return self._screen(path, caption, MOCK)

    def _screen(self, path, caption, kind):
        p = Path(path).resolve()
        if not p.is_file():
            raise ProposalError(f"找不到畫面檔：{path}（示意畫面先用 mock_shot.mjs 轉成圖）")
        self._need(f"{kind} {p.name}", caption=caption)
        raw = p.read_bytes()
        if raw[:8] == b"\x89PNG\r\n\x1a\n":
            w, h = int.from_bytes(raw[16:20], "big"), int.from_bytes(raw[20:24], "big")
        else:
            try:
                from PIL import Image
                with Image.open(p) as im:
                    w, h = im.size
            except ImportError:
                raise ProposalError(f"畫面檔用 PNG，或先裝 Pillow（pip install pillow）才讀得到尺寸：{p.name}") from None
        s = dict(path=p, caption=caption, kind=kind, w=w, h=h)
        self._screens.append(s)
        return s

    def _fig(self, s, maxw, maxh):
        """畫面包深色框（框上標示範畫面／示意畫面），下面是圖說。圖用相對路徑引用，render.mjs 轉 PDF 時內嵌。"""
        k = min(maxw / s["w"], (maxh - self._BAR) / s["h"], 1.6)
        W, H = round(s["w"] * k), round(s["h"] * k)
        src = quote(os.path.relpath(s["path"], self._out.parent).replace("\\", "/"))
        alt = escape(f"{s['kind']}：{self._plain(s['caption'])}")
        return (f'<figure class="p-fig"><div class="shot framed window" style="width:{W}px;height:{H + self._BAR}px">'
                f'<div class="bar"><i></i><i></i><i></i><span>{s["kind"]}</span></div>'
                f'<div class="img" style="height:{H}px"><img src="{src}" alt="{alt}"></div></div>'
                f'<div class="cap">{self.chip(s["kind"], "info")} {self._t(s["caption"], "圖說")}</div></figure>')

    # ───────────── 公版名詞 ─────────────
    def explain(self, name):
        """在這個位置放公版解釋（references/glossary.md），回傳 HTML；who() 卡片用 term="FDE" 就會放。"""
        n, plain, isnt = _gl.define(name, self.glossary)
        self._explained.add(n)
        return (f'<div class="p-term"><b>{escape(name)} 是什麼？</b>{escape(plain)}'
                + (f'<span>{escape(isnt)}</span>' if isnt else "") + "</div>")

    # ───────────── 章節 ─────────────
    def hero(self, title, lead=""):
        """封面：一句話講客戶要的結果（用客戶自己的話；**重點**會上色），≤ 30 字。lead＝這是哪次會議後整理的、怎麼看。"""
        self._need("hero()", title=title)
        self._short("hero()", title, HERO_MAX)
        self._hero = dict(title=title, lead=lead)

    def goal(self, title, outcomes, lead="", context="", note=""):
        """您要的結果（必填）。title＝用客戶的話重述目標（頁標題）；outcomes＝[(結果, 說明)] 2～5 個，一件接一件；
        context＝客戶講過的現況（會議裡他自己說的）；note＝範圍說明（例：兩間店都適用，建議先從哪一間開始）。"""
        self._need("goal()", title=title)
        self._short("goal()", title)
        outcomes = [tuple(o) for o in outcomes]
        self._count("goal()", outcomes, OUTCOMES, "結果")
        for o in outcomes:
            if len(o) != 2 or not self._plain(o[0]) or not self._plain(o[1]):
                raise ProposalError("goal() 的 outcomes 每個要是 (結果, 說明)")
        self._goal = dict(title=title, outcomes=outcomes, lead=lead, context=context, note=note)

    def market(self, skip):
        """現在大家怎麼做：公版市場數據一頁（references/market.md），**不用呼叫就會自動放**在「您要的結果」之後。
        這位客戶不適合放（例：他已經決定要做、只談細節）→ p.market(skip="原因")，原因會印在承諾清單裡。
        數字與說法一律讀公版數據表，不在提案裡改。"""
        if not self._plain(skip):
            raise ProposalError('market() 只用來不放這一頁，要寫原因：p.market(skip="原因")；要放就不用呼叫')
        self._market_skip = self._plain(skip)

    def first(self, title, feels, weeks, lead="", also=None):
        """第一個月（必填）：客戶最先感受到的幾件事＋首月逐週怎麼走。有畫面的事另外各一頁。
        feels＝[dict(when, title, text, screen=None, limit="", short="")] 1～4 個：when＝哪一週看得到（必填）；
          short＝第 2 頁概要用的那一句（少掉什麼麻煩，≤ 44 字；省略＝用 text 的第一句）；
          screen＝p.demo(…)／p.mock(…)／不放；limit＝「這不是什麼」（例：時間是估算，不是定位），有就寫。
        weeks＝[(第幾週, 做什麼)] 2～5 列，寫到週；also＝dict(title, text, screen)：多一頁補充畫面（例：手機上也看得到）。"""
        self._need("first()", title=title)
        self._short("first()", title)
        feels = [dict(f) for f in feels]
        self._count("first()", feels, FEELS, "感受")
        for i, f in enumerate(feels, 1):
            if len(self._plain(f.get("short"))) > SHORT_MAX:
                raise ProposalError(f"first() 第 {i} 件事的 short ≤ {SHORT_MAX} 字（概要頁用的那一句）")
        for i, f in enumerate(feels, 1):
            for k in ("when", "title", "text"):
                if not self._plain(f.get(k)):
                    raise ProposalError(f"first() 第 {i} 件事沒有 {k}"
                                        + ("：每件事都要寫哪一週看得到" if k == "when" else ""))
            self._short(f"first() 第 {i} 件事", f["title"])
        weeks = [tuple(w) for w in weeks]
        self._count("first()", weeks, WEEKS, "週次")
        if any(len(w) != 2 or not self._plain(w[0]) or not self._plain(w[1]) for w in weeks):
            raise ProposalError("first() 的 weeks 每列要是 (第幾週, 做什麼)")
        if also is not None:
            also = dict(also)
            if not also.get("screen") or not self._plain(also.get("text")):
                raise ProposalError("first() 的 also 要有 text 和 screen（補充畫面那一頁）")
            also.setdefault("title", "手機上也看得到")
            self._short("first() 的 also", also["title"])
        self._first = dict(title=title, feels=feels, weeks=weeks, lead=lead, also=also)

    def roadmap(self, title, total, basis, phases, source, lead="", unchanged=""):
        """接下來怎麼走（必填）。total＝整體多久（例：約 4–6 個月）；basis＝這個範圍什麼時候確定（必填，例：現場評估後確認）；
        phases＝[(階段, 做什麼, 說明)] 2～5 個，階段名就是工作清單 items() 用的時間（例：首月／首月之後／再之後）；
        source＝這些時程的來源（會議紀錄、FDE 估時…），進承諾清單；unchanged＝這段期間客戶現在的做法哪些照常。"""
        self._need("roadmap()", title=title, total=total, source=source)
        self._short("roadmap()", title)
        if not self._plain(basis):
            raise ProposalError("roadmap() 要寫 basis：整體時間只寫範圍、不寫什麼時候確定，客戶會當成承諾")
        phases = [tuple(ph) for ph in phases]
        self._count("roadmap()", phases, PHASES, "階段")
        if any(len(ph) != 3 or not self._plain(ph[0]) or not self._plain(ph[1]) for ph in phases):
            raise ProposalError("roadmap() 的 phases 每個要是 (階段, 做什麼, 說明)")
        names = [self._plain(ph[0]) for ph in phases]
        if len(set(names)) != len(names):
            raise ProposalError("roadmap() 的階段名重複：" + "、".join(names))
        self._road = dict(title=title, total=total, basis=basis, phases=phases, source=source, lead=lead,
                          unchanged=unchanged)

    def plan(self, fit=None, why="", alt=None, alt_why="", skip=""):
        """適合的方案（**預設要放**）：AI GO 不只有線上版，簡報裡要告訴客戶哪一種方案適合他、其他還有哪些。
        fit＝建議的方案名（references/plans.md 方案表的欄名）；why＝為什麼適合（從會議裡他講的資安政策、現有設備來，必填）。
        alt／alt_why＝另一個可以考慮的方案與什麼情況下改用它（選配）。
        方案的條件與成本一律讀公版方案表，不在這裡寫數字。產生兩頁：建議方案、全部方案比較（建議的那一欄標出來）。
        真的不放（例：客戶已經簽了某個方案）→ p.plan(skip="原因")，原因會印在承諾清單裡。"""
        if self._plain(skip):
            if fit or alt:
                raise ProposalError("plan() 的 skip 和 fit 只能擇一")
            self._plan = dict(skip=self._plain(skip))
            return
        names = "／".join(self.plans["names"])
        if not self._plain(fit):
            raise ProposalError(f"plan() 要給 fit：建議這位客戶用哪個方案（{names}）。資安政策或現有設備不清楚就先問使用者")
        try:
            _pl.index(fit, self.plans)
            if alt:
                _pl.index(alt, self.plans)
        except KeyError as e:
            raise ProposalError(e.args[0]) from None
        if not self._plain(why):
            raise ProposalError("plan() 要寫 why：為什麼這個方案適合他（會議裡他講的資安政策、現有設備）")
        if alt and (_pl.norm(alt) == _pl.norm(fit) or not self._plain(alt_why)):
            raise ProposalError("plan() 的 alt 要是另一個方案，並寫 alt_why：什麼情況下改用它")
        self._plan = dict(fit=fit, why=why, alt=alt, alt_why=alt_why)

    def who(self, cards, title="誰來幫您", note=""):
        """誰來幫您（選配）：cards＝[dict(title, points=[…], term=None, kicker=None)] 1～4 張。
        points 每個是一句話，或 (一句話, 補一句「這不是什麼」)；term＝公版名詞（例："FDE"），卡片裡自動放解釋。
        note＝頁面導言（例：內容與費用寫在報價單裡）。"""
        cards = [dict(c) for c in cards]
        self._count("who()", cards, WHO, "卡片")
        for c in cards:
            if not self._plain(c.get("title")) or not c.get("points"):
                raise ProposalError("who() 每張卡要有 title 和 points")
        self._who = dict(cards=cards, title=title, note=note)

    def asks(self, rows, title="想請您幫忙的，只有這幾件", note=""):
        """想請您幫忙的（必填）：rows＝[(要做的事, 補充)] 1～4 件；寫得出來的才列，不要讓客戶猜還要準備什麼。
        note＝不用準備的事（例：名冊由專屬工程師和您的窗口一起整理，您不用準備）。"""
        rows = [((r, "") if isinstance(r, str) else tuple(r)) for r in rows]
        self._count("asks()", rows, (1, ASKS_MAX), "事")
        self._asks = dict(rows=rows, title=title, note=note)

    def items(self, rows):
        """完整工作清單（必填）：rows＝[(編號, 標題, 說明, 階段)]。編號像 A1、B2（回覆時用來指哪一項，同字母自成一組）；
        階段要是 roadmap() 的階段名——**每一項都掛一個時間**。每頁 8 項，自動分頁。"""
        rows = [tuple(r) for r in rows]
        if not rows:
            raise ProposalError("items() 至少一項")
        if len(rows) > ITEMS_MAX:
            raise ProposalError(f"工作清單最多 {ITEMS_MAX} 項：太細的合併成一項")
        seen = set()
        for r in rows:
            if len(r) != 4:
                raise ProposalError("items() 每項要是 (編號, 標題, 說明, 階段)")
            i, title, text, when = r
            if not _ID.fullmatch(str(i)):
                raise ProposalError(f"工作項目編號要像 A1、B2：{i}")
            if i in seen:
                raise ProposalError(f"工作項目編號重複：{i}")
            seen.add(i)
            if not self._plain(title) or len(self._plain(title)) > ITEM_TITLE_MAX:
                raise ProposalError(f"{i} 的標題要 1～{ITEM_TITLE_MAX} 字：{self._plain(title)}")
            if not self._plain(when):
                raise ProposalError(f"{i} 沒有掛階段：每一項工作都要標在哪個階段做")
        self._items = rows

    def questions(self, rows):
        """回覆時順便問的小問題（選配，≤ 3 題）：rows＝[(問題, [選項 2～4 個])]。只問會影響下一步的事。"""
        rows = [(q, list(opts)) for q, opts in rows]
        if len(rows) > QUESTIONS_MAX:
            raise ProposalError(f"小問題最多 {QUESTIONS_MAX} 題")
        for q, opts in rows:
            self._need("questions()", 問題=q)
            self._count(f"「{self._plain(q)}」", opts, OPTIONS, "選項")
        self._questions = rows

    def confirm(self, next_step, title=None, text=""):
        """確認與回覆（必填）。next_step＝客戶回覆之後會發生什麼（必填，例：我會跟您約現場評估，接著送上報價單）。
        title 省略＝「照這樣進行，回覆{by}就好」；text＝工作清單頁的導言（省略＝自動）。"""
        if not self._plain(next_step):
            raise ProposalError("confirm() 要寫 next_step：客戶回覆之後，下一步是什麼")
        title = title or f"照這樣進行，回覆{self._to()}就好"
        self._short("confirm()", title)
        self._confirm = dict(next_step=next_step, title=title, text=text)

    def impact(self, total, unit, rows, basis, source, title="省多少"):
        """省多少（選配）：量化的好處，放在第 2 頁概要的深色數字列。**會議裡談過、講得出來源的數字才放**，沒有就不要呼叫。
        total＝總數（例："42–81"）；unit＝單位（例："小時／每月"）；rows＝[(哪件事, 現在, 之後)] 1～4 列；
        basis＝這個數字怎麼來、準不準（必填，例：預估，以實際使用後的數字確認）；source＝來源，進承諾清單。
        這裡的數字自動列進承諾清單，不用另外 p.commit()。"""
        self._need("impact()", total=total, unit=unit, source=source)
        if not self._plain(basis):
            raise ProposalError("impact() 要寫 basis：數字是預估還是實測、什麼時候確認；只放數字客戶會當成保證")
        rows = [tuple(r) for r in rows]
        self._count("impact()", rows, IMPACT_ROWS, "對比")
        if any(len(r) != 3 or not all(self._plain(x) for x in r) for r in rows):
            raise ProposalError("impact() 的 rows 每列要是 (哪件事, 現在, 之後)")
        self._impact = dict(total=total, unit=unit, rows=rows, basis=basis, source=source, title=title)

    def savings(self, scene, pains, source, inputs=None, price=None, basis=_sv.BASIS, title="算給您看：以前和之後差在哪"):
        """算給您看（選配）：照 AI GO Sales Demo「算算能省多少」的邏輯與算式，依**使用者給的情境**估算。放在第一個月之後。
        scene＝使用者給的情境（一兩句：誰在做、量大概多少、卡在哪；≤ 90 字，印在試算頁）。
        pains＝[dict(q, before, after, answer="")] 1～4 題，**不用數字**：q＝用客戶的話問的痛點；answer＝他的回答
          （例：「十幾通以上」；沒問到就不寫）；before＝以前怎麼做；after＝之後怎麼做（只寫做得到的事）。
        inputs＝{格: said(數字)｜guess(低, 高, why=怎麼推的)}（選配）。格：people／orders／minutes／inquiries／errors／amount，
          假設 rate／wage／margin 沒給用公版預設。**客戶講過的用 said()；沒講的依情境推估範圍用 guess()，why 必填**；
          推不出來的那一格就不放——給幾格算幾格。完全不給＝只出「會差在哪」那一頁，不出數字。
        price＝dict(amount, per="年"｜"月", source)（選配）：有來源的價格才放，會多一塊「回本門檻」。
        source＝情境與數字的來源（哪次會議、誰說的），進承諾清單；basis＝這是估算、什麼時候確認。
        沒呼叫 impact() 時，估出來的每月效益會自動放進第 2 頁概要的數字列。"""
        self._need("savings()", scene=scene, source=source, basis=basis, title=title)
        self._short("savings()", title)
        if len(self._plain(scene)) > SCENE_MAX:
            raise ProposalError(f"savings() 的 scene ≤ {SCENE_MAX} 字：一兩句講情境就好，細節放在各格的 why")
        pains = [dict(x) for x in pains]
        self._count("savings()", pains, PAINS, "題目")
        for i, x in enumerate(pains, 1):
            for k in ("q", "before", "after"):
                if not self._plain(x.get(k)):
                    raise ProposalError(f"savings() 第 {i} 題沒有 {k}：每題要有問題、以前怎麼做、之後怎麼做")
        try:
            est = _sv.estimate(inputs, price)
        except _sv.SavingsError as e:
            raise ProposalError("savings()：" + e.args[0]) from None
        self._savings = dict(scene=scene, pains=pains, source=source, basis=basis, title=title, est=est)

    def commit(self, phrase, source):
        """承諾清單：文字裡出現的每個時間、日期、金額、保障、頻率，都登記「原文片語＋來源」。
        phrase 要和文件裡的字一模一樣（含數字與單位）；source＝會議紀錄、公司條款或使用者確認（例：「12/5 會議，老闆同意」）。"""
        if not self._plain(phrase) or not self._plain(source):
            raise ProposalError("commit(phrase, source) 兩個都要寫：承諾沒有來源就不能放進提案")
        self._commits.append((self._plain(phrase), self._plain(source)))

    # ───────────── 檢查 ─────────────
    def _scan(self):
        """作者寫的每段文字 → [(哪裡, 類型, 片語, 整句)]：還沒登記來源的承諾。"""
        own = {f"{self.meeting.month}/{self.meeting.day}", f"{self.meeting.month}月{self.meeting.day}日",
               f"{self.meeting.month}月{self.meeting.day}號"}
        phrases = [c[0] for c in self._commits]
        missing = []
        for where, text in self._prose:
            masked = _ORDINAL.sub(lambda m: "□" * len(m.group(0)), text)
            spans = []
            for ph in phrases:
                at = text.find(ph)
                while at >= 0:
                    spans.append((at, at + len(ph)))
                    at = text.find(ph, at + 1)
            for kind, rx in PROMISES:
                for m in rx.finditer(masked):
                    tok = m.group(0).strip()
                    if kind == "日期" and re.sub(r"\s+", "", tok) in own:
                        continue
                    if any(a <= m.start() and m.end() <= b for a, b in spans):
                        continue
                    if not any(x[0] == where and x[2] == tok for x in missing):
                        missing.append((where, kind, tok, text))
        return missing

    def _lint(self):
        issues = []
        text = "\n".join([t for _, t in self._prose] + self._lintonly)
        bare = _QUOTE.sub("", text)
        for w in self.allow:
            bare = bare.replace(w, "")
        for ok in BANNED_OK:
            bare = bare.replace(ok, "")
        for w, to in _gl.internal(bare, self.glossary):
            issues.append(f"內部講法「{w}」→ 改寫成「{to}」")
        for group, words in BANNED.items():
            for w in words:
                if w in bare:
                    issues.append(f"{group}「{w}」：客戶不會講這個詞，改成他看得到的結果")
        for w in HYPE:
            if w in bare:
                issues.append(f"推銷語「{w}」：改寫成它實際做什麼、會怎樣")
        leak = _SECRET.search(text)
        if leak:
            issues.append(f"疑似密碼或金鑰「{leak.group(0)}…」：不寫進提案")
        return issues

    def _schedule(self):
        """結構化的時程（階段、週次、每件事哪一週）→ 承諾清單的「時程」列；來源是 roadmap(source=…)。"""
        r, f = self._road, self._first
        rows = [f"整體 {self._plain(r['total'])}（{self._plain(r['basis'])}）"]
        rows += [f"{self._plain(a)}：{self._plain(b)}" for a, b, _ in r["phases"]]
        rows += [f"{self._plain(a)}：{self._plain(b)}" for a, b in f["weeks"]]
        rows += [f"{self._plain(x['when'])} 看得到：{self._plain(x['title'])}" for x in f["feels"]]
        for a, _, _ in r["phases"]:
            ids = [i for i, _, _, when in self._items if self._plain(when) == self._plain(a)]
            if ids:
                rows.append(f"{self._plain(a)} 的工作：{'、'.join(ids)}")
        return rows

    def commitments(self):
        """→ [(類型, 內容, 來源)]：承諾清單（時程＋文字裡登記的）。GP1 拿這份給使用者核准。"""
        src = self._plain(self._road["source"])
        rows = [("時程", x, src) for x in self._schedule()]
        im = self._impact
        if im:
            isrc = self._plain(im["source"])
            rows.append(("成效", f"{self._plain(im['total'])} {self._plain(im['unit'])}（{self._plain(im['basis'])}）", isrc))
            rows += [("成效", f"{self._plain(a)}：{self._plain(b)} → {self._plain(c)}", isrc) for a, b, c in im["rows"]]
        sv = self._savings
        if sv:
            ssrc, e = self._plain(sv["source"]), sv["est"]
            rows.append(("試算", f"情境：{self._plain(sv['scene'])}", ssrc))
            rows += [("試算", f"{x['label']} {x['text']} {x['unit']}〔{x['kind']}" + (f"：{x['why']}" if x["why"] else "") + "〕",
                      "公版（AI GO Sales Demo 試算）" if x["kind"] == _sv.DEFAULT else ssrc) for x in e["rows"]]
            for label, key in (("每月多出的效益", "monthly"), ("一年省下的時數", "yearly_hours"), ("省下的人力成本／年", "labor"),
                               ("救回訂單的毛利／年", "recovered")):
                if e[key]:
                    rows.append(("成效", f"{label} {e[key]}（{self._plain(sv['basis'])}）", ssrc + "；算式同 AI GO Sales Demo"))
            if e["breakeven"]:
                b = e["breakeven"]
                rows.append(("金額", f"{b['label']} {b['how']} ＝ 每月 {b['monthly']}；" + "；".join(f"{a} {v}" for a, v, _ in b["need"]), b["source"]))
        pl, P = self._plan, self.plans
        if pl and not pl.get("skip"):
            psrc = f"公版方案表 {P['version']}（references/plans.md）"
            for label, name in (("建議", pl["fit"]), ("另一個選擇", pl["alt"])):
                if name:
                    name = P["names"][_pl.index(name, P)]
                    rows.append(("方案", f"{label}「{name}」：" + "；".join(f"{a} {b}" for a, b in _pl.facts(name, P, fit=False)), psrc))
            rows.append(("方案", f"方案比較表：{len(P['names'])} 種方案的條件與成本整張放進簡報", psrc))
        elif pl:
            rows.append(("方案", f"不放方案頁：{pl['skip']}", "使用者確認"))
        mk = self.marketdata
        if self._market_skip:
            rows.append(("市場數據", f"不放「現在大家怎麼做」：{self._market_skip}", "使用者確認"))
        else:
            rows += [("市場數據", f"{x['who']} {x['num']}：{x['text']}", f"{x['source']}（{x['sample']}）；公版 {mk['version']}")
                     for x in mk["rows"]]
        for ph, source in self._commits:
            kind = next((k for k, rx in PROMISES if rx.search(ph)), "承諾")
            rows.append((kind, ph, source))
        return rows

    # ───────────── 頁面 ─────────────
    def _page(self, part, title, lede, body, kicker=None, bg="light"):
        Deck.slide(self, part, title, lede, body, kicker=kicker, bg=bg)

    def _kind_note(self, kind):
        _, plain, isnt = _gl.define(kind, self.glossary)
        self._explained.add(kind)
        return f'<div class="small">{kind}：{escape(plain)}{escape(isnt)}</div>'

    @staticmethod
    def _split(rows, size):
        """分頁，每頁最多 size 列；各頁列數盡量平均（10 列、每頁 8 → 5＋5，不要 8＋2）。"""
        pages = -(-len(rows) // size)
        per = -(-len(rows) // pages) if pages else size
        return [(k, rows[i:i + per]) for k, i in enumerate(range(0, len(rows), per))]

    def _to(self):
        """署名的人名：英文名前後加空格（回覆 YIAN 就好），中文名不加（回覆小安就好）。"""
        return f" {self.by} " if self.by.isascii() else self.by

    def _build(self):
        missing = [n for n, v in (("hero()", self._hero), ("goal()", self._goal), ("first()", self._first),
                                  ("roadmap()", self._road), ("plan()", self._plan), ("asks()", self._asks),
                                  ("items()", self._items), ("confirm()", self._confirm)) if not v]
        if missing:
            raise ProposalError("缺必填的部分：" + "、".join(missing) + (
                "（方案介紹預設要放：p.plan(fit=…, why=…)；真的不放寫 p.plan(skip=\"原因\")）" if "plan()" in missing else ""))
        phases = [self._plain(ph[0]) for ph in self._road["phases"]]
        stray = [f"{i}「{self._plain(w)}」" for i, _, _, w in self._items if self._plain(w) not in phases]
        if stray:
            raise ProposalError(f"工作項目的階段要是 roadmap() 的階段名（{'／'.join(phases)}）：{'、'.join(stray)}")
        self.slides, self._prose, self._explained, self._lintonly, t = [], [], set(), [], self._t
        g, f, r, c = self._goal, self._first, self._road, self._confirm
        via, by = escape(self.reply_via), escape(self.by)
        met = f"{self.meeting.year}/{self.meeting.month}/{self.meeting.day}"

        # 封面
        meta = [("客戶", escape(self.client)), ("會議", met), ("顧問", f"{by}｜{escape(self.by_title)}")] \
            + ([("App", escape(self.app))] if self.app else [])
        m = "".join(f"<div><span>{k}</span>{v}</div>" for k, v in meta)
        how = "".join(f'<li><span>{i}</span><div><b>{a}</b>{b}</div></li>' for i, (a, b) in enumerate((
            (P_GOAL, "我們聽到的目標"), (P_FIRST, "最先看到的幾件事，和每一週做什麼"),
            (P_ROAD, "整體多久、適合的方案、誰來幫忙"), (P_CONFIRM, "完整工作清單，照這樣進行就回覆")), 1))
        stamp = '<span class="p-draft">草稿</span>' if self._draft else ""
        Deck.raw(self, f"""<div class="cover p-cover"><div class="cv-l">{LOGO}<div class="cv-k">AI GO · {escape(self.client)} · {escape(self.doc)}</div>
<h1><span class="app">{escape(self.client)}</span>{t(self._hero["title"], "封面標題", hl=True)}</h1>
<p class="cv-sub">{t(self._hero["lead"], "封面導言")}</p>
<div class="cv-date"><span>製作日</span><b>{self.made:%Y.%m.%d}</b>{stamp}</div>
<div class="cv-meta">{m}</div></div><div class="cv-r"><ol class="p-how">{how}</ol></div></div>""", cls="cover-slide")

        # 概要（第 2 頁，一頁看完）：最先感受到的事 → 省多少（選配）→ 怎麼走＋方案 → 下一步。目錄接在後面
        pl = self._plan
        cards = ""
        for i, x in enumerate(f["feels"], 1):
            short = self._plain(x.get("short"))
            if not short:                       # 沒寫就用說明的第一句（太長就不放）
                head = self._plain(x["text"]).split("。")[0]
                short = head + "。" if len(head) < SHORT_MAX else ""
            line = t(x["short"], "概要一句") if self._plain(x.get("short")) else escape(short)
            cards += (f'<div class="p-sum-card"><span class="n">{i}</span><b>{escape(self._plain(x["title"]))}</b>'
                      + (f'<span class="s">{line}</span>' if line else "")
                      + self.chip(escape(self._plain(x["when"])) + " 看得到", "info") + "</div>")
        im = self._impact
        bar = ""
        if im:
            self._lintonly += [self._plain(v) for v in (im["title"], im["basis"], *[c for r in im["rows"] for c in r])]
            lis = "".join(f"<li>{escape(self._plain(a))}：{escape(self._plain(b))} → <b>{escape(self._plain(c))}</b></li>"
                          for a, b, c in im["rows"])
            bar = (f'<div class="p-impact"><div class="tot"><span>{escape(self._plain(im["title"]))}</span>'
                   f'<b>{escape(self._plain(im["total"]))}</b><span>{escape(self._plain(im["unit"]))}</span></div>'
                   f'<div><ul>{lis}</ul><small>{escape(self._plain(im["basis"]))}</small></div></div>')
        sv = self._savings
        if not im and sv and (sv["est"]["monthly"] or sv["est"]["monthly_hours"]):
            e = sv["est"]
            tot, unit = (e["monthly"], "元／每月") if e["monthly"] else (e["monthly_hours"], "小時／每月")
            lis = "".join(f"<li>{escape(self._plain(x['before']))} → <b>{escape(self._plain(x['after']))}</b></li>" for x in sv["pains"][:3])
            bar = (f'<div class="p-impact"><div class="tot"><span>估算每月多出</span><b>{escape(tot.rsplit(" ", 1)[0])}</b>'
                   f'<span>{unit}</span></div><div><ul>{lis}</ul><small>{escape(self._plain(sv["basis"]))}；'
                   f'數字怎麼來的見「{P_SAVE}」那兩頁。</small></div></div>')
        path = "".join(f'<li><b>{escape(self._plain(a))}</b>{escape(self._plain(b))}</li>' for a, b, _ in r["phases"])
        fit = "" if pl.get("skip") else self.plans["names"][_pl.index(pl["fit"], self.plans)]
        meta = (f'<span>整體{escape(self._plain(r["total"]))}（{escape(self._plain(r["basis"]))}）</span>'
                + (f"<span>建議方案：<b>{escape(fit)}</b></span>" if fit else ""))
        who = escape(self._to()).rstrip()
        nxt = (f'<div class="p-sum-next"><b>下一步</b>覺得可以，在 {via} 回覆{who}「照這樣進行」。'
               f'{escape(self._plain(c["next_step"]))}</div>')
        Deck.raw(self, f"""<header><div class="kicker">概要 · 一頁看完</div><h2>{t(self._hero["title"], hl=True)}</h2>
<p class="lede">{escape(self._plain(g["lead"]))}</p></header>
<div class="content"><div class="p-sum-cards" style="grid-template-columns:repeat({max(len(f["feels"]), 2)},1fr)">{cards}</div>{bar}
<div class="p-sum-path"><div class="lb">怎麼走</div><ol>{path}</ol></div><div class="p-sum-meta">{meta}</div>{nxt}</div>""",
                 part="概要", cls="p-summary")
        Deck.toc(self, lede="點標題可直接跳到該頁。")

        # 您要的結果
        n = len(g["outcomes"])
        outs = "".join(f'<div class="p-out"><span class="n">{i}</span><div><b>{t(a, "結果")}</b><p>{t(b, "結果說明")}</p></div></div>'
                       for i, (a, b) in enumerate(g["outcomes"], 1))
        body = (f'<p class="p-ctx">{t(g["context"], "現況")}</p>' if self._plain(g["context"]) else "") \
            + f'<div class="p-outs" style="grid-template-columns:repeat({2 if n in (2, 4) else 3},1fr)">{outs}</div>' \
            + (self.note(t(g["note"], "範圍說明")) if self._plain(g["note"]) else "")
        self._page(P_GOAL, t(g["title"], "目標"), t(g["lead"], "目標導言"), body)

        # 現在大家怎麼做（公版市場數據，自動放）：上排三個數字，下排是做出來之後管不管得到
        if not self._market_skip:
            mk = self.marketdata

            def num(x):
                return f'<span class="num">{escape(x["num"])}</span>'
            top = "".join(f'<div><span class="who">{escape(x["who"])}</span>{num(x)}<p>{escape(x["text"])}</p></div>'
                          for x in _mk.pick(_mk.BUILD, mk))
            low = "".join(f'<div>{num(x)}<div><span class="who">{escape(x["who"])}</span><p>{escape(x["text"])}</p></div></div>'
                          for x in _mk.pick(_mk.LOOSE, mk))
            src = "；".join(f'{escape(x["source"])}（{escape(x["sample"])}）' for x in mk["rows"])
            self._page(P_GOAL, "不買現成的，用 AI 自己做", "用 AI 做公司自己的工具，已經有不少公司開始了，做的人也不一定是工程師。",
                       f'<div class="p-mk">{top}</div><div class="p-mk-loose"><h3>做得出來，<br>不一定管得到</h3>{low}</div>'
                       f'<div class="p-mk-src">來源：{src}</div>', kicker=f"{P_GOAL} · 現在大家怎麼做")

        # 第一個月：總覽（每件事哪一週＋逐週）→ 有畫面的各一頁
        cards = ""
        for i, x in enumerate(f["feels"], 1):
            limit = f'<p class="p-limit">{t(x["limit"], "限制說明")}</p>' if self._plain(x.get("limit")) else ""
            cards += (f'<div class="p-feel"><div class="when"><span class="n">{i}</span>{escape(self._plain(x["when"]))}</div>'
                      f'<h3>{t(x["title"], "感受")}</h3><p>{t(x["text"], "感受說明")}</p>{limit}</div>')
        weeks = "".join(f'<div><b>{escape(self._plain(a))}</b><span>{t(b, "週次")}</span></div>' for a, b in f["weeks"])
        body = (f'<div class="p-feels" style="grid-template-columns:repeat({max(len(f["feels"]), 2)},1fr)">{cards}</div>'
                f'<h3 class="p-sub">首月逐週怎麼走</h3>'
                f'<div class="p-weeks" style="grid-template-columns:repeat({len(f["weeks"])},1fr)">{weeks}</div>')
        self._page(P_FIRST, t(f["title"], "第一個月"), t(f["lead"], "第一個月導言"), body)
        shown = [(x["title"], x["text"], x["screen"], x["when"], x.get("limit")) for x in f["feels"] if x.get("screen")]
        if f["also"]:
            shown.append((f["also"]["title"], f["also"]["text"], f["also"]["screen"], "", ""))
        for title, text, s, when, limit in shown:
            tall = s["h"] > s["w"] * 1.1
            side = (f'<h4>什麼時候看得到</h4><p>{self.chip(escape(self._plain(when)), "info")}</p>' if when else "") \
                + (f'<h4>要先知道的</h4><p>{escape(self._plain(limit))}</p>' if self._plain(limit) else "") \
                + self._kind_note(s["kind"])
            body = self.row(self._fig(s, 440 if tall else 960, 560), f'<div class="grow p-side">{side}</div>', gap=40)
            kicker = P_FIRST + (f" · {escape(self._plain(when))}" if when else "")
            # 總覽頁已經收過這件事的文字；補充畫面（also）的文字只出現在這一頁，要列入檢查
            lede = escape(self._plain(text)) if when else t(text, "補充畫面")
            self._page(P_FIRST, escape(self._plain(title)), lede, body, kicker=kicker, bg="soft")

        # 算給您看（選配）：① 不用數字的會差在哪 → ② 依情境估的數字（每格標來源）＋回本門檻
        if sv:
            e = sv["est"]
            rows_ = ""
            for i, x in enumerate(sv["pains"], 1):
                # 題目、回答、以前是在講客戶現在的狀況，不是我們的承諾：只查用語，不當成要登記來源的承諾
                self._lintonly += [self._plain(x.get(k)) for k in ("q", "answer", "before")]
                ans = self.chip("您的情況：" + t(x["answer"]), "info") if self._plain(x.get("answer")) else ""
                rows_ += (f'<div class="p-pain"><div class="q"><span class="n">{i}</span><div><b>{t(x["q"])}</b>{ans}</div></div>'
                          f'<div class="was"><span>以前</span>{t(x["before"])}</div>'
                          f'<div class="now"><span>之後</span>{t(x["after"], "之後")}</div></div>')
            more = "下一頁照您的情況估成時間和錢。" if e["any"] or e["breakeven"] else "這一頁不用任何數字；想算成時間和錢，告訴我大概的量就能估。"
            self._page(P_SAVE, t(sv["title"], "試算標題"), "不用給數字也能看：先看這幾件事以前和之後怎麼做。" + more,
                       f'<div class="p-pains">{rows_}</div>')
            if e["any"] or e["breakeven"]:
                self._lintonly += [self._plain(sv["scene"]), self._plain(sv["basis"])] + [x["why"] for x in e["rows"]]
                kinds = {_sv.SAID: "ok", _sv.GUESS: "warn", _sv.DEFAULT: ""}
                trs = [[f"<b>{escape(x['label'])}</b>", f"{escape(x['text'])} <small>{escape(x['unit'])}</small>",
                        self.chip(x["kind"], kinds[x["kind"]]) + (f" <small>{escape(x['why'])}</small>" if x["why"] else "")]
                       for x in e["rows"]]
                stats = "".join(f"<div><b>{escape(v)}</b><span>{k}</span></div>" for k, v in (
                    ("每人每天多出的時間", e["per_person"]), ("全公司一年省下的時數", e["yearly_hours"]),
                    ("省下的人力成本／年", e["labor"]), ("救回訂單的毛利／年", e["recovered"])) if v)
                big = (f'<div class="tot"><b>{escape(e["monthly"])}</b><span>每個月多出的效益（省下的人力＋救回的毛利）</span></div>'
                       if e["monthly"] else "")
                box = f'<div class="p-est">{big}<div class="st">{stats}</div></div>' if big or stats else ""
                if e["breakeven"]:
                    b = e["breakeven"]
                    need = "".join(f"<li>{a} <b>{escape(v)}</b><small>{escape(how)}</small></li>" for a, v, how in b["need"])
                    box += (f'<div class="p-even"><div class="k">回本門檻</div><p>{escape(b["label"])} {escape(b["how"])} ＝ 每月 <b>{escape(b["monthly"])}</b>'
                            f'<small>（{escape(b["source"])}）</small></p><ul>{need}</ul>'
                            + (f'<div class="cv">{self.chip(b["cover"], "info")}</div>' if b["cover"] else "") + "</div>")
                fine = (f'<div class="small p-est-note">{escape(self._plain(sv["basis"]))}。{_sv.FORMULA}'
                        + (_sv.DEFAULT_SOURCE if any(x["kind"] == _sv.DEFAULT for x in e["rows"]) else "") + "</div>")
                head = (f"每月大約多出 {escape(e['monthly'])}" if e["monthly"] else
                        f"每月大約省下 {escape(e['monthly_hours'])}" if e["monthly_hours"] else "要賺回多少才打平")
                lede = "情境：" + escape(self._plain(sv["scene"])) + (
                    "　標「依情境推估」的是我們估的範圍，不是您給的數字，請直接糾正。" if e["guessed"] else "")
                table = self.table(["項目", "數字", "怎麼來的"], trs, ["250px", "190px", "auto"], "p-inputs")
                self._page(P_SAVE, head, lede, self.row(f'<div class="grow">{table}</div>', f'<div class="p-est-side">{box}</div>', gap=36) + fine,
                           kicker=f"{P_SAVE} · 照您的情況估")

        # 怎麼走
        steps = "".join(f'<li><div class="when">{escape(self._plain(a))}</div><h3>{t(b, "階段")}</h3>'
                        + (f'<p>{t(d, "階段說明")}</p>' if self._plain(d) else "") + "</li>" for a, b, d in r["phases"])
        body = (f'<div class="p-total"><b>整體{escape(self._plain(r["total"]))}</b><span>{escape(self._plain(r["basis"]))}</span></div>'
                f'<ol class="p-line" style="grid-template-columns:repeat({len(r["phases"])},1fr)">{steps}</ol>'
                + (self.note(t(r["unchanged"], "照常使用")) if self._plain(r["unchanged"]) else ""))
        self._page(P_ROAD, t(r["title"], "怎麼走"), t(r["lead"], "怎麼走導言"), body)

        # 適合的方案（預設要放）：建議方案一頁＋全部方案比較一頁；條件與成本讀公版方案表
        pl, P = self._plan, self.plans
        if not pl.get("skip"):
            names = P["names"]
            fi = _pl.index(pl["fit"], P)
            ai = _pl.index(pl["alt"], P) if pl["alt"] else -1
            ver = f'{P["version"].year}/{P["version"].month}/{P["version"].day}'

            def dl(name, fit=False, only=None):
                return "".join(f"<div><dt>{escape(a)}</dt><dd>{escape(b)}</dd></div>"
                               for a, b in _pl.facts(name, P, fit=fit) if only is None or only in a)
            try:
                llm = "LLM：" + escape(_gl.define("LLM", self.glossary)[1])
                self._explained.add("LLM")
            except KeyError:
                llm = ""
            fine = (f'<div class="small p-plan-note">方案內容是 {ver} 的公版資訊；金額為概估、不含 AI GO 本身的費用，'
                    f'實際以報價單為準。{llm}</div>')
            left = (f'<div class="p-plan fit"><div class="k">建議方案</div><h3>{escape(names[fi])}</h3>'
                    f'<dl>{dl(names[fi])}</dl></div>')
            right = f'<div class="p-plan"><div class="k">這個方案適合</div><dl>{dl(names[fi], fit=True)}</dl></div>'
            if ai >= 0:
                right += (f'<div class="p-plan alt"><div class="k">另一個選擇</div><h3>{escape(names[ai])}</h3>'
                          f'<p>{t(pl["alt_why"], "另一個方案")}</p><dl>{dl(names[ai], only="成本")}</dl></div>')
            self._page(P_ROAD, f"建議用「{escape(names[fi])}」", t(pl["why"], "方案建議"),
                       self.row(left, f'<div class="p-plan-side">{right}</div>', gap=24) + fine, kicker=f"{P_ROAD} · 方案")

            def cls(i):
                return ' class="fit"' if i == fi else ' class="alt"' if i == ai else ""
            th = "<th>項目</th>" + "".join(
                f'<th{cls(i)}>{escape(n)}' + (" " + self.chip("建議", "info") if i == fi else "") + "</th>" for i, n in enumerate(names))
            trs = "".join(f"<tr><td><b>{escape(label)}</b></td>" + "".join(f"<td{cls(i)}>{escape(c)}</td>" for i, c in enumerate(cells))
                          + "</tr>" for label, cells in P["rows"])
            col = '<col style="width:150px">' + f'<col style="width:{(100 - 11) / len(names):.2f}%">' * len(names)
            self._page(P_ROAD, f"AI GO 不只有線上版：{len(names)} 種方案",
                       "資料放哪裡、AI 在哪裡跑，決定用哪一種。標出來的是建議您用的方案。",
                       f'<table class="t p-plans"><colgroup>{col}</colgroup><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table>' + fine,
                       kicker=f"{P_ROAD} · 方案")

        # 誰來幫您
        if self._who:
            w = self._who
            cards = ""
            for i, cd in enumerate(w["cards"]):
                pts = ""
                for pt in cd["points"]:
                    a, b = (pt, "") if isinstance(pt, str) else pt
                    pts += f'<li>{t(a, "協助")}' + (f'<small>{t(b, "協助補充")}</small>' if b else "") + "</li>"
                kicker = cd.get("kicker") or f"協助{'一二三四'[i]}"
                cards += (f'<div class="p-who{" dark" if i == 0 else ""}"><div class="k">{escape(kicker)}</div>'
                          f'<h3>{t(cd["title"], "協助標題")}</h3>' + (self.explain(cd["term"]) if cd.get("term") else "")
                          + f'<ul>{pts}</ul></div>')
            body = f'<div class="p-whos" style="grid-template-columns:repeat({max(len(w["cards"]), 2)},1fr)">{cards}</div>'
            self._page(P_ROAD, t(w["title"], "誰來幫您"), t(w["note"], "協助導言"), body)

        # 想請您幫忙的
        a = self._asks
        body = self.steps([(t(x, "請您幫忙"), t(y, "請您幫忙補充")) for x, y in a["rows"]], "p-asks")
        self._page(P_ROAD, t(a["title"], "請您幫忙標題"), t(a["note"], "請您幫忙導言"), body)

        # 完整工作清單（每頁 8 項）與確認頁：先組好，讓它們的文字也進名詞偵測
        rows = [[f"<b>{i}</b>", f"<b>{t(title, f'{i} 標題')}</b>", t(text, f"{i} 說明"), self.chip(escape(self._plain(when)), "info")]
                for i, title, text, when in self._items]
        lede = t(c["text"], "工作清單導言") or f"共 {len(rows)} 項，我們先照這樣進行。哪一項您想改、或先不用，回覆時告訴我編號就好。"
        ids = [i for i, *_ in self._items]
        eg = f"{ids[min(1, len(ids) - 1)]} 要改" + (f"、{ids[-1]} 先不用" if len(ids) > 2 else "")
        how = [("都可以", f"在 {via} 回覆{escape(self._to()).rstrip()}：「照這樣進行」。"),
               ("有想調整的", f"告訴我項目編號和想怎麼調整，例如「{eg}」。沒提到的項目照這樣進行。")]
        if self._questions:
            qs = "".join(f'<div class="p-q"><b>{t(q, "小問題")}</b><span>{"".join(self.chip(t(o, "選項")) for o in opts)}</span></div>'
                         for q, opts in self._questions)
            how.append(("順便告訴我（可不答）", qs))
        reply = self.row(f'<div class="grow">{self.steps(how, "p-reply")}</div>',
                         f'<div class="p-next"><div class="k">收到之後</div><p>{t(c["next_step"], "下一步")}</p>'
                         f'<div class="by">{by}｜{escape(self.company)}　{escape(self.by_title)}</div></div>', gap=48)
        confirm_title = t(c["title"], "確認標題")

        # 公版名詞：文字裡用到、還沒在指定位置解釋的，收成「名詞說明」頁（排在工作清單之前）
        text = "\n".join(x for _, x in self._prose)
        auto = [nm for nm in _gl.used(text, self.glossary) if nm not in self._explained]
        for k, chunk in self._split(auto, TERMS_PER_PAGE):
            trs = []
            for nm in chunk:
                _, plain, isnt = _gl.define(nm, self.glossary)
                trs.append([f"<b>{escape(nm)}</b>", escape(plain), escape(isnt)])
            self._page(P_ROAD, "名詞說明" + self._part_no(k, len(auto), TERMS_PER_PAGE), "這份文件裡用到的詞，我們的意思是這樣。",
                       self.table(["名詞", "是什麼", "不是什麼"], trs, ["170px", "auto", "40%"], "p-terms"))
        self._explained.update(auto)
        for k, chunk in self._split(rows, ITEMS_PER_PAGE):
            self._page(P_CONFIRM, "完整工作清單" + self._part_no(k, len(rows), ITEMS_PER_PAGE), lede,
                       self.table(["編號", "工作項目", "做什麼", "什麼時候"], chunk, ["80px", "360px", "auto", "150px"], "p-items"))
        self._page(P_CONFIRM, confirm_title, "兩種回覆都可以，一句話就好。", reply)

        # 封底：回到客戶要的那句話
        items = "".join(f"<span>{x}</span>" for x in (f"{by}｜{escape(self.by_title)}", escape(self.company),
                                                      "Urfit Technology Co., Ltd. · Taipei", "ai-go.app"))
        Deck.raw(self, f"""<div class="back">{LOGO}<div class="cv-k" style="margin:0 0 26px">AI GO · {escape(self.client)}</div>
<h1>{t(self._hero["title"], hl=True)}</h1><p>{escape(self._plain(c["next_step"]))}</p><div class="contact">{items}</div></div>""",
                 cls="back-slide")

    def write(self, approved_by="", out=None):
        """輸出 HTML（PDF 用 render.mjs 產同名 .pdf）。approved_by 沒給＝草稿（檔名接「草稿」、每頁右上角有草稿標記，
        不能交給客戶）；承諾清單經使用者核准後填誰、哪天核准的（例：「王小明 2026-12-06」）才出正式檔。
        同時寫一份「…承諾清單.md」（不交付）。"""
        self._draft = not self._plain(approved_by)
        self._out = Path(out or self.filename(".html")).resolve()
        self._build()
        stale = [ph for ph, _ in self._commits if not any(ph in text for _, text in self._prose)]
        problems = self._lint()
        problems += [f"承諾清單登記了「{ph}」，但文件裡沒有這句：拿掉，或照文件裡的字改" for ph in stale]
        problems += [f"{where} 有{kind}「{tok}」沒登記來源：p.commit(\"…{tok}…\", source=\"…\")　〔{text}〕"
                     for where, kind, tok, text in self._scan()]
        if problems:
            raise ProposalError("檢查沒過（%d 項）：\n  ・" % len(problems) + "\n  ・".join(problems))
        self.extra_css = (HERE / "proposal.css").read_text(encoding="utf-8") + (
            '\n.slide::after { content: "草稿・承諾清單尚未核准，不要交給客戶"; position: absolute; top: 20px; right: 104px; '
            'padding: 3px 12px; border-radius: 4px; background: var(--warn-soft); color: var(--warn); font-size: 13px; font-weight: 700; }'
            if self._draft else "")
        out = Deck.write(self, self._out)
        rows = self.commitments()
        lines = [f"# {self.client} 業務提案 承諾清單（{self.made:%Y-%m-%d}）", "",
                 "核准：" + ("**尚未核准**（草稿）" if self._draft else self._plain(approved_by)), "",
                 "| # | 類型 | 內容 | 來源 |", "|---|---|---|---|"]
        lines += [f"| {i} | {k} | {x} | {s} |" for i, (k, x, s) in enumerate(rows, 1)]
        side = out.with_name(out.stem.replace(" 草稿", "") + " 承諾清單.md")
        side.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"業務提案（{'草稿' if self._draft else '正式檔'}）：承諾清單 {len(rows)} 項（{side.name}）")
        for i, (k, x, s) in enumerate(rows, 1):
            print(f"  {i:>2}. [{k}] {x}　← {s}")
        used = sorted(self._explained)
        print("公版名詞：" + ("、".join(used) if used else "（沒用到）"))
        pl = self._plan
        print("方案：" + (f"不放（{pl['skip']}）" if pl.get("skip") else f"建議「{pl['fit']}」"
                        + (f"，另一個選擇「{pl['alt']}」" if pl["alt"] else "") + f"；公版 {self.plans['version']}"))
        print("市場數據：" + (f"不放（{self._market_skip}）" if self._market_skip else f"公版 {self.marketdata['version']}（references/market.md）"))
        shots = [f"{s['kind']} {s['path'].name}" for s in self._screens]
        print("畫面：" + ("、".join(shots) if shots else "沒有（純文字）"))
        if self._draft:
            print("這是草稿。把上面的承諾清單逐項給使用者核准（GP1），再用 p.write(approved_by=\"誰 YYYY-MM-DD\") 出正式檔。")
        return out
