# -*- coding: utf-8 -*-
"""ai-go-app-present：「算給您看」的試算——算式、常數、預設假設都照 AI GO Sales Demo 的「算算能省多少」
（overlay/files/frontend/src/components/sales-demo/SavingsCalculator.tsx 的 compute()），兩邊算出來要一樣。

和 Sales Demo 的差別只有兩個：
1. 業務提案是 PDF、不能現場填，所以數字在產生時就要定下來：客戶講過的用 said()，沒講的由製作的人
   **依使用者給的情境推估一個範圍** guess(低, 高, why=怎麼推的)。範圍會一路算到結果（低 → 高）。
2. 多一個「回本門檻」：有價格（要有來源）才算，每月要省幾小時、要救回幾張單才打平。

    from savings import said, guess, estimate
    r = estimate(dict(orders=guess(30, 50, why="旺季一天叫氣單，老闆說三四十張"), minutes=said(15),
                      inquiries=guess(12, 20, why="「十幾通以上」")), price=dict(amount=99000, per="年", source="報價單"))
    r["monthly"]  → "23,000–38,000 元"
"""
import math

WORKDAYS_PER_YEAR = 22 * 12       # 一年的工作天
MINUTES_PER_INQUIRY = 3           # 被問一次「進度到哪了」花幾分鐘

# 客戶的量（都可以不給；給幾個算幾個）
WORK = (
    ("people", "幾個人在處理這些事", "人"),
    ("orders", "一天處理幾張單", "張"),
    ("minutes", "一張單從收到到處理完", "分鐘"),
    ("inquiries", "一天被問「進度到哪了」", "次"),
    ("errors", "一個月出錯或漏掉的單", "張"),
    ("amount", "一張單平均金額", "元"),
)
# 估算假設（有公版預設，可以改）
ASSUME = (
    ("rate", "系統接手比例", "%"),
    ("wage", "人力成本（含勞健保）", "元／小時"),
    ("margin", "毛利率", "%"),
)
DEFAULTS = {"rate": 60, "wage": 260, "margin": 20}
LABEL = {k: (label, unit) for k, label, unit in WORK + ASSUME}
KEYS = tuple(LABEL)

SAID, GUESS, DEFAULT = "您說的", "依情境推估", "公版假設"
FORMULA = (f"算法：每天工作時間＝單量 × 每單分鐘＋被問次數 × {MINUTES_PER_INQUIRY} 分鐘，乘上系統接手比例；"
           f"一年以 {WORKDAYS_PER_YEAR} 個工作天計。救回的毛利＝每月出錯單數 × 客單價 × 毛利率 × 系統接手比例。")
DEFAULT_SOURCE = ("公版假設的來源：人力成本依行政院主計總處 2025 年工業及服務業受僱員工經常性薪資中位數每月 38,406 元，"
                  "加雇主負擔勞保、健保、勞退約 19%，以每月 22 天、每天 8 小時計，約每小時 260 元。"
                  "毛利率各行業差異大，預設 20% 僅供參考；系統接手比例預設 60%。")
BASIS = "估算，實際以導入後的數字為準"


class SavingsError(ValueError):
    pass


class Num:
    """一個輸入：lo～hi（單一數字時相同）、來源種類、怎麼來的。"""

    def __init__(self, lo, hi, kind, why=""):
        try:
            lo, hi = float(lo), float(hi)
        except (TypeError, ValueError):
            raise SavingsError(f"試算的數字要是數值：{lo!r}、{hi!r}") from None
        if not (math.isfinite(lo) and math.isfinite(hi)) or lo <= 0 or hi < lo:
            raise SavingsError(f"試算的數字要大於 0，範圍要低的在前：{lo:g}、{hi:g}（沒有這個數字就不要放這一格）")
        self.lo, self.hi, self.kind, self.why = lo, hi, kind, str(why or "").strip()

    @property
    def text(self):
        return span(self.lo, self.hi, lambda x: f"{x:,.10g}")


def said(value, hi=None, note=""):
    """客戶自己講過的數字（會議紀錄裡有）。講的是範圍就給兩個：said(30, 40)。note＝他的原話或哪次講的（選填）。"""
    return Num(value, value if hi is None else hi, SAID, note)


def guess(lo, hi, why):
    """客戶沒講數字、依使用者給的情境推估的範圍。why 必填：從情境的哪句話、怎麼推出來的（會印在簡報上）。
    一律給範圍（低, 高），不給單一數字——推估的東西寫成一個精確數字，客戶會當成事實。"""
    if not str(why or "").strip():
        raise SavingsError("guess(低, 高, why=…) 要寫 why：從情境的哪句話、怎麼推出這個範圍")
    if float(hi) <= float(lo):
        raise SavingsError(f"guess() 要給範圍（低 < 高）：{lo}、{hi}。客戶講過確切數字才用 said()")
    return Num(lo, hi, GUESS, why)


def span(lo, hi, fmt):
    a, b = fmt(lo), fmt(hi)
    return a if a == b else f"{a}–{b}"


def _round(n):
    """金額不裝精確：一萬以上取到百位、一千以上取到十位。"""
    step = 100 if n >= 10000 else 10 if n >= 1000 else 1
    return int(round(n / step) * step)


def money(n):
    return f"{_round(n):,}"


def duration(minutes):
    if minutes < 60:
        return f"{round(minutes)} 分鐘"
    h, m = int(minutes // 60), round(minutes % 60)
    if m == 60:
        h, m = h + 1, 0
    return f"{h} 小時 {m} 分" if m else f"{h} 小時"


def compute(v):
    """和 SavingsCalculator.tsx 的 compute() 同一套算式。v＝{key: 數值}（沒有的當 0）→ 原始數值（沒得算的是 None）。"""
    g = lambda k: max(float(v.get(k) or 0), 0.0)
    people, orders, minutes, inquiries, errors, amount = (g(k) for k, _, _ in WORK)
    rate, wage, margin = min(g("rate"), 100) / 100, g("wage"), min(g("margin"), 100) / 100
    daily = orders * minutes + inquiries * MINUTES_PER_INQUIRY
    saved = daily * rate
    has_time = daily > 0 and rate > 0
    hours = saved / 60 * WORKDAYS_PER_YEAR
    labor = hours * wage
    recovered = errors * 12 * amount * margin * rate
    has_rec = errors > 0 and amount > 0 and margin > 0 and rate > 0
    has_money = (has_time and wage > 0) or has_rec
    return dict(
        per_person=saved / people if has_time and people > 0 else None,      # 分鐘／人／天
        yearly_hours=hours if has_time else None,
        labor=labor if has_time and wage > 0 else None,                      # 元／年
        recovered=recovered if has_rec else None,                            # 元／年
        monthly=(labor + recovered) / 12 if has_money else None,             # 元／月
        monthly_hours=hours / 12 if has_time else None,
    )


def estimate(inputs=None, price=None):
    """inputs＝{key: said(…)／guess(…)}（key 見 WORK、ASSUME；假設沒給就用公版預設）；
    price＝dict(amount=金額, per="年"｜"月", source=來源, label=選填)（選配，有才算回本門檻）。
    → dict：rows（每格輸入：項目、數字、來源種類、怎麼來的）、每個結果的顯示字串（沒得算＝None）、lo／hi 原始數值、breakeven。"""
    inputs = dict(inputs or {})
    for k, n in inputs.items():
        if k not in LABEL:
            raise SavingsError(f"試算沒有「{k}」這一格；可用的：{'、'.join(KEYS)}")
        if not isinstance(n, Num):
            raise SavingsError(f"試算的 {k} 要用 said(…)（客戶講過的）或 guess(低, 高, why=…)（依情境推估的），不直接寫數字")
    for k in ("rate", "margin"):
        if k in inputs and inputs[k].hi > 100:
            raise SavingsError(f"{LABEL[k][0]}是百分比，最多 100")
    work = [k for k, _, _ in WORK if k in inputs]
    full = dict(inputs)
    for k, d in DEFAULTS.items():
        full.setdefault(k, Num(d, d, DEFAULT))
    lo = compute({k: n.lo for k, n in full.items()})
    hi = compute({k: n.hi for k, n in full.items()})

    def show(key, fmt, unit=""):
        return None if lo[key] is None else span(lo[key], hi[key], fmt) + unit

    whole = lambda x: f"{round(x):,}"
    out = dict(
        lo=lo, hi=hi, any=lo["yearly_hours"] is not None or lo["recovered"] is not None,
        per_person=show("per_person", duration),
        yearly_hours=show("yearly_hours", whole, " 小時"),
        monthly_hours=show("monthly_hours", whole, " 小時"),
        labor=show("labor", money, " 元"),
        recovered=show("recovered", money, " 元"),
        monthly=show("monthly", money, " 元"),
        guessed=any(n.kind == GUESS for n in inputs.values()),
        rows=[dict(key=k, label=LABEL[k][0], unit=LABEL[k][1], text=full[k].text, kind=full[k].kind, why=full[k].why)
              for k in work + [k for k, _, _ in ASSUME if work or price]],
        breakeven=None,
    )
    if price:
        price = dict(price)
        try:
            amt = float(price.get("amount") or 0)
        except (TypeError, ValueError):
            amt = 0
        per = str(price.get("per") or "年")
        if amt <= 0 or per not in ("年", "月") or not str(price.get("source") or "").strip():
            raise SavingsError("price 要是 dict(amount=金額, per=\"年\"或\"月\", source=來源)：價格沒有來源（報價單、公版價目）就不放回本門檻")
        m = amt / 12 if per == "年" else amt
        wage, margin, amount = full["wage"], full["margin"], full.get("amount")
        need = [("每月要省下", span(m / wage.hi, m / wage.lo, whole) + " 小時", f"每月費用 ÷ 人力成本 {wage.text} 元／小時")]
        if amount:
            # 每單毛利越高，要救回的單越少：低標對高毛利
            need.append(("或每月要救回", span(m / (amount.hi * margin.hi / 100), m / (amount.lo * margin.lo / 100),
                                       lambda x: f"{math.ceil(x):,}") + " 張單",
                         f"每月費用 ÷ 每單毛利（客單價 {amount.text} 元 × 毛利率 {margin.text}%）"))
        cover = None
        if lo["monthly"] is not None:
            cover = "低估也超過門檻" if lo["monthly"] >= m else "高估才超過門檻" if hi["monthly"] >= m else "照這組數字還不到門檻"
        out["breakeven"] = dict(
            monthly=money(m) + " 元", need=need, cover=cover, source=str(price["source"]).strip(),
            label=str(price.get("label") or ("年繳" if per == "年" else "月繳")).strip(),
            how=(f"{amt:,.10g} 元 ÷ 12" if per == "年" else f"{amt:,.10g} 元"))
    return out
