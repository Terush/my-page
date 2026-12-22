#!/usr/bin/env python3
"""一行の文を、今日の日付つきで memo.md の末尾に足す道具。

足した後、index.html の「さいきんの覚え書き」も、memo.md の
新しい方から3行で書きかえる。memo.md が本体。

使い方:
    python3 tools/memo.py 今日やったこと      (Windows は python tools\\memo.py ...)
"""

import datetime
import html
import pathlib
import re
import sys

# memo.md と index.html は、この道具の1つ上の階（この場所の入口）に置く。
HERE = pathlib.Path(__file__).resolve().parent.parent
MEMO = HERE / "memo.md"
PAGE = HERE / "index.html"

# index.html の中の、書きかえてよい場所の目印。
MARK = "<!-- ここから下の <li> は memo.md の最後の3行を書き写した物。memo.md が本体。 -->"

# memo.md の一行の形: 「- 2026-12-22 本文」
LINE = re.compile(r"^-\s*(\d{4}-\d{2}-\d{2})\s+(.*)$")


def add_memo(text: str) -> str:
    """memo.md の末尾に一行足して、足した行を返す。"""
    # 改行が混ざっても、1行にそろえる。
    text = " ".join(text.split())
    today = datetime.date.today().isoformat()
    line = f"- {today} {text}\n"

    # 前の中身が改行で終わっていなければ、先に改行を足す。
    head = ""
    if MEMO.exists() and MEMO.stat().st_size > 0:
        with MEMO.open("rb") as f:
            f.seek(-1, 2)
            if f.read(1) != b"\n":
                head = "\n"

    with MEMO.open("a", encoding="utf-8") as f:
        f.write(head + line)

    return line.rstrip()


def last_three() -> list:
    """memo.md の新しい方から3行を、(日付, 本文) の形で返す。"""
    lines = [l.strip() for l in MEMO.read_text(encoding="utf-8").splitlines()]
    lines = [l for l in lines if l]

    items = []
    for line in reversed(lines):
        m = LINE.match(line)
        if m:
            items.append((m.group(1), m.group(2)))
        else:
            # 形が違う行は、日付なしでそのまま出す。
            items.append(("", line.lstrip("- ").strip()))
        if len(items) == 3:
            break
    return items


def build_list(items: list) -> str:
    """<ul> ... </ul> の文字を組み立てる。字下げは index.html に合わせる。"""
    out = ["    <ul>"]
    for date, text in items:
        out.append("      <li>")
        if date:
            out.append(f'        <span class="memo-date">{html.escape(date)}</span>')
        out.append(f"        {html.escape(text)}")
        out.append("      </li>")
    out.append("    </ul>")
    return "\n".join(out)


def update_page() -> bool:
    """index.html の覚え書きの所を書きかえる。書きかえたら True。"""
    if not PAGE.exists():
        print(f"見つからない: {PAGE.name} は書きかえなかった", file=sys.stderr)
        return False

    source = PAGE.read_text(encoding="utf-8")
    if MARK not in source:
        print(f"目印が無い: {PAGE.name} は書きかえなかった", file=sys.stderr)
        return False

    before, after = source.split(MARK, 1)

    # 目印のすぐ後ろの <ul> ... </ul> だけを入れかえる。
    m = re.search(r"<ul>.*?</ul>", after, re.DOTALL)
    if not m:
        print(f"<ul> が無い: {PAGE.name} は書きかえなかった", file=sys.stderr)
        return False

    new_list = build_list(last_three()).lstrip()
    after = after[: m.start()] + new_list + after[m.end() :]
    PAGE.write_text(before + MARK + after, encoding="utf-8")
    return True


def main() -> int:
    text = " ".join(sys.argv[1:]).strip()
    if not text:
        print("使い方: python3 tools/memo.py 書きたい一行", file=sys.stderr)
        return 1

    line = add_memo(text)
    print(f"書いた: {line}  ->  {MEMO.name}")

    if update_page():
        print(f"書きかえた: {PAGE.name} の「さいきんの覚え書き」")
    return 0


if __name__ == "__main__":
    sys.exit(main())
