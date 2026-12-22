#!/usr/bin/env python3
"""ルーティーンを1回ぶん記録して、index.html のボードを書きかえる道具。

使い方:
    python3 tools/routine.py 英語 30     英語を30分やった
    python3 tools/routine.py gym         Gym に行った
    python3 tools/routine.py note        note に投稿した
    python3 tools/routine.py 取り消し     さいごの1件を取り消す
    python3 tools/routine.py 今           今の数字を見るだけ（記録しない）

Windows は python tools\\routine.py ... と書く。
記録は routine.json に置く。index.html の目印の間だけを書きかえる。
"""

import datetime
import html
import json
import pathlib
import sys

# routine.json と index.html は、この道具の1つ上の階（この場所の入口）に置く。
HERE = pathlib.Path(__file__).resolve().parent.parent
DATA = HERE / "routine.json"
PAGE = HERE / "index.html"

# index.html の中の、書きかえてよい場所の目印。この間だけを入れかえる。
START = "<!-- routine:start この3つの数字は tools/routine.py が書きかえる。手で直さない。 -->"
END = "<!-- routine:end -->"

# 言い方がぶれても受け取れるようにする。
NAMES = {
    "英語": "english", "english": "english", "eng": "english", "えいご": "english",
    "gym": "gym", "ジム": "gym", "じむ": "gym",
    "note": "note", "ノート": "note", "のーと": "note",
}

EMPTY = {"english": [], "gym": [], "note": []}


# ---- 記録の読み書き ----

def load() -> dict:
    """routine.json を読む。無ければ空の形を返す。"""
    if not DATA.exists():
        return {k: [] for k in EMPTY}
    try:
        data = json.loads(DATA.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        print(f"読めない: {DATA.name} の形が壊れている。手で直してから、もう一度。", file=sys.stderr)
        raise SystemExit(1)
    for key in EMPTY:
        data.setdefault(key, [])
    return data


def save(data: dict) -> None:
    DATA.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


# ---- 数え方 ----

def week_start(today: datetime.date) -> datetime.date:
    """今週のはじめ（月曜）の日付。"""
    return today - datetime.timedelta(days=today.weekday())


def this_week(records: list, today: datetime.date) -> list:
    start = week_start(today)
    return [r for r in records if start.isoformat() <= r.get("date", "") <= today.isoformat()]


def streak(records: list, today: datetime.date) -> int:
    """今日か昨日から、何日続いているか。間が空いたら 0 から数え直し。"""
    days = {r.get("date", "") for r in records}
    day = today
    if day.isoformat() not in days:
        # 今日まだでも、昨日やっていれば続いている。
        day = today - datetime.timedelta(days=1)
        if day.isoformat() not in days:
            return 0
    count = 0
    while day.isoformat() in days:
        count += 1
        day -= datetime.timedelta(days=1)
    return count


def minutes_text(total: int) -> str:
    """分を「2時間30分」の形にする。"""
    if total < 60:
        return f"{total}分"
    hours, rest = divmod(total, 60)
    return f"{hours}時間{rest}分" if rest else f"{hours}時間"


def figures(data: dict, today: datetime.date) -> list:
    """ボードに出す3つの数字を作る。"""
    eng_week = sum(int(r.get("minutes", 0)) for r in this_week(data["english"], today))
    eng_all = sum(int(r.get("minutes", 0)) for r in data["english"])

    gym_week = len(this_week(data["gym"], today))
    gym_all = len(data["gym"])

    note_streak = streak(data["note"], today)
    note_last = max((r.get("date", "") for r in data["note"]), default="")

    return [
        ("英語（今週）", f"{eng_week:,}", "分", f"ぜんぶで {minutes_text(eng_all)}"),
        ("Gym（今週）", f"{gym_week:,}", "回", f"ぜんぶで {gym_all:,}回"),
        ("note 連続", f"{note_streak:,}", "日", f"さいごは {note_last}" if note_last else "まだ無し"),
    ]


# ---- index.html の書きかえ ----

def build_board(items: list) -> str:
    out = ['  <section class="board" aria-label="ルーティーン">']
    for label, num, unit, sub in items:
        out.append('    <div class="tile">')
        out.append(f'      <span class="tile-label">{html.escape(label)}</span>')
        out.append(
            f'      <strong class="tile-num">{html.escape(num)}'
            f'<span class="tile-unit">{html.escape(unit)}</span></strong>'
        )
        out.append(f'      <span class="tile-sub">{html.escape(sub)}</span>')
        out.append("    </div>")
    out.append("  </section>")
    return "\n".join(out)


def update_page(data: dict, today: datetime.date) -> bool:
    """index.html の目印の間を書きかえる。書きかえたら True。"""
    if not PAGE.exists():
        print(f"見つからない: {PAGE.name} は書きかえなかった", file=sys.stderr)
        return False

    source = PAGE.read_text(encoding="utf-8")
    if START not in source or END not in source:
        print(f"目印が無い: {PAGE.name} は書きかえなかった", file=sys.stderr)
        return False

    before, rest = source.split(START, 1)
    _, after = rest.split(END, 1)
    board = build_board(figures(data, today))
    PAGE.write_text(before + START + "\n" + board + "\n  " + END + after, encoding="utf-8")
    return True


# ---- 入口 ----

def show(items: list) -> None:
    for label, num, unit, sub in items:
        print(f"  {label}: {num}{unit}（{sub}）")


def main() -> int:
    args = [a for a in sys.argv[1:] if a.strip()]
    today = datetime.date.today()
    data = load()

    if not args:
        print(
            "使い方:\n"
            "  python3 tools/routine.py 英語 30   英語を30分\n"
            "  python3 tools/routine.py gym       Gym に行った\n"
            "  python3 tools/routine.py note      note に投稿した\n"
            "  python3 tools/routine.py 今         数字を見るだけ\n"
            "  python3 tools/routine.py 取り消し   さいごの1件を取り消す",
            file=sys.stderr,
        )
        return 1

    word = args[0]

    # 見るだけ。記録も書きかえもしない。
    if word in ("今", "いま", "show", "status"):
        print("今の数字:")
        show(figures(data, today))
        return 0

    # さいごの1件を取り消す。
    if word in ("取り消し", "取消", "undo"):
        latest = None
        for key in EMPTY:
            for i, r in enumerate(data[key]):
                if latest is None or r.get("at", "") >= latest[2]:
                    latest = (key, i, r.get("at", ""))
        if latest is None:
            print("取り消す記録が無い", file=sys.stderr)
            return 1
        key, i, _ = latest
        gone = data[key].pop(i)
        save(data)
        print(f"取り消した: {key} {gone.get('date', '')}")
        if update_page(data, today):
            print(f"書きかえた: {PAGE.name} のボード")
        return 0

    key = NAMES.get(word.lower())
    if key is None:
        print(f"分からない言葉: {word}（英語 / gym / note のどれか）", file=sys.stderr)
        return 1

    # 「at」は細かい時刻まで入れる。取り消しの時、どれが最後かを見るため。
    record = {
        "date": today.isoformat(),
        "at": datetime.datetime.now().isoformat(),
    }

    if key == "english":
        if len(args) < 2:
            print("使い方: python3 tools/routine.py 英語 30（分の数が要る）", file=sys.stderr)
            return 1
        try:
            minutes = int(args[1])
        except ValueError:
            print(f"分の数が数字でない: {args[1]}", file=sys.stderr)
            return 1
        if minutes <= 0:
            print("分の数は1以上で", file=sys.stderr)
            return 1
        record["minutes"] = minutes
        said = f"英語 {minutes}分"
    else:
        said = "Gym 1回" if key == "gym" else "note 1回"

    data[key].append(record)
    save(data)
    print(f"書いた: {today.isoformat()} {said}  ->  {DATA.name}")

    if update_page(data, today):
        print(f"書きかえた: {PAGE.name} のボード")
        show(figures(data, today))
    return 0


if __name__ == "__main__":
    sys.exit(main())
