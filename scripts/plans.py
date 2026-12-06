# -*- coding: utf-8 -*-
"""ai-go-app-present：AI GO 方案表（references/plans.md）的讀取與查詢（標準函式庫）。

方案表是唯一來源：這裡只把 markdown 的方案比較表讀進來，給 proposal_kit.py 的「適合的方案」頁用，也可以單獨查：

    python plans.py                       # 列出方案名與版本
    python plans.py "地端安裝版＋AI 仍用線上"   # 印出這個方案的每一項
"""
import datetime as _dt
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from glossary import _tables  # noqa: E402

FILE = HERE.parent / "references" / "plans.md"
FIT_ROWS = ("適合對象", "資安政策")     # 判斷適不適合用的列；其他列是條件與成本
_VERSION = re.compile(r"^版本[:：]\s*(\d{4}-\d{2}-\d{2})\s*$", re.M)


def norm(name):
    """方案名比對用：不分全形半形的加號、空白。"""
    return re.sub(r"\s+", "", str(name or "")).replace("+", "＋")


def load(path=None):
    """→ {"version": date, "names": [方案名], "rows": [(項目, [各方案的內容])]}"""
    path = Path(path or FILE)
    text = path.read_text(encoding="utf-8")
    m = _VERSION.search(text)
    if not m:
        raise ValueError(f"{path.name} 要有一行「版本：YYYY-MM-DD」：提案上會寫這是哪一天的公版資訊")
    for head, rows in _tables(text):
        if head[:1] == ["項目"]:
            names = head[1:]
            if len(names) < 2 or len({norm(n) for n in names}) != len(names):
                raise ValueError(f"{path.name} 的方案表至少兩個方案，方案名不能重複")
            out = []
            for r in rows:
                if len(r) != len(head) or not all(c.strip() for c in r):
                    raise ValueError(f"{path.name} 方案表「{r[0] if r else ''}」這一列要每個方案都有內容")
                out.append((r[0], r[1:]))
            labels = [a for a, _ in out]
            lack = [x for x in FIT_ROWS if x not in labels]
            if lack:
                raise ValueError(f"{path.name} 方案表少了這幾列：{'、'.join(lack)}")
            return {"version": _dt.date.fromisoformat(m.group(1)), "names": names, "rows": out}
    raise ValueError(f"{path} 裡找不到方案表（表頭第一欄是「項目」）")


def index(name, plans=None):
    """方案名 → 第幾欄；找不到丟 KeyError（訊息列出有哪些方案）。"""
    p = plans or load()
    for i, n in enumerate(p["names"]):
        if norm(n) == norm(name):
            return i
    raise KeyError(f"方案表沒有「{name}」。有：" + "／".join(p["names"]) + "（references/plans.md）")


def facts(name, plans=None, fit=None):
    """這個方案的 [(項目, 內容)]。fit=True 只要「適合對象／資安政策」，False 只要條件與成本，None 全部。"""
    p = plans or load()
    i = index(name, p)
    return [(label, cells[i]) for label, cells in p["rows"] if fit is None or (label in FIT_ROWS) == fit]


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    p = load()
    if not argv:
        print(f"公版 {p['version']}：" + "／".join(p["names"]))
        return 0
    for a in argv:
        print(p["names"][index(a, p)])
        for label, cell in facts(a, p):
            print(f"  {label}：{cell}")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    sys.exit(main())
