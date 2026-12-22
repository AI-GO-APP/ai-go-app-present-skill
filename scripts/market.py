# -*- coding: utf-8 -*-
"""ai-go-app-present：公版市場數據表（references/market.md）的讀取與查詢（標準函式庫）。

數據表是唯一來源：這裡只把 markdown 的表讀進來，給 proposal_kit.py 的「現在大家怎麼做」頁用，也可以單獨查：

    python market.py            # 印出每個數字、分母、來源與被追問時怎麼答
"""
import datetime as _dt
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from glossary import _tables  # noqa: E402

FILE = HERE.parent / "references" / "market.md"
COLS = ("位置", "數字", "說的是誰", "內容", "來源", "樣本", "被追問時")
KEYS = ("place", "num", "who", "text", "source", "sample", "note")
BUILD, LOOSE = "自己做", "管不到"          # 上排三張卡／下排兩格
COUNT = {BUILD: 3, LOOSE: 2}
_VERSION = re.compile(r"^版本[:：]\s*(\d{4}-\d{2}-\d{2})\s*$", re.M)


def load(path=None):
    """→ {"version": date, "rows": [{place, num, who, text, source, sample, note}]}"""
    path = Path(path or FILE)
    text = path.read_text(encoding="utf-8")
    m = _VERSION.search(text)
    if not m:
        raise ValueError(f"{path.name} 要有一行「版本：YYYY-MM-DD」")
    for head, rows in _tables(text):
        if tuple(head) != COLS:
            continue
        out = []
        for r in rows:
            if len(r) != len(COLS) or not all(c.strip() for c in r):
                raise ValueError(f"{path.name}「{' '.join(r[:3])}」這一列每一欄都要有內容（分母、來源、樣本不能省）")
            out.append(dict(zip(KEYS, r)))
        got = {k: sum(x["place"] == k for x in out) for k in COUNT}
        if got != COUNT or len(out) != sum(COUNT.values()):
            raise ValueError(f"{path.name} 的「位置」要剛好 {COUNT[BUILD]} 列「{BUILD}」、{COUNT[LOOSE]} 列「{LOOSE}」（版面只放得下這些）")
        return {"version": _dt.date.fromisoformat(m.group(1)), "rows": out}
    raise ValueError(f"{path} 裡找不到數據表（表頭是「{'｜'.join(COLS)}」）")


def pick(place, data=None):
    return [r for r in (data or load())["rows"] if r["place"] == place]


def main():
    d = load()
    print(f"公版 {d['version']}")
    for r in d["rows"]:
        print(f"・{r['who']} {r['num']}：{r['text']}\n    來源：{r['source']}（{r['sample']}）\n    被追問時：{r['note']}")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    sys.exit(main())
