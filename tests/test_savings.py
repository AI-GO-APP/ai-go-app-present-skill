"""
savings 試算（算式同 AI GO Sales Demo 的 SavingsCalculator.tsx）與業務提案「算給您看」的單元測試。

執行：python -m unittest discover -s tests -v
"""

from __future__ import annotations
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
import proposal_kit as pk  # noqa: E402
import savings as sv  # noqa: E402
from savings import guess, said  # noqa: E402

PAINS = [dict(q="同一張單要打幾次？", answer="三次以上", before="進貨、銷貨、帳務各打一次", after="照片丟進來，確認就好"),
         dict(q="有沒有漏掉的單？", before="翻本子才知道", after="還沒處理的單列在同一頁")]


class ComputeTests(unittest.TestCase):
    def test_same_formula_as_sales_demo(self):
        # SavingsCalculator.tsx 的 placeholder 那組：3 人、40 張、15 分、30 次、5 張、8000 元；假設 60%／260／20%
        r = sv.compute(dict(people=3, orders=40, minutes=15, inquiries=30, errors=5, amount=8000, rate=60, wage=260, margin=20))
        daily = 40 * 15 + 30 * 3
        saved = daily * 0.6
        hours = saved / 60 * 264
        self.assertAlmostEqual(r["per_person"], saved / 3)
        self.assertAlmostEqual(r["yearly_hours"], hours)
        self.assertAlmostEqual(r["labor"], hours * 260)
        self.assertAlmostEqual(r["recovered"], 5 * 12 * 8000 * 0.2 * 0.6)
        self.assertAlmostEqual(r["monthly"], (hours * 260 + 57600) / 12)
        self.assertEqual((sv.WORKDAYS_PER_YEAR, sv.MINUTES_PER_INQUIRY, sv.DEFAULTS), (264, 3, {"rate": 60, "wage": 260, "margin": 20}))

    def test_partial_inputs_compute_what_they_can(self):
        r = sv.compute(dict(orders=40, minutes=15, rate=60, wage=260, margin=20))      # 沒人數、沒出錯
        self.assertIsNone(r["per_person"])
        self.assertIsNone(r["recovered"])
        self.assertIsNotNone(r["labor"])
        r = sv.compute(dict(errors=5, amount=8000, rate=60, wage=260, margin=20))      # 只有出錯單
        self.assertIsNone(r["yearly_hours"])
        self.assertAlmostEqual(r["monthly"], 57600 / 12)
        self.assertEqual(set(sv.compute(dict(rate=60, wage=260, margin=20)).values()), {None})

    def test_duration_and_money(self):
        self.assertEqual(sv.duration(45), "45 分鐘")
        self.assertEqual(sv.duration(120), "2 小時")
        self.assertEqual(sv.duration(119.7), "2 小時")
        self.assertEqual(sv.duration(108), "1 小時 48 分")
        self.assertEqual(sv.money(189446), "189,400")
        self.assertEqual(sv.money(8250), "8,250")


class EstimateTests(unittest.TestCase):
    def test_range_runs_through(self):
        e = sv.estimate(dict(orders=said(30, 40), minutes=guess(8, 12, why="同類客戶約十分鐘")))
        self.assertAlmostEqual(e["lo"]["yearly_hours"], 30 * 8 * 0.6 / 60 * 264)
        self.assertAlmostEqual(e["hi"]["yearly_hours"], 40 * 12 * 0.6 / 60 * 264)
        self.assertEqual(e["yearly_hours"], "634–1,267 小時")
        self.assertTrue(e["guessed"])
        self.assertIsNone(e["recovered"])
        kinds = {x["key"]: x["kind"] for x in e["rows"]}
        self.assertEqual(kinds, {"orders": sv.SAID, "minutes": sv.GUESS, "rate": sv.DEFAULT, "wage": sv.DEFAULT, "margin": sv.DEFAULT})

    def test_single_number_has_no_range(self):
        e = sv.estimate(dict(orders=said(40), minutes=said(15)))
        self.assertEqual(e["yearly_hours"], "1,584 小時")
        self.assertFalse(e["guessed"])

    def test_no_inputs_means_no_numbers(self):
        e = sv.estimate()
        self.assertFalse(e["any"])
        self.assertEqual(e["rows"], [])
        self.assertIsNone(e["monthly"])

    def test_inputs_must_say_where_they_come_from(self):
        with self.assertRaisesRegex(sv.SavingsError, "said"):
            sv.estimate(dict(orders=40))
        with self.assertRaisesRegex(sv.SavingsError, "why"):
            guess(30, 40, why="")
        with self.assertRaisesRegex(sv.SavingsError, "範圍"):
            guess(40, 40, why="估的")
        with self.assertRaisesRegex(sv.SavingsError, "大於 0"):
            said(0)
        with self.assertRaisesRegex(sv.SavingsError, "沒有「cost」"):
            sv.estimate(dict(cost=said(3)))
        with self.assertRaisesRegex(sv.SavingsError, "百分比"):
            sv.estimate(dict(rate=said(120)))

    def test_breakeven_needs_sourced_price(self):
        with self.assertRaisesRegex(sv.SavingsError, "來源"):
            sv.estimate(price=dict(amount=99000, per="年"))
        e = sv.estimate(dict(amount=guess(700, 900, why="常見售價")), price=dict(amount=99000, per="年", source="報價單"))
        b = e["breakeven"]
        self.assertEqual(b["monthly"], "8,250 元")
        self.assertEqual(b["need"][0][:2], ("每月要省下", "32 小時"))                 # 8250 ÷ 260
        self.assertEqual(b["need"][1][:2], ("或每月要救回", "46–59 張單"))             # 8250 ÷ (900×20%)、÷ (700×20%)
        self.assertIsNone(b["cover"])                                                 # 沒有效益數字就不比
        e = sv.estimate(dict(orders=said(40), minutes=said(15)), price=dict(amount=8000, per="月", source="報價單"))
        self.assertEqual(e["breakeven"]["cover"], "低估也超過門檻")
        self.assertEqual(len(e["breakeven"]["need"]), 1)                              # 沒有客單價就不算要救回幾張


class ProposalSavingsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def base(self):
        p = pk.Proposal(client="展示商行", by="小安", meeting="2026-12-05", made="2026-12-06")
        p.hero("訂單都在**同一個地方**", lead="這是 12 月 5 日聊完後整理的做法。")
        p.goal("每一張訂單都不會漏", outcomes=[("不漏單", "都在同一份"), ("找得到", "報名字就有")])
        p.first("第一個月先看到的事", feels=[dict(when="第 2–3 週", title="預訂變成訂單", text="不用再抄")],
                weeks=[("第 1 週", "寫下驗收條件"), ("第 4 週", "同仁試跑")])
        p.roadmap("先接單，再對帳", total="約 3–4 個月", basis="現場評估後確認", source="12/5 會議",
                  phases=[("第一步", "現場評估", "到店裡看"), ("首月", "接單", ""), ("首月之後", "對帳", "")])
        p.plan(fit="線上版", why="您提到資料放雲端可以接受")
        p.asks([("指定一位窗口", "平常對接")])
        p.items([("A1", "LINE 預訂成單", "傳一句話就建好", "首月"), ("A2", "對帳單", "月底產出", "首月之後")])
        p.confirm(next_step="我會跟您約現場評估的時間。")
        return p

    def write(self, p):
        out = self.tmp / "out.html"
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            p.write(out=out)
        return out.read_text(encoding="utf-8"), buf.getvalue()

    def test_pains_only_gives_one_page_without_numbers(self):
        p = self.base()
        p.savings(scene="三位同仁處理訂單，旺季常漏單。", pains=PAINS, source="12/5 會議")
        html, log = self.write(p)
        self.assertEqual(html.count('class="p-pain"'), 2)
        self.assertIn("您的情況：三次以上", html)
        self.assertNotIn('class="t p-inputs"', html)
        self.assertNotIn('class="p-impact"', html)
        self.assertIn("[試算] 情境：三位同仁處理訂單", log)

    def test_estimate_page_marks_every_number_with_its_origin(self):
        p = self.base()
        p.savings(scene="三位同仁處理訂單，旺季一天三四十張。", pains=PAINS, source="12/5 會議＋依情境推估",
                  inputs=dict(people=said(3), orders=said(30, 40, note="老闆說三四十張"),
                              minutes=guess(8, 12, why="同類客戶一張約十分鐘")),
                  price=dict(amount=99000, per="年", source="公版價目"))
        html, log = self.write(p)
        self.assertIn('class="t p-inputs"', html)
        for word in ("您說的", "依情境推估", "公版假設", "同類客戶一張約十分鐘", "回本門檻", "8,250 元", "主計總處", "請直接糾正"):
            self.assertIn(word, html)
        self.assertIn("估算每月多出", html)                         # 沒呼叫 impact() → 概要頁的數字列用試算結果
        self.assertIn("[試算] 一張單從收到到處理完 8–12 分鐘〔依情境推估：同類客戶一張約十分鐘〕", log)
        self.assertIn("[成效] 每月多出的效益", log)
        self.assertIn("← 公版價目", log)
        pages = html.split('<section id="p')
        at = lambda word: next(i for i, s in enumerate(pages) if word in s and "p-summary" not in s and "toc" not in s[:200])
        self.assertLess(at('class="p-pain"'), at('class="t p-inputs"'))
        self.assertLess(at('class="t p-inputs"'), at('class="p-line"'))               # 排在第一個月之後、怎麼走之前

    def test_impact_wins_the_summary_bar(self):
        p = self.base()
        p.impact(total="20–30", unit="小時／每月", rows=[("抄單", "每張三分鐘上下", "按一下")], basis="預估", source="12/5 會議")
        p.savings(scene="三位同仁處理訂單。", pains=PAINS, source="12/5 會議", inputs=dict(orders=said(40), minutes=said(15)))
        html, _ = self.write(p)
        self.assertNotIn("估算每月多出", html)

    def test_validation(self):
        p = self.base()
        with self.assertRaisesRegex(pk.ProposalError, "scene"):
            p.savings(scene="", pains=PAINS, source="會議")
        with self.assertRaisesRegex(pk.ProposalError, "source"):
            p.savings(scene="情境", pains=PAINS, source="")
        with self.assertRaisesRegex(pk.ProposalError, "1～4"):
            p.savings(scene="情境", pains=[], source="會議")
        with self.assertRaisesRegex(pk.ProposalError, "before"):
            p.savings(scene="情境", pains=[dict(q="問題", after="之後")], source="會議")
        with self.assertRaisesRegex(pk.ProposalError, "said"):
            p.savings(scene="情境", pains=PAINS, source="會議", inputs=dict(orders=40))
        with self.assertRaisesRegex(pk.ProposalError, "≤ 90"):
            p.savings(scene="情" * 91, pains=PAINS, source="會議")

    def test_hype_in_reasons_is_linted(self):
        p = self.base()
        p.savings(scene="三位同仁處理訂單。", pains=PAINS, source="會議",
                  inputs=dict(orders=said(40), minutes=guess(8, 12, why="無縫接手後會更快")))
        with self.assertRaisesRegex(pk.ProposalError, "無縫"):
            self.write(p)


if __name__ == "__main__":
    unittest.main()
