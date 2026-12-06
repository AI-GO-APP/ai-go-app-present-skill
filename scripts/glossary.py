# -*- coding: utf-8 -*-
"""ai-go-app-present：公版名詞表（references/glossary.md）的讀取與查詢（標準函式庫）。

名詞表是唯一來源：這裡只負責把 markdown 的兩張表讀進來，給 proposal_kit.py 用，也可以單獨查：

    python glossary.py                 # 列出全部名詞
    python glossary.py FDE 回覆時間     # 印出公版解釋
    python glossary.py --scan 草稿.txt  # 這段文字用到哪些要解釋的詞、哪些內部講法要改
"""
import re
import sys
from pathlib import Path

FILE = Path(__file__).resolve().parent.parent / "references" / "glossary.md"
EXPLAIN, PLAIN = "要解釋", "直接用"
_QUOTE = re.compile(r"「[^」]*」")


def _tables(text):
    """markdown 裡每張表 → (表頭 list, 列 list)。"""
    out, head, rows = [], None, []
    for line in text.splitlines() + [""]:
        s = line.strip()
        if s.startswith("|") and s.endswith("|"):
            cells = [c.strip() for c in s[1:-1].split("|")]
            if head is None:
                head = cells
            elif not all(re.fullmatch(r":?-+:?", c) for c in cells):
                rows.append(cells)
        elif head is not None:
            out.append((head, rows))
            head, rows = None, []
    return out


def load(path=None):
    """→ {"terms": {名詞: {aliases, level, plain, isnt}}, "rewrite": {內部講法: 改寫成}}"""
    path = Path(path or FILE)
    terms, rewrite = {}, {}
    for head, rows in _tables(path.read_text(encoding="utf-8")):
        if head[:1] == ["名詞"]:
            if head != ["名詞", "別稱", "對客戶", "公版解釋", "不是什麼"]:
                raise ValueError(f"{path.name} 的名詞表欄位要是：名詞｜別稱｜對客戶｜公版解釋｜不是什麼")
            for r in rows:
                name, alias, level, plain, isnt = (r + [""] * 5)[:5]
                if level not in (EXPLAIN, PLAIN):
                    raise ValueError(f"名詞「{name}」的「對客戶」只能是 {EXPLAIN}／{PLAIN}")
                if not plain:
                    raise ValueError(f"名詞「{name}」沒有公版解釋")
                if name in terms:
                    raise ValueError(f"名詞重複：{name}")
                terms[name] = dict(aliases=[a for a in re.split(r"[、,，]", alias) if a.strip()], level=level,
                                   plain=plain, isnt=isnt)
        elif head[:1] == ["不要寫"]:
            for r in rows:
                rewrite[r[0]] = r[1] if len(r) > 1 else ""
    if not terms:
        raise ValueError(f"{path} 裡找不到名詞表")
    return {"terms": terms, "rewrite": rewrite}


def _find(word, text):
    """詞第一次出現的位置，沒有＝-1。英文詞要整個字相符（FDE 不會對到 FDEX）；中文詞看有沒有出現。"""
    if re.fullmatch(r"[A-Za-z][A-Za-z0-9 \-]*", word):
        m = re.search(r"(?<![A-Za-z0-9])" + re.escape(word) + r"(?![A-Za-z0-9])", text, re.I)
        return m.start() if m else -1
    return text.find(word)


def _has(word, text):
    return _find(word, text) >= 0


def used(text, glossary=None, level=EXPLAIN):
    """文字裡出現了哪些名詞（含別稱）；level=None 不分等級。照第一次出現的位置排。"""
    g = glossary or load()
    hits = []
    for name, t in g["terms"].items():
        if level and t["level"] != level:
            continue
        pos = [i for i in (_find(w, text) for w in [name] + t["aliases"]) if i >= 0]
        if pos:
            hits.append((min(pos), name))
    return [n for _, n in sorted(hits)]


def internal(text, glossary=None):
    """文字裡的內部講法 → [(詞, 改寫成)]。「」裡的字不算（照畫面或客戶原話抄的）。"""
    g = glossary or load()
    bare = _QUOTE.sub("", text)
    return [(w, to) for w, to in g["rewrite"].items() if _has(w, bare)]


def define(name, glossary=None):
    """名詞或別稱 → (正式名詞, 公版解釋, 不是什麼)；找不到丟 KeyError。"""
    g = glossary or load()
    for n, t in g["terms"].items():
        if name == n or name in t["aliases"]:
            return n, t["plain"], t["isnt"]
    raise KeyError(f"公版名詞表沒有「{name}」：先加進 references/glossary.md（有：{'、'.join(g['terms'])}）")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    g = load()
    if argv[:1] == ["--scan"]:
        text = Path(argv[1]).read_text(encoding="utf-8")
        print("要解釋的詞：", "、".join(used(text, g)) or "（沒有）")
        for w, to in internal(text, g):
            print(f"內部講法「{w}」→ 改寫成「{to}」")
        return 0
    if not argv:
        for n, t in g["terms"].items():
            print(f"{n}（{t['level']}）：{t['plain']}" + (f"　{t['isnt']}" if t["isnt"] else ""))
        return 0
    for a in argv:
        n, plain, isnt = define(a, g)
        print(f"{n}：{plain}" + (f"\n　{isnt}" if isnt else ""))
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    sys.exit(main())
