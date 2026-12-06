# -*- coding: utf-8 -*-
"""ai-go-app-present：業務提案——會議後給客戶決策者的手機單頁網頁。

讀者是還沒簽約的客戶決策者（老闆、店長）：在手機上打開，三分鐘看完「您要的結果 → 第一個月會看到什麼 →
接下來怎麼走、誰來幫忙 → 照這樣進行就傳回來」。和功能展示不同：這份寫的是**還沒做的事**，所以每個時間、數字、
保障都要有來源（承諾清單），沒核准只會出草稿。**不需要已經有 app**：畫面可以用 demo app 的截圖（示範畫面）、
依客戶情景畫的示意畫面，或完全不放。

內容檔（見 templates/proposal_content.example.py）這樣用：

    from proposal_kit import Proposal
    p = Proposal(client="晴天烘焙坊", by="王小明", meeting="2026-12-05", reply_via="LINE")
    p.hero("訂單都在同一個地方，**不靠誰的記憶**", lead="…")
    p.goal(title=…, outcomes=[(標題, 說明), …])                       # 1 您要的結果（必填）
    p.first(title=…, feels=[dict(when="第 2–3 週", title=…, text=…, screen=p.mock("mocks/a.png", "…"),
                                 limit="…不是…")], weeks=[("第 1 週", "…"), …])      # 2 第一個月（必填）
    p.roadmap(title=…, total="約 4–6 個月", basis="現場評估後確認各階段細節", source="12/5 會議",
              phases=[("第一步", "現場評估", "…"), ("首月", "…", "…"), …])           # 3 怎麼走（必填）
    p.who(cards=[dict(title="專屬工程師", term="FDE", points=[…]), …])   # 誰來幫您（選配）
    p.asks([("指定一位窗口", "平常由他和我們對接"), …])                  # 想請您幫忙的（必填）
    p.items([("A1", 標題, 說明, "首月"), …])                            # 完整工作清單（必填；每項掛一個階段）
    p.questions([("現場評估哪個時段方便？", ["平日白天", "平日晚上", "週末"])])   # 選配
    p.confirm(next_step="收到後，我會跟您約現場評估的時間，接著送上報價單。")       # 4 確認與回覆（必填）
    p.commit("30 分鐘內有人回覆", source="公版：技術支援條款")           # 承諾清單：文字裡的每個時間／數字／保障
    p.write()                         # 草稿；承諾清單經使用者核准後 p.write(approved_by="王小明 2026-12-06")

write() 會擋：缺必填章節、工作項目沒掛階段、文字裡有沒登記來源的承諾、登記了卻沒寫進文件的承諾、內部講法與推銷語、
密碼金鑰。公版名詞（references/glossary.md）出現就自動附解釋。輸出單一 HTML（圖片內嵌、沒有任何外部資源、
不送出任何資料）；檢查與預覽用 scripts/proposal_check.mjs。
"""
import base64
import datetime as _dt
import io
import json
import re
import sys
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import glossary as _gl  # noqa: E402
from deck_kit import LOGO, PROPOSAL, TW  # noqa: E402
from progress import BANNED, BANNED_OK  # noqa: E402

DEMO, MOCK = "示範畫面", "示意畫面"
HYPE = ("強大", "無縫", "大幅提升", "顛覆", "賦能", "業界領先", "領先業界", "完美", "革命性", "一站式", "最先進")
OUTCOMES, FEELS, WEEKS, PHASES = (2, 5), (1, 4), (2, 5), (2, 5)
ITEMS_MAX, ASKS_MAX, QUESTIONS_MAX, OPTIONS = 20, 4, 3, (2, 4)
HERO_MAX, ITEM_TITLE_MAX, NAV_MAX = 30, 26, 6
IMG_MAXW, SIZE_WARN_MB, SIZE_MAX_MB = 1280, 3, 8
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
ICON = {
    "down": '<path d="M12 5v14M5 12l7 7 7-7"/>',
    "send": '<path d="M22 2 11 13M22 2l-7 20-4-9-9-4z"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "check": '<path d="M5 12l5 5 9-10"/>',
    "list": '<path d="M9 6h11M9 12h11M9 18h11M4 6l1 1 2-2M4 12l1 1 2-2M4 18l1 1 2-2"/>',
    "flag": '<path d="M5 21V4h12l-2 4 2 4H5"/>',
    "people": '<circle cx="9" cy="8" r="3.2"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6M16 5.2a3.2 3.2 0 0 1 0 5.6M18 14.5c1.8.9 3 2.9 3 5.5"/>',
}


def _icon(name, cls=""):
    return (f'<svg class="ic {cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICON[name]}</svg>')


def proposal_filename(client, made, ext=".html", app="", draft=False):
    """檔名規則：「AI GO 客戶名 [App名] 業務提案 YYYYMMDD」；承諾清單還沒核准時後面接「草稿」。"""
    clean = lambda t: "".join("_" if ch in _BAD else ch for ch in str(t)).strip()
    mid = f"{clean(app)} " if app else ""
    return f"AI GO {clean(client)} {mid}{PROPOSAL} {made:%Y%m%d}{' 草稿' if draft else ''}{ext}"


class ProposalError(ValueError):
    pass


class Proposal:
    def __init__(self, client, by, meeting, by_title="AI GO 系統顧問", company="適才科技 URFiT", reply_via="LINE",
                 app="", made=None, doc="需求確認表", allow=(), glossary=None):
        """client＝客戶名（照客戶自己的叫法）；by＝署名的顧問（收回覆的人）；meeting＝這份提案依據的那次會議日期（ISO）。
        reply_via＝客戶用什麼傳回來（LINE、Email…）；app＝已有 demo app 時的 App 名（沒有就不填）；
        doc＝這份文件對客戶的名稱；allow＝這次放行的詞（客戶自己會講的內部講法）。"""
        for k, v in (("client", client), ("by", by), ("meeting", meeting)):
            if not str(v or "").strip():
                raise ProposalError(f"Proposal() 要給 {k}")
        self.client, self.by, self.by_title, self.company = client, by, by_title, company
        self.reply_via, self.app, self.doc, self.allow = reply_via, app, doc, tuple(allow)
        self.meeting = _dt.date.fromisoformat(meeting) if isinstance(meeting, str) else meeting
        if isinstance(made, str):
            made = _dt.date.fromisoformat(made)
        self.made = made or _dt.datetime.now(TW).date()
        if self.meeting > self.made:
            raise ProposalError(f"會議日 {self.meeting} 在製作日 {self.made} 之後：提案是會議後整理的")
        self.glossary = glossary or _gl.load()
        self._hero = self._goal = self._first = self._road = self._who = self._asks = self._confirm = None
        self._items, self._questions, self._commits = [], [], []
        self._prose, self._explained, self._screens = [], set(), []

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
        """依客戶情景畫的示意畫面（mock_shot.mjs 轉的圖）。圖上會標「示意畫面」，章節下方自動附「系統還沒做」的說明。"""
        return self._screen(path, caption, MOCK)

    def _screen(self, path, caption, kind):
        p = Path(path)
        if not p.is_file():
            raise ProposalError(f"找不到畫面檔：{path}（示意畫面先用 mock_shot.mjs 轉成圖）")
        self._need(f"{kind} {p.name}", caption=caption)
        s = dict(path=p, caption=caption, kind=kind)
        self._screens.append(s)
        return s

    def _fig(self, s, where):
        uri, w, h = self._embed(s["path"])
        tall = " tall" if h > w * 1.25 else ""
        cap = self._t(s["caption"], where)
        alt = escape(f"{s['kind']}：{self._plain(s['caption'])}")
        return (f'<figure class="screen{tall}"><img src="{uri}" width="{w}" height="{h}" alt="{alt}">'
                f'<figcaption><span class="tag">{s["kind"]}</span><span>{cap}</span><span class="zm">點圖放大</span></figcaption></figure>')

    @staticmethod
    def _embed(path):
        """圖片內嵌成 data URI（有 Pillow 就縮到 1280 寬內、轉 WebP；沒有就原檔）。→ (uri, 寬, 高)"""
        raw = path.read_bytes()
        mime = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp",
                ".gif": "image/gif"}.get(path.suffix.lower())
        if not mime:
            raise ProposalError(f"畫面檔要是 PNG／JPG／WebP：{path.name}")
        w = h = 0
        try:
            from PIL import Image
            im = Image.open(io.BytesIO(raw))
            resized = im.width > IMG_MAXW
            if resized:
                im = im.resize((IMG_MAXW, round(im.height * IMG_MAXW / im.width)), Image.LANCZOS)
            w, h = im.size
            buf = io.BytesIO()
            im.convert("RGB").save(buf, "WEBP", quality=88, method=6)
            if resized or buf.tell() < len(raw):
                raw, mime = buf.getvalue(), "image/webp"
        except ImportError:
            if raw[:8] == b"\x89PNG\r\n\x1a\n":
                w, h = int.from_bytes(raw[16:20], "big"), int.from_bytes(raw[20:24], "big")
        return f"data:{mime};base64,{base64.b64encode(raw).decode()}", w or 960, h or 540

    # ───────────── 公版名詞 ─────────────
    def term(self, name):
        """在這個位置放公版解釋（references/glossary.md），回傳 HTML；用在 who() 卡片的 term=。"""
        n, plain, isnt = _gl.define(name, self.glossary)
        self._explained.add(n)
        return (f'<div class="term"><b>{escape(name)} 是什麼？</b>{escape(plain)}'
                + (f'<span class="isnt">{escape(isnt)}</span>' if isnt else "") + "</div>")

    # ───────────── 章節 ─────────────
    def hero(self, title, lead=""):
        """封面：一句話講客戶要的結果（用客戶自己的話；**重點**會上色），≤ 30 字。lead＝這是哪次會議後整理的、怎麼看。"""
        self._need("hero()", title=title)
        if len(self._plain(title)) > HERO_MAX:
            raise ProposalError(f"封面標題 ≤ {HERO_MAX} 字：{self._plain(title)}")
        self._hero = dict(title=title, lead=lead)

    def goal(self, title, outcomes, lead="", context="", note="", nav="您要的結果"):
        """1 您要的結果（必填）。title＝用客戶的話重述目標；outcomes＝[(結果, 說明)] 2～5 個，一件接一件；
        context＝客戶講過的現況（會議裡他自己說的）；note＝範圍說明（例：兩間店都適用，建議先從哪一間開始）。"""
        self._need("goal()", title=title)
        outcomes = [tuple(o) for o in outcomes]
        self._count("goal()", outcomes, OUTCOMES, "結果")
        for o in outcomes:
            if len(o) != 2 or not self._plain(o[0]) or not self._plain(o[1]):
                raise ProposalError("goal() 的 outcomes 每個要是 (結果, 說明)")
        self._goal = dict(title=title, outcomes=outcomes, lead=lead, context=context, note=note, nav=nav)

    def first(self, title, feels, weeks, lead="", also=None, nav="第一個月"):
        """2 第一個月（必填）：客戶最先感受到的幾件事＋首月逐週怎麼走。
        feels＝[dict(when, title, text, screen=None, limit="")] 1～4 個：when＝哪一週看得到（必填）；
          screen＝p.demo(…)／p.mock(…)／不放；limit＝「這不是什麼」（例：時間是估算，不是定位），有就寫。
        weeks＝[(第幾週, 做什麼)] 2～5 列，寫到週；also＝dict(text, screen=None)：補一塊（例：手機上也看得到）。"""
        self._need("first()", title=title)
        feels = [dict(f) for f in feels]
        self._count("first()", feels, FEELS, "感受")
        for i, f in enumerate(feels, 1):
            for k in ("when", "title", "text"):
                if not self._plain(f.get(k)):
                    raise ProposalError(f"first() 第 {i} 件事沒有 {k}"
                                        + ("：每件事都要寫哪一週看得到" if k == "when" else ""))
        weeks = [tuple(w) for w in weeks]
        self._count("first()", weeks, WEEKS, "週次")
        if any(len(w) != 2 or not self._plain(w[0]) or not self._plain(w[1]) for w in weeks):
            raise ProposalError("first() 的 weeks 每列要是 (第幾週, 做什麼)")
        self._first = dict(title=title, feels=feels, weeks=weeks, lead=lead, also=also, nav=nav)

    def roadmap(self, title, total, basis, phases, source, lead="", unchanged="", nav="怎麼走"):
        """3 接下來怎麼走（必填）。total＝整體多久（例：約 4–6 個月）；basis＝這個範圍什麼時候確定（必填，例：現場評估後確認）；
        phases＝[(階段, 做什麼, 說明)] 2～5 個，階段名就是工作清單 items() 用的時間（例：首月／首月之後／再之後）；
        source＝這些時程的來源（會議紀錄、FDE 估時…），進承諾清單；unchanged＝這段期間客戶現在的做法哪些照常。"""
        self._need("roadmap()", title=title, total=total, source=source)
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
                          unchanged=unchanged, nav=nav)

    def who(self, cards, title="誰來幫您", note=""):
        """誰來幫您（選配）：cards＝[dict(title, points=[…], term=None, kicker=None)]。
        points 每個是一句話，或 (一句話, 補一句「這不是什麼」)；term＝公版名詞（例："FDE"），卡片裡自動放解釋。
        note＝卡片下方一句（例：內容與費用寫在報價單裡）。"""
        cards = [dict(c) for c in cards]
        if not 1 <= len(cards) <= 4:
            raise ProposalError("who() 要 1～4 張卡")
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
        階段要是 roadmap() 的階段名——**每一項都掛一個時間**。"""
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

    def questions(self, rows, title="兩個小問題（可不填）"):
        """確認頁的小問題（選配，≤ 3 題）：rows＝[(問題, [選項 2～4 個])]。只問會影響下一步的事。"""
        rows = [(q, list(opts)) for q, opts in rows]
        if len(rows) > QUESTIONS_MAX:
            raise ProposalError(f"小問題最多 {QUESTIONS_MAX} 題")
        for q, opts in rows:
            self._need("questions()", 問題=q)
            self._count(f"「{self._plain(q)}」", opts, OPTIONS, "選項")
        nums = "一兩三"
        if title == "兩個小問題（可不填）" and rows:
            title = f"{nums[len(rows) - 1]}個小問題（可不填）"
        self._questions = dict(rows=rows, title=title) if rows else []

    def confirm(self, next_step, title=None, text="", nav=None):
        """4 確認與回覆（必填）。next_step＝客戶傳回來之後會發生什麼（必填，例：我會跟您約現場評估，接著送上報價單）。"""
        if not self._plain(next_step):
            raise ProposalError("confirm() 要寫 next_step：客戶傳回來之後，下一步是什麼")
        self._confirm = dict(next_step=next_step, title=title or f"照這樣進行，傳給 {self.by}", text=text,
                             nav=nav or f"傳給 {self.by}")

    def commit(self, phrase, source):
        """承諾清單：文字裡出現的每個時間、日期、金額、保障、頻率，都登記「原文片語＋來源」。
        phrase 要和文件裡的字一模一樣（含數字與單位）；source＝會議紀錄、公版條款或使用者確認（例：「12/5 會議，老闆同意」）。"""
        if not self._plain(phrase) or not self._plain(source):
            raise ProposalError("commit(phrase, source) 兩個都要寫：承諾沒有來源就不能放進提案")
        self._commits.append((self._plain(phrase), self._plain(source)))

    # ───────────── 檢查 ─────────────
    def _scan(self):
        """作者寫的每段文字 → [(哪裡, 類型, 片語, 整句)]：還沒登記來源的承諾。"""
        own = {f"{self.meeting.month}/{self.meeting.day}", f"{self.meeting.month} 月 {self.meeting.day} 日",
               f"{self.meeting.month}月{self.meeting.day}日"}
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
                    if kind == "日期" and re.sub(r"\s+", "", tok) in {re.sub(r"\s+", "", o) for o in own}:
                        continue
                    if any(a <= m.start() and m.end() <= b for a, b in spans):
                        continue
                    if not any(x[0] == where and x[2] == tok for x in missing):
                        missing.append((where, kind, tok, text))
        return missing

    def _lint(self):
        issues = []
        text = "\n".join(t for _, t in self._prose)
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
        for ph, source in self._commits:
            kind = next((k for k, rx in PROMISES if rx.search(ph)), "承諾")
            rows.append((kind, ph, source))
        return rows

    # ───────────── 輸出 ─────────────
    def _build(self):
        missing = [n for n, v in (("hero()", self._hero), ("goal()", self._goal), ("first()", self._first),
                                  ("roadmap()", self._road), ("asks()", self._asks), ("items()", self._items),
                                  ("confirm()", self._confirm)) if not v]
        if missing:
            raise ProposalError("缺必填的部分：" + "、".join(missing))
        phases = [self._plain(ph[0]) for ph in self._road["phases"]]
        stray = [f"{i}「{self._plain(w)}」" for i, _, _, w in self._items if self._plain(w) not in phases]
        if stray:
            raise ProposalError(f"工作項目的階段要是 roadmap() 的階段名（{'／'.join(phases)}）：{'、'.join(stray)}")
        navs = [self._goal["nav"], self._first["nav"], self._road["nav"], self._confirm["nav"]]
        self._prose, self._explained, t = [], set(), self._t
        g, f, r, c = self._goal, self._first, self._road, self._confirm

        def nxt(n, label):
            return (f'<a class="next" href="#ch{n}"><span>接著看</span><b>{escape(self._plain(label))}</b>'
                    f'{_icon("down")}</a>')

        def head(n, kicker, title, lead=""):
            return (f'<header class="ch-h"><span class="no">{n}</span><div><div class="kicker">{escape(kicker)}</div>'
                    f'<h2>{t(title, f"第 {n} 章標題")}</h2></div></header>'
                    + (f'<p class="lead">{t(lead, f"第 {n} 章導言")}</p>' if self._plain(lead) else ""))

        # 封面
        made = f"{self.made.year}/{self.made.month}/{self.made.day}"
        met = f"{self.meeting.year}/{self.meeting.month}/{self.meeting.day}"
        over = "".join(f'<div><b>{i} {a}</b><span>{escape(b)}</span></div>' for i, (a, b) in enumerate(
            (("看目標", navs[0]), ("看畫面", navs[1]), ("傳給我", "照這樣進行")), 1))
        hero = (f'<header class="hero" id="top"><div class="who">{LOGO}<div><b>{escape(self.client)}</b>'
                f'<span>{escape(self.doc)}　{met} 會後整理</span></div></div>'
                f'<h1>{t(self._hero["title"], "封面標題", hl=True)}</h1>'
                + (f'<p>{t(self._hero["lead"], "封面導言")}</p>' if self._plain(self._hero["lead"]) else "")
                + f'<div class="over">{over}</div><a class="start" href="#ch1">開始看{_icon("down")}</a>'
                f'<div class="by">{escape(self.by)}｜{escape(self.company)}　{escape(self.by_title)}'
                f'<span>製作日 {made}</span></div></header>')

        # 1 您要的結果
        outs = "".join(f'<li><span class="n">{i}</span><div><h3>{t(a, "結果")}</h3><p>{t(b, "結果說明")}</p></div></li>'
                       for i, (a, b) in enumerate(g["outcomes"], 1))
        ch1 = (head(1, g["nav"], g["title"], g["lead"])
               + (f'<p class="ctx">{t(g["context"], "現況")}</p>' if self._plain(g["context"]) else "")
               + f'<ol class="outs">{outs}</ol>'
               + (f'<p class="note">{t(g["note"], "第 1 章補充")}</p>' if self._plain(g["note"]) else "")
               + nxt(2, f["title"]))

        # 2 第一個月
        feels = ""
        for i, x in enumerate(f["feels"], 1):
            fig = self._fig(x["screen"], "圖說") if x.get("screen") else ""
            limit = f'<p class="limit">{t(x["limit"], "限制說明")}</p>' if self._plain(x.get("limit")) else ""
            feels += (f'<article class="feel{" has-fig" if fig else ""}"><div class="txt"><div class="when">'
                      f'<span class="n">{i}</span>{escape(self._plain(x["when"]))}</div><h3>{t(x["title"], "感受")}</h3>'
                      f'<p>{t(x["text"], "感受說明")}</p>{limit}</div>{fig}</article>')
        also = ""
        if f["also"]:
            a = f["also"]
            fig = self._fig(a["screen"], "圖說") if a.get("screen") else ""
            also = f'<div class="also{" has-fig" if fig else ""}">{fig}<p>{t(a["text"], "補充畫面")}</p></div>'
        weeks = "".join(f'<div><b>{escape(self._plain(a))}</b><span>{t(b, "週次")}</span></div>' for a, b in f["weeks"])
        kinds = {s["kind"] for x in f["feels"] + ([f["also"]] if f["also"] else []) for s in [x.get("screen")] if s}
        notes = ""
        for k in (DEMO, MOCK):
            if k in kinds:
                _, plain, isnt = _gl.define(k, self.glossary)
                self._explained.add(k)
                notes += f'<p class="fine">標「{k}」的圖：{escape(plain)}{escape(isnt)}</p>'
        ch2 = (head(2, f["nav"], f["title"], f["lead"]) + feels + also
               + f'<h3 class="sub">{_icon("clock")}首月逐週怎麼走</h3><div class="weeks">{weeks}</div>' + notes
               + nxt(3, r["title"]))

        # 3 怎麼走、誰來幫您、想請您幫忙的
        steps = "".join(f'<li><div class="when">{escape(self._plain(a))}</div><h3>{t(b, "階段")}</h3>'
                        + (f'<p>{t(d, "階段說明")}</p>' if self._plain(d) else "") + "</li>" for a, b, d in r["phases"])
        ch3 = (head(3, r["nav"], r["title"], r["lead"])
               + f'<div class="total">{_icon("clock")}<div><b>整體{escape(self._plain(r["total"]))}</b>'
                 f'<span>{escape(self._plain(r["basis"]))}</span></div></div><ol class="line">{steps}</ol>'
               + (f'<p class="note">{t(r["unchanged"], "照常使用")}</p>' if self._plain(r["unchanged"]) else ""))
        if self._who:
            w = self._who
            cards = ""
            for i, cd in enumerate(w["cards"]):
                pts = ""
                for pt in cd["points"]:
                    a, b = (pt, "") if isinstance(pt, str) else pt
                    pts += f'<li>{_icon("check")}<div>{t(a, "協助")}' + (f'<small>{t(b, "協助補充")}</small>' if b else "") + "</div></li>"
                kicker = cd.get("kicker") or f"協助{'一二三四五六'[i]}"
                cards += (f'<article class="card{" dark" if i == 0 else ""}"><div class="kicker">{escape(kicker)}</div>'
                          f'<h3>{t(cd["title"], "協助標題")}</h3>' + (self.term(cd["term"]) if cd.get("term") else "")
                          + f'<ul>{pts}</ul></article>')
            ch3 += (f'<h3 class="sub">{_icon("people")}{t(w["title"], "小標")}</h3>{cards}'
                    + (f'<p class="fine">{t(w["note"], "協助補充")}</p>' if self._plain(w["note"]) else ""))
        a = self._asks
        rows = "".join(f'<li><b>{t(x, "請您幫忙")}</b>' + (f'<span>{t(y, "請您幫忙補充")}</span>' if self._plain(y) else "") + "</li>"
                       for x, y in a["rows"])
        ch3 += (f'<h3 class="sub">{_icon("flag")}{t(a["title"], "小標")}</h3><ul class="asks">{rows}</ul>'
                + (f'<p class="fine">{t(a["note"], "請您幫忙補充")}</p>' if self._plain(a["note"]) else ""))

        # 4 確認與回覆（先組，讓它的文字也進名詞偵測）
        n = len(self._items)
        intro = c["text"] or f"下面 {n} 項是完整的工作清單。我們先照這樣進行；哪一項您想改、或先不用，再打開調整。"
        lis = ""
        for i, title, text, when in self._items:
            lis += (f'<li data-id="{i}"><div class="it"><span class="id">{i}</span><div><b>{t(title, f"{i} 標題")}</b>'
                    f'<p>{t(text, f"{i} 說明")}</p></div><span class="when">{escape(self._plain(when))}</span></div>'
                    f'<div class="pick"><button type="button" data-v="change" aria-pressed="false">這項要改</button>'
                    f'<button type="button" data-v="skip" aria-pressed="false">先不用</button></div></li>')
        qs = ""
        if self._questions:
            for qi, (q, opts) in enumerate(self._questions["rows"]):
                chips = "".join(f'<button type="button" data-q="{qi}" data-o="{escape(self._plain(o))}" aria-pressed="false">'
                                f'{t(o, "選項")}</button>' for o in opts)
                qs += f'<div class="q"><b>{t(q, "小問題")}</b><div class="chips">{chips}</div></div>'
            qs = f'<h3 class="sub">{t(self._questions["title"], "小標")}</h3>{qs}'
        via, by = escape(self.reply_via), escape(self.by)
        ch4 = (head(4, "最後一步", c["title"]) + f'<p class="ctx">{t(intro, "第 4 章導言")}</p>'
               + f'<details class="items"><summary>{_icon("list")}<div><b>完整工作清單（{n} 項，<span id="p-sum">目前都照這樣</span>）</b>'
                 f'<span>要改才需要打開</span></div>{_icon("down", "chev")}</summary><ul>{lis}</ul>'
                 f'<button type="button" class="reset" id="p-reset">全部恢復成照這樣</button></details>' + qs
               + '<label class="memo"><b>想補充的（可不填）</b><textarea id="p-note" rows="3" '
                 'placeholder="想調整的地方、其他想說的"></textarea></label>'
               + f'<div class="cta"><h3>{t(c["title"], "確認標題")}</h3>'
                 f'<p>按下後會開啟分享，選 {via} 傳給我就好。沒改任何項目也可以直接傳。{t(c["next_step"], "下一步")}</p>'
                 f'<div class="state" id="p-state">目前：全部照這樣進行</div>'
                 f'<button type="button" id="p-send">{_icon("send")}<span>照這樣進行，傳給 {by}</span></button>'
                 f'<p class="fine">手機會開啟分享；不能分享時，內容會自動複製，您貼到 {by} 的 {via} 就好。'
                 f'<b>這一頁不會自動送出任何資料。</b></p>'
                 f'<textarea id="p-msg" class="msg" rows="6" readonly hidden></textarea></div>'
               + f'<p class="fine">也可以直接在 {via} 回覆 {by}：「照這樣進行」，或告訴我想調整的項目。</p>')

        # 公版名詞：文字裡用到、還沒在指定位置解釋的，自動收進第 3 章結尾
        text = "\n".join(x for _, x in self._prose)
        auto = [nm for nm in _gl.used(text, self.glossary) if nm not in self._explained]
        if auto:
            defs = ""
            for nm in auto:
                _, plain, isnt = _gl.define(nm, self.glossary)
                defs += f"<dt>{escape(nm)}</dt><dd>{escape(plain)}" + (f"<span>{escape(isnt)}</span>" if isnt else "") + "</dd>"
            ch3 += f'<h3 class="sub">名詞說明</h3><dl class="terms">{defs}</dl>'
            self._explained.update(auto)
        ch3 += nxt(4, c["title"])

        nav = "".join(f'<a href="#ch{i}" data-ch="{i}"><span class="no">{i}</span><span class="lb">{escape(self._plain(x))}</span></a>'
                      for i, x in enumerate(navs, 1))
        body = (hero + f'<nav class="steps" id="p-nav">{nav}<div class="cnt"><b id="p-count">0</b><span>項要改</span></div></nav><main>'
                + "".join(f'<section id="ch{i}" class="ch">{x}</section>' for i, x in enumerate((ch1, ch2, ch3, ch4), 1))
                + f'</main><footer class="ft"><span>{by}｜{escape(self.company)}　{escape(self.by_title)}</span>'
                  f'<span>為{escape(self.client)}準備</span></footer>')
        long_nav = [x for x in navs if len(self._plain(x)) > NAV_MAX]
        if long_nav:
            raise ProposalError(f"章節的 nav 名稱 ≤ {NAV_MAX} 字（手機上方那一列放不下）：{'、'.join(long_nav)}")
        return body

    def write(self, approved_by="", out=None):
        """輸出單一 HTML。approved_by 沒給＝草稿（檔名接「草稿」、頁首有草稿條，不能傳給客戶）；
        承諾清單經使用者核准後填誰、哪天核准的（例：「王小明 2026-12-06」）才出正式檔。同時寫一份「…承諾清單.md」（不交付）。"""
        body = self._build()
        stale = [ph for ph, _ in self._commits if not any(ph in text for _, text in self._prose)]
        missing = self._scan()
        problems = self._lint()
        problems += [f"承諾清單登記了「{ph}」，但文件裡沒有這句：拿掉，或照文件裡的字改" for ph in stale]
        problems += [f"{where} 有{kind}「{tok}」沒登記來源：p.commit(\"…{tok}…\", source=\"…\")　〔{text}〕"
                     for where, kind, tok, text in missing]
        if problems:
            raise ProposalError("檢查沒過（%d 項）：\n  ・" % len(problems) + "\n  ・".join(problems))
        draft = not self._plain(approved_by)
        out = Path(out or proposal_filename(self.client, self.made, ".html", self.app, draft)).resolve()
        rows = self.commitments()
        data = dict(key=f"{self.client}:{self.made:%Y%m%d}", client=self.client, doc=self.doc, by=self.by,
                    via=self.reply_via, made=f"{self.made.year}/{self.made.month}/{self.made.day}", draft=draft,
                    items=[dict(id=i, title=self._plain(a)) for i, a, _, _ in self._items],
                    questions=[self._plain(q) for q, _ in (self._questions["rows"] if self._questions else [])])
        css = (HERE / "proposal.css").read_text(encoding="utf-8")
        js = (HERE / "proposal.js").read_text(encoding="utf-8")
        banner = '<div class="draft">草稿：承諾清單還沒核准，不要傳給客戶。</div>' if draft else ""
        title = escape(f"{self.client}｜{self.doc}")
        doc = (f'<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8">'
               f'<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">'
               f'<title>{title}</title><style>{css}</style></head><body>{banner}<div class="wrap">{body}</div>'
               f'<div class="toast" id="p-toast" role="status" aria-live="polite"></div>'
               f'<div class="zoom" id="p-zoom" hidden><button type="button">關閉</button><img alt=""></div>'
               f'<script type="application/json" id="p-data">{json.dumps(data, ensure_ascii=False).replace("</", "<\\/")}</script>'
               f'<script>{js}</script></body></html>')
        mb = len(doc.encode("utf-8")) / 1048576
        if mb > SIZE_MAX_MB:
            raise ProposalError(f"頁面 {mb:.1f} MB，超過 {SIZE_MAX_MB} MB：手機開不順，把畫面縮小或減少張數")
        out.write_text(doc, encoding="utf-8")
        lines = [f"# {self.client} 業務提案 承諾清單（{self.made:%Y-%m-%d}）", "",
                 "核准：" + (self._plain(approved_by) if not draft else "**尚未核准**（草稿）"), "",
                 "| # | 類型 | 內容 | 來源 |", "|---|---|---|---|"]
        lines += [f"| {i} | {k} | {x} | {s} |" for i, (k, x, s) in enumerate(rows, 1)]
        side = out.with_name(out.stem.replace(" 草稿", "") + " 承諾清單.md")
        side.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(("草稿" if draft else "正式檔"), "→", out, f"（{mb:.2f} MB）")
        if mb > SIZE_WARN_MB:
            print(f"⚠ 頁面超過 {SIZE_WARN_MB} MB：手機網路慢時要等，考慮減少畫面張數")
        print(f"承諾清單 {len(rows)} 項（{side.name}）：")
        for i, (k, x, s) in enumerate(rows, 1):
            print(f"  {i:>2}. [{k}] {x}　← {s}")
        used = sorted(self._explained)
        print("公版名詞：" + ("、".join(used) if used else "（沒用到）"))
        shots = [f"{s['kind']} {s['path'].name}" for s in self._screens]
        print("畫面：" + ("、".join(shots) if shots else "沒有（純文字）"))
        if draft:
            print("這是草稿。把上面的承諾清單逐項給使用者核准（GP1），再用 p.write(approved_by=\"誰 YYYY-MM-DD\") 出正式檔。")
        print("檢查與預覽：node <skill>/scripts/proposal_check.mjs --html", f'"{out.name}"', "--png preview")
        return out
