"""
proposal_kit 業務提案與公版名詞表的單元測試（標準函式庫 unittest）。

執行：python -m unittest discover -s tests -v
"""

from __future__ import annotations
import contextlib
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
import deck_kit as dk  # noqa: E402
import glossary as gl  # noqa: E402
import market as mk  # noqa: E402
import plans as pl  # noqa: E402
import proposal_kit as pk  # noqa: E402

PNG = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
                    "0000000d49444154789c6360606060000000050001a5f645400000000049454e44ae426082")
PHASES = [("第一步", "現場評估", "到店裡看"), ("首月", "接單", "先做接單"), ("首月之後", "對帳", "")]
ITEMS = [("A1", "LINE 預訂成單", "傳一句話就建好", "首月"), ("A2", "對帳單", "月底產出", "首月之後")]


class ProposalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "a.png").write_bytes(PNG)

    def base(self, **kw):
        p = pk.Proposal(client="展示商行", by="小安", meeting="2026-12-05", made="2026-12-06", **kw)
        p.hero("訂單都在**同一個地方**", lead="這是 12 月 5 日聊完後整理的做法。")
        p.goal("每一張訂單都不會漏", outcomes=[("不漏單", "都在同一份"), ("找得到", "報名字就有")])
        p.first("第一個月先看到的事", feels=[dict(when="第 2–3 週", title="預訂變成訂單", text="不用再抄")],
                weeks=[("第 1 週", "寫下驗收條件"), ("第 4 週", "同仁試跑")])
        p.roadmap("先接單，再對帳", total="約 3–4 個月", basis="現場評估後確認", phases=PHASES, source="12/5 會議")
        p.plan(fit="線上版", why="您提到資料放雲端可以接受")
        p.asks([("指定一位窗口", "平常對接")])
        p.items(ITEMS)
        p.confirm(next_step="我會跟您約現場評估的時間。")
        return p

    def write(self, p, **kw):
        out = self.tmp / "out.html"
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            p.write(out=out, **kw)
        return out.read_text(encoding="utf-8"), buf.getvalue()

    # ── 結構 ──
    def test_fixed_page_order(self):
        html, log = self.write(self.base())
        pages = re.findall(r'<section id="p(\d+)" class="slide ([^"]*)"', html)
        self.assertEqual([int(n) for n, _ in pages], list(range(1, len(pages) + 1)))
        self.assertEqual(pages[0][1], "cover-slide")
        self.assertEqual(pages[1][1], "p-summary")          # 第 2 頁是概要，目錄接在後面
        self.assertEqual(pages[2][1], "toc-slide")
        self.assertEqual(pages[-1][1], "back-slide")
        titles = [re.sub(r"<[^>]+>", "", t) for t in re.findall(r"<h2>(.*?)</h2>", html)]
        self.assertEqual(titles, ["訂單都在同一個地方", "目錄", "每一張訂單都不會漏", "不買現成的，用 AI 自己做", "第一個月先看到的事", "先接單，再對帳", "建議用「線上版」",
                                  "AI GO 不只有線上版：5 種方案", "想請您幫忙的，只有這幾件",
                                  "名詞說明", "完整工作清單", "照這樣進行，回覆小安就好"])
        self.assertIn("在 LINE 回覆小安：「照這樣進行」", html)
        self.assertIn("例如「A2 要改」", html)
        self.assertIn("slides 14", log)
        self.assertIn("承諾清單", log)

    # ── 現在大家怎麼做（公版市場數據，自動放）──
    def test_market_page_is_automatic(self):
        p = self.base()
        html, log = self.write(p)
        page = html[html.index('<div class="p-mk">'):]
        page = page[:page.index("</section>")]
        data = mk.load()
        for x in data["rows"]:                      # 數字、分母、說法、來源、樣本都要在同一頁
            for k in ("num", "who", "text", "source", "sample"):
                self.assertIn(x[k], page)
        rows = [c for c in p.commitments() if c[0] == "市場數據"]
        self.assertEqual(len(rows), len(data["rows"]))
        self.assertTrue(all(str(data["version"]) in c[2] for c in rows))
        self.assertIn(f"市場數據：公版 {data['version']}", log)

    def test_market_page_can_be_skipped_with_a_reason(self):
        p = self.base()
        p.market(skip="客戶已經決定要做")
        html, log = self.write(p)
        self.assertNotIn('<div class="p-mk">', html)
        self.assertIn("slides 13", log)
        self.assertIn(("市場數據", "不放「現在大家怎麼做」：客戶已經決定要做", "使用者確認"), p.commitments())
        with self.assertRaisesRegex(pk.ProposalError, "要寫原因"):
            p.market(skip="")

    def test_market_table_rules(self):
        text = mk.FILE.read_text(encoding="utf-8")
        f = self.tmp / "market.md"
        for bad, msg in ((text.replace("版本：", "日期："), "版本"),
                         (text.replace("| 企業受訪者 |", "|  |"), "分母"),
                         (text.replace("| 管不到 | 60%", "| 自己做 | 60%"), "位置")):
            f.write_text(bad, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, msg):
                mk.load(f)
        self.assertFalse([r for r in mk.load()["rows"] if "95%" in r["num"]])

    def test_toc_groups_are_the_four_parts(self):
        html, _ = self.write(self.base())
        toc = html[html.index('class="slide toc-slide"'):html.index('id="p04"')]
        self.assertEqual(re.findall(r'class="toc-h[^"]*"[^>]*>.*?<b>([^<]+)</b>', toc), ["您要的結果", "第一個月", "怎麼走", "確認與回覆"])

    def test_latin_signer_gets_spaces(self):
        p = pk.Proposal(client="展示商行", by="YIAN", meeting="2026-12-05", made="2026-12-06")
        p.confirm(next_step="我會跟您約時間。")
        self.assertEqual(p._confirm["title"], "照這樣進行，回覆 YIAN 就好")

    def test_hand_arranged_pages_are_rejected(self):
        p = self.base()
        for fn in (p.slide, p.raw, p.cover, p.divider, p.back_cover, p.toc):
            with self.assertRaisesRegex(pk.ProposalError, "頁序固定"):
                fn("x")

    def test_items_paginate_evenly(self):
        p = self.base()
        p.items([(f"A{i}", f"項目 {i}", "說明", "首月") for i in range(1, 11)])
        html, _ = self.write(p)
        self.assertIn("完整工作清單（1／2）", html)
        self.assertIn("完整工作清單（2／2）", html)
        tables = re.findall(r'<table class="t p-items">.*?</table>', html, re.S)
        self.assertEqual([t.count("<tr>") - 1 for t in tables], [5, 5])

    def test_missing_section(self):
        p = pk.Proposal(client="展示商行", by="小安", meeting="2026-12-05", made="2026-12-06")
        p.hero("標題")
        with self.assertRaisesRegex(pk.ProposalError, r"缺必填的部分：goal\(\)、first\(\)、roadmap\(\)、plan\(\)、asks\(\)、items\(\)、confirm\(\)"):
            p.write(out=self.tmp / "x.html")

    def test_meeting_after_made(self):
        with self.assertRaisesRegex(pk.ProposalError, "會議日"):
            pk.Proposal(client="展示商行", by="小安", meeting="2026-12-08", made="2026-12-06")

    def test_page_titles_are_short(self):
        p = self.base()
        with self.assertRaisesRegex(pk.ProposalError, "標題 ≤ 30 字"):
            p.goal("很" * 31, outcomes=[("a", "b"), ("c", "d")])
        with self.assertRaisesRegex(pk.ProposalError, "標題 ≤ 30 字"):
            p.hero("長" * 31)

    # ── 概要（第 2 頁）──
    def summary(self, html):
        return html[html.index('class="slide p-summary"'):html.index('id="p03"')]

    def test_summary_page_pulls_from_the_rest(self):
        html, _ = self.write(self.base())
        page = self.summary(html)
        toc = html[html.index('class="slide toc-slide"'):html.index('id="p04"')]
        self.assertNotIn("概要", toc)                                          # 概要頁不列進目錄
        self.assertIn('<div class="kicker">概要 · 一頁看完</div>', page)
        self.assertIn('<span class="hl">同一個地方</span>', page)                 # 封面那句話
        self.assertIn("<b>預訂變成訂單</b>", page)                               # 最先感受到的事
        self.assertIn('<span class="s">不用再抄。</span>', page)                  # 沒寫 short → 說明的第一句
        self.assertIn('<span class="chip info">第 2–3 週 看得到</span>', page)    # 哪一週
        self.assertIn("<li><b>首月</b>接單</li>", page)                          # 怎麼走
        self.assertIn("整體約 3–4 個月（現場評估後確認）", page)
        self.assertIn("建議方案：<b>線上版</b>", page)
        self.assertIn("<b>下一步</b>覺得可以，在 LINE 回覆小安「照這樣進行」。我會跟您約現場評估的時間。", page)
        self.assertNotIn("p-impact", page)                                      # 沒有數字就不放數字列

    def test_summary_short_line(self):
        p = self.base()
        p.first("第一個月先看到的事", feels=[dict(when="第 2 週", title="預訂變成訂單", text="說明" * 30 + "。第二句。", short="不用再抄到訂單本")],
                weeks=[("第 1 週", "寫下驗收條件"), ("第 4 週", "同仁試跑")])
        self.assertIn('<span class="s">不用再抄到訂單本</span>', self.summary(self.write(p)[0]))
        p.first("第一個月先看到的事", feels=[dict(when="第 2 週", title="預訂變成訂單", text="說明" * 30 + "。")],
                weeks=[("第 1 週", "寫下驗收條件"), ("第 4 週", "同仁試跑")])
        self.assertNotIn('class="s"', self.summary(self.write(p)[0]))           # 第一句太長就不放，不截斷
        with self.assertRaisesRegex(pk.ProposalError, "short ≤ 44 字"):
            p.first("標題", feels=[dict(when="第 2 週", title="a", text="b", short="長" * 45)], weeks=[("第 1 週", "x"), ("第 2 週", "y")])

    def test_summary_without_plan_page(self):
        p = self.base()
        p.plan(skip="客戶已經簽線上版")
        self.assertNotIn("建議方案", self.summary(self.write(p)[0]))

    def test_impact_bar_is_optional_and_sourced(self):
        p = self.base()
        p.impact(total="42–81", unit="小時／每月", rows=[("更新交期", "每天 2 小時", "15 分鐘"), ("查圖面", "一家家登入", "看通知就好")],
                 basis="預估，以實際使用後的數字確認", source="12/5 會議")
        html, log = self.write(p)                     # 這裡的時間不用另外 commit
        page = self.summary(html)
        self.assertIn("<b>42–81</b><span>小時／每月</span>", page)
        self.assertIn("<li>更新交期：每天 2 小時 → <b>15 分鐘</b></li>", page)
        self.assertIn("<small>預估，以實際使用後的數字確認</small>", page)
        rows = p.commitments()
        self.assertIn(("成效", "42–81 小時／每月（預估，以實際使用後的數字確認）", "12/5 會議"), rows)
        self.assertIn(("成效", "更新交期：每天 2 小時 → 15 分鐘", "12/5 會議"), rows)
        self.assertIn("[成效] 42–81 小時／每月", log)

    def test_impact_validation_and_lint(self):
        p = self.base()
        with self.assertRaisesRegex(pk.ProposalError, "要寫 basis"):
            p.impact(total="40", unit="小時", rows=[("a", "b", "c")], basis="", source="會議")
        with self.assertRaisesRegex(pk.ProposalError, "要寫 source"):
            p.impact(total="40", unit="小時", rows=[("a", "b", "c")], basis="預估", source="")
        with self.assertRaisesRegex(pk.ProposalError, r"rows 每列要是 \(哪件事, 現在, 之後\)"):
            p.impact(total="40", unit="小時", rows=[("a", "b")], basis="預估", source="會議")
        p.impact(total="40", unit="小時", rows=[("對帳", "半天", "大幅提升")], basis="預估", source="會議")
        with self.assertRaisesRegex(pk.ProposalError, "推銷語「大幅提升」"):
            p.write(out=self.tmp / "x.html")

    # ── 適合的方案（預設要放）──
    def test_plan_is_required_by_default(self):
        p = self.base()
        p._plan = None
        with self.assertRaisesRegex(pk.ProposalError, r'缺必填的部分：plan\(\)（方案介紹預設要放.*skip="原因"'):
            p.write(out=self.tmp / "x.html")

    def test_plan_pages_show_fit_and_all_plans(self):
        p = self.base()
        p.plan(fit="地端安裝版+AI 仍用線上", why="資料要留在店裡的主機", alt="線上版", alt_why="想先試用可以從這個開始")
        html, log = self.write(p)
        self.assertIn("<h2>建議用「地端安裝版＋AI 仍用線上」</h2>", html)      # 半形加號也認得，顯示用公版的名字
        page = html[html.index("<h2>AI GO 不只有線上版：5 種方案</h2>"):html.index("<h2>想請您幫忙的")]
        self.assertEqual(len(re.findall(r"<th[ >]", page)), 6)
        self.assertIn('<th class="fit">地端安裝版＋AI 仍用線上 <span class="chip info">建議</span></th>', page)
        self.assertIn('<th class="alt">線上版</th>', page)
        self.assertEqual(page.count('<td class="fit">'), len(p.plans["rows"]))
        self.assertIn("約 35 萬～40 萬／一次性", page)                       # 整張公版表都在
        v = p.plans["version"]
        self.assertIn(f"方案內容是 {v.year}/{v.month}/{v.day} 的公版資訊", page)
        self.assertIn("不含 AI GO 本身的費用，實際以報價單為準", page)
        rows = p.commitments()
        self.assertTrue(any(k == "方案" and x.startswith("建議「地端安裝版＋AI 仍用線上」：") and "約 5 萬～10 萬" in x and "公版方案表" in src
                            for k, x, src in rows))
        self.assertTrue(any(k == "方案" and x.startswith("另一個選擇「線上版」") for k, x, _ in rows))
        self.assertIn("方案：建議「地端安裝版+AI 仍用線上」，另一個選擇「線上版」", log)

    def test_plan_numbers_come_from_table_not_prose(self):
        p = self.base()
        p.plan(fit="線上版", why="買機器要 10 萬，先不要")
        with self.assertRaisesRegex(pk.ProposalError, "方案建議 有金額「10 萬」沒登記來源"):
            p.write(out=self.tmp / "x.html")

    def test_plan_skip_needs_reason_and_is_recorded(self):
        p = self.base()
        p.plan(skip="客戶已經簽線上版")
        html, log = self.write(p)
        self.assertNotIn("不只有線上版", html)
        self.assertIn(("方案", "不放方案頁：客戶已經簽線上版", "使用者確認"), p.commitments())
        self.assertIn("方案：不放（客戶已經簽線上版）", log)
        with self.assertRaisesRegex(pk.ProposalError, "擇一"):
            p.plan(fit="線上版", why="x", skip="y")

    def test_plan_validation(self):
        p = self.base()
        with self.assertRaisesRegex(pk.ProposalError, "方案表沒有「雲端版」。有：線上版／"):
            p.plan(fit="雲端版", why="x")
        with self.assertRaisesRegex(pk.ProposalError, "要給 fit"):
            p.plan()
        with self.assertRaisesRegex(pk.ProposalError, "要寫 why"):
            p.plan(fit="線上版")
        with self.assertRaisesRegex(pk.ProposalError, "alt 要是另一個方案"):
            p.plan(fit="線上版", why="x", alt="線上版", alt_why="y")
        with self.assertRaisesRegex(pk.ProposalError, "alt 要是另一個方案"):
            p.plan(fit="線上版", why="x", alt="地端安裝版＋AI 也用地端")

    # ── 明確時間 ──
    def test_item_needs_phase_from_roadmap(self):
        p = self.base()
        p.items([("A1", "預訂成單", "…", "下個月")])
        with self.assertRaisesRegex(pk.ProposalError, r"階段要是 roadmap\(\) 的階段名.*A1「下個月」"):
            p.write(out=self.tmp / "x.html")
        with self.assertRaisesRegex(pk.ProposalError, "沒有掛階段"):
            p.items([("A1", "預訂成單", "…", "")])

    def test_feel_needs_week_and_total_needs_basis(self):
        p = self.base()
        with self.assertRaisesRegex(pk.ProposalError, "每件事都要寫哪一週看得到"):
            p.first("標題", feels=[dict(title="a", text="b")], weeks=[("第 1 週", "x"), ("第 2 週", "y")])
        with self.assertRaisesRegex(pk.ProposalError, "basis"):
            p.roadmap("標題", total="約 3 個月", basis="", phases=PHASES, source="會議")
        with self.assertRaisesRegex(pk.ProposalError, "next_step"):
            p.confirm(next_step="")

    def test_item_id_rules(self):
        p = self.base()
        with self.assertRaisesRegex(pk.ProposalError, "編號要像 A1"):
            p.items([("1", "a", "b", "首月")])
        with self.assertRaisesRegex(pk.ProposalError, "編號重複"):
            p.items([("A1", "a", "b", "首月"), ("A1", "c", "d", "首月")])

    # ── 承諾清單 ──
    def test_uncommitted_promise_blocks(self):
        p = self.base()
        p.who([dict(title="技術支援", points=["30 分鐘內有人回覆", "14 天不滿意，退款"])])
        with self.assertRaises(pk.ProposalError) as cm:
            p.write(out=self.tmp / "x.html")
        msg = str(cm.exception)
        self.assertIn("時間「30 分鐘」沒登記來源", msg)
        self.assertIn("時間「14 天」沒登記來源", msg)
        self.assertIn("保障「退款」沒登記來源", msg)

    def test_committed_promise_passes_and_is_listed(self):
        p = self.base()
        p.who([dict(title="技術支援", points=["30 分鐘內有人回覆", "14 天不滿意，退款"])])
        p.commit("30 分鐘內有人回覆", source="公司條款")
        p.commit("14 天不滿意，退款", source="公司條款")
        _, log = self.write(p)
        rows = p.commitments()
        self.assertIn(("時間", "30 分鐘內有人回覆", "公司條款"), rows)
        self.assertIn(("時程", "整體 約 3–4 個月（現場評估後確認）", "12/5 會議"), rows)
        self.assertIn(("時程", "首月 的工作：A1", "12/5 會議"), rows)
        self.assertIn("14 天不滿意，退款", log)

    def test_stale_commit_blocks(self):
        p = self.base()
        p.commit("7 天內上線", source="會議")
        with self.assertRaisesRegex(pk.ProposalError, "承諾清單登記了「7 天內上線」，但文件裡沒有這句"):
            p.write(out=self.tmp / "x.html")

    def test_ordinals_meeting_date_and_feature_wording_are_not_promises(self):
        p = self.base()
        p.goal("第一個月先把第 2 步做好", outcomes=[("每天的生產單", "每天早上整理好"), ("第 3 站", "12 月 5 日談的")])
        self.write(p)   # 不丟例外

    def test_other_dates_and_service_frequency_are_promises(self):
        p = self.base()
        p.asks([("12/20 前給名冊", "每週回報進度")])
        with self.assertRaises(pk.ProposalError) as cm:
            p.write(out=self.tmp / "x.html")
        self.assertIn("日期「12/20」", str(cm.exception))
        self.assertIn("頻率「每週回報」", str(cm.exception))

    def test_draft_until_approved(self):
        p = self.base()
        self.assertEqual(pk.proposal_filename("展示商行", p.made, draft=True), "AI GO 展示商行 業務提案 20261206 草稿.pdf")
        self.assertEqual(pk.proposal_filename("展示/商行", p.made, ".html", app="訂單中心"), "AI GO 展示_商行 訂單中心 業務提案 20261206.html")
        self.assertEqual(p.filename(), "AI GO 展示商行 業務提案 20261206 草稿.pdf")
        html, log = self.write(p)
        self.assertIn('class="p-draft"', html)
        self.assertIn("草稿・承諾清單尚未核准", html)
        self.assertIn("<title>AI GO 展示商行 業務提案 20261206 草稿</title>", html)
        self.assertIn("這是草稿", log)
        html, log = self.write(p, approved_by="王小明 2026-12-06")
        self.assertNotIn('class="p-draft"', html)
        self.assertNotIn("草稿", html)
        self.assertEqual(p.filename(), "AI GO 展示商行 業務提案 20261206.pdf")
        self.assertNotIn("這是草稿", log)
        side = (self.tmp / "out 承諾清單.md").read_text(encoding="utf-8")
        self.assertIn("核准：王小明 2026-12-06", side)

    # ── 用語 ──
    def test_internal_and_hype_words_block(self):
        p = self.base()
        p.asks([("先做 PoC", "無縫串接，部署到正式站")])
        with self.assertRaises(pk.ProposalError) as cm:
            p.write(out=self.tmp / "x.html")
        msg = str(cm.exception)
        self.assertIn("內部講法「PoC」→ 改寫成「試跑」", msg)
        self.assertIn("推銷語「無縫」", msg)
        self.assertIn("「部署」", msg)

    def test_allow_and_quotes_bypass_lint(self):
        p = self.base(allow=["PoC"])
        p.asks([("先做 PoC", "您說的「SLA」我們寫成回覆時間")])
        self.write(p)

    def test_secret_blocks(self):
        p = self.base()
        p.asks([("登入看示範", "密碼：abc12345")])
        with self.assertRaisesRegex(pk.ProposalError, "疑似密碼或金鑰"):
            p.write(out=self.tmp / "x.html")

    def test_text_is_escaped(self):
        p = self.base()
        p.asks([("<script>alert(1)</script>", "")])
        html, _ = self.write(p)
        self.assertNotIn("<script>alert(1)", html)
        self.assertIn("&lt;script&gt;alert(1)", html)

    # ── 公版名詞 ──
    def test_glossary_terms_auto_explained(self):
        html, log = self.write(self.base())
        page = html[html.index("<h2>名詞說明</h2>"):html.index("<h2>完整工作清單</h2>")]
        for term in ("驗收條件", "現場評估", "試跑"):
            self.assertIn(f"<td><b>{term}</b></td>", page)
        self.assertIn(gl.define("驗收條件")[1], page)
        self.assertIn(gl.define("驗收條件")[2], page)
        self.assertNotIn("<td><b>窗口</b></td>", page)          # 「直接用」的詞不解釋

    def test_term_placed_in_card_is_not_repeated(self):
        p = self.base()
        p.who([dict(title="專屬工程師（FDE）", term="FDE", points=["全程由他負責"])])
        html, _ = self.write(p)
        self.assertIn("FDE 是什麼？", html)
        terms = html[html.index("<h2>名詞說明</h2>"):html.index("<h2>完整工作清單</h2>")]
        self.assertNotIn("<td><b>FDE</b></td>", terms)
        with self.assertRaisesRegex(KeyError, "公版名詞表沒有「XYZ」"):
            p.explain("XYZ")

    # ── 畫面 ──
    def test_screens_get_their_own_pages_and_labels(self):
        p = self.base()
        p.first("第一個月先看到的事",
                feels=[dict(when="第 2 週", title="預訂變成訂單", text="不用再抄", screen=p.mock(self.tmp / "a.png", "預訂單")),
                       dict(when="第 3 週", title="生產單", text="整理好", screen=p.demo(self.tmp / "a.png", "生產單"))],
                weeks=[("第 1 週", "寫下驗收條件"), ("第 4 週", "同仁試跑")])
        html, log = self.write(p)
        self.assertEqual(re.findall(r'<img src="([^"]+)"', html), ["a.png", "a.png"])     # 相對路徑，render.mjs 轉 PDF 時內嵌
        self.assertIn('<div class="bar"><i></i><i></i><i></i><span>示意畫面</span></div>', html)
        self.assertIn('<div class="bar"><i></i><i></i><i></i><span>示範畫面</span></div>', html)
        self.assertIn("示意畫面：" + gl.define("示意畫面")[1], html)
        self.assertIn('alt="示意畫面：預訂單"', html)
        self.assertIn('<div class="kicker">第一個月 · 第 2 週</div><h2>預訂變成訂單</h2>', html)
        self.assertIn("slides 16", log)
        with self.assertRaisesRegex(pk.ProposalError, "找不到畫面檔"):
            p.mock(self.tmp / "none.png", "x")

    def test_text_only_proposal(self):
        html, log = self.write(self.base())
        self.assertNotIn("<figure", html)
        self.assertNotIn("<img", html)
        self.assertIn("畫面：沒有（純文字）", log)


class GlossaryTests(unittest.TestCase):
    def test_table_loads(self):
        g = gl.load()
        self.assertIn("FDE", g["terms"])
        self.assertEqual(g["terms"]["FDE"]["level"], gl.EXPLAIN)
        self.assertIn("專屬工程師", g["terms"]["FDE"]["aliases"])
        self.assertIn("不是修好的時間", g["terms"]["回覆時間"]["isnt"])
        self.assertEqual(g["rewrite"]["SLA"], "回覆時間")

    def test_used_and_internal(self):
        self.assertEqual(gl.used("專屬工程師會先做現場評估"), ["FDE", "現場評估"])
        self.assertEqual(gl.used("FDEX 不算"), [])
        self.assertEqual(gl.internal("先做 poc，「SLA」照舊"), [("PoC", "試跑"), ("POC", "試跑")])
        self.assertEqual(gl.define("專屬工程師")[0], "FDE")

    def test_plans_table_loads(self):
        P = pl.load()
        self.assertEqual(P["names"][0], "線上版")
        self.assertEqual(len(P["names"]), 5)
        self.assertEqual([a for a, _ in P["rows"]][:2], ["前置準備", "額外固定成本（不含 AI GO）"])
        self.assertEqual(pl.index("私有雲安裝版 + AI 私有雲部署", P), 4)
        self.assertEqual(dict(pl.facts("線上版", P, fit=True)), {"適合對象": "資料打算直接上雲、不再留地端的；或是未來想買斷、但想先試用的",
                                                                 "資安政策": "不在意資料上雲的"})
        self.assertEqual(dict(pl.facts("地端安裝版＋AI 也用地端", P))["AI 運算成本"], "無限")
        self.assertNotIn("適合對象", dict(pl.facts("線上版", P, fit=False)))

    def test_deck_rejects_proposal_purpose(self):
        self.assertIn("業務提案", dk.PURPOSES)
        with self.assertRaisesRegex(ValueError, "proposal_kit"):
            dk.Deck(tenant="展示公司", app="訂單中心", purposes=["業務提案"])


if __name__ == "__main__":
    unittest.main()
