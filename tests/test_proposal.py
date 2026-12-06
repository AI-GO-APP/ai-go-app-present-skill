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
    def test_four_chapters_and_default_reply(self):
        html, log = self.write(self.base())
        self.assertEqual(re.findall(r'<section id="ch(\d)" class="ch">', html), ["1", "2", "3", "4"])
        self.assertIn("這一頁不會自動送出任何資料", html)
        self.assertIn("照這樣進行，傳給 小安", html)
        data = json.loads(re.search(r'id="p-data">(.*?)</script>', html, re.S).group(1))
        self.assertEqual([i["id"] for i in data["items"]], ["A1", "A2"])
        self.assertTrue(data["draft"])
        self.assertIn("承諾清單", log)

    def test_no_external_resources(self):
        html, _ = self.write(self.base())
        self.assertNotRegex(html, r'<link|<script src|<iframe|src="http')

    def test_missing_section(self):
        p = pk.Proposal(client="展示商行", by="小安", meeting="2026-12-05", made="2026-12-06")
        p.hero("標題")
        with self.assertRaisesRegex(pk.ProposalError, r"缺必填的部分：goal\(\)、first\(\)、roadmap\(\)、asks\(\)、items\(\)、confirm\(\)"):
            p.write(out=self.tmp / "x.html")

    def test_meeting_after_made(self):
        with self.assertRaisesRegex(pk.ProposalError, "會議日"):
            pk.Proposal(client="展示商行", by="小安", meeting="2026-12-08", made="2026-12-06")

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
        self.assertEqual(pk.proposal_filename("展示商行", p.made, draft=True), "AI GO 展示商行 業務提案 20261206 草稿.html")
        self.assertEqual(pk.proposal_filename("展示/商行", p.made, app="訂單中心"), "AI GO 展示_商行 訂單中心 業務提案 20261206.html")
        html, log = self.write(p)
        self.assertIn('class="draft"', html)
        self.assertIn("這是草稿", log)
        html, log = self.write(p, approved_by="王小明 2026-12-06")
        self.assertNotIn('class="draft"', html)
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
        self.assertIn("名詞說明", html)
        for term in ("驗收條件", "現場評估", "試跑"):
            self.assertIn(f"<dt>{term}</dt>", html)
        self.assertIn(gl.define("驗收條件")[1], html)
        self.assertNotIn("<dt>窗口</dt>", html)          # 「直接用」的詞不解釋

    def test_term_placed_in_card_is_not_repeated(self):
        p = self.base()
        p.who([dict(title="專屬工程師（FDE）", term="FDE", points=["全程由他負責"])])
        html, _ = self.write(p)
        self.assertIn("FDE 是什麼？", html)
        self.assertNotIn("<dt>FDE</dt>", html)
        with self.assertRaisesRegex(KeyError, "公版名詞表沒有「XYZ」"):
            p.term("XYZ")

    # ── 畫面 ──
    def test_screens_are_embedded_and_labeled(self):
        p = self.base()
        p.first("第一個月先看到的事",
                feels=[dict(when="第 2 週", title="預訂變成訂單", text="不用再抄", screen=p.mock(self.tmp / "a.png", "預訂單")),
                       dict(when="第 3 週", title="生產單", text="整理好", screen=p.demo(self.tmp / "a.png", "生產單"))],
                weeks=[("第 1 週", "寫下驗收條件"), ("第 4 週", "同仁試跑")])
        html, log = self.write(p)
        self.assertEqual(len(re.findall(r'<img src="data:image/', html)), 2)
        self.assertIn('<span class="tag">示意畫面</span>', html)
        self.assertIn('<span class="tag">示範畫面</span>', html)
        self.assertIn("標「示意畫面」的圖：" + gl.define("示意畫面")[1], html)
        self.assertIn('alt="示意畫面：預訂單"', html)
        with self.assertRaisesRegex(pk.ProposalError, "找不到畫面檔"):
            p.mock(self.tmp / "none.png", "x")

    def test_text_only_proposal(self):
        html, log = self.write(self.base())
        self.assertNotIn("<figure", html)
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

    def test_deck_rejects_proposal_purpose(self):
        self.assertIn("業務提案", dk.PURPOSES)
        with self.assertRaisesRegex(ValueError, "proposal_kit"):
            dk.Deck(tenant="展示公司", app="訂單中心", purposes=["業務提案"])


if __name__ == "__main__":
    unittest.main()
