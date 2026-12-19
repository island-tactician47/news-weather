"""② ニュース天気：ジャンルごとの「にぎやかさ」と話題の言葉を計算する。

にぎやかさ ＝（直近24時間の見出し数 ＋ 🔥の数×HOT_WEIGHT）÷（ふだんの1日あたりの同じ値）
ふだん ＝ 取得を始めてから直近24時間より前までの、1日あたりの平均（最大 KEEP_DAYS 日）。
貯まった日数が MIN_DAYS_FOR_WEATHER 未満の間は「観測中」と表示する。

取得元が落ちているジャンルは、見出しが入らず数が減って「静か」に見えてしまうので、天気ではなく「取得できず」と出す
（data/feed_status.json の、直近の取得の成否を見る。決め方は docs/仕様書.md の「取得に失敗したとき」）。

出力: web/data/weather.js（隠しジャンルは web/data/xw.js）
"""
import json
import math
import re
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from config import GENRES, HOT_WEIGHT, KEEP_DAYS, MIN_DAYS_FOR_WEATHER, WEATHER
import data_version

BASE = Path(__file__).resolve().parent
JST = timezone(timedelta(hours=9))

# 話題の言葉から外す語（どの日にも出る言葉・検索語そのもの）
STOP = set("""
the and for with from that this into over after about amid says said will new more than its are was were has have
not but you your how why what who when where which their they them his her our out off can could would should may
inc ltd co corp news report reports update live week year years day today first just also one two three per via
株価 日経平均 為替 日銀 金利 化学 化学品 化学メーカー 素材 研究 新素材 触媒 化合物 生成 人工知能 首相 政府
発表 開始 提供 公開 予定 可能 対応 発売 実施 記者 会見 年度 今年 来年 昨年 日本 世界 東京 速報 ニュース 解説
""".split())
EN_WORD = re.compile(r"[A-Za-z][A-Za-z0-9\-]{2,}")
KATAKANA = re.compile(r"[ァ-ヴー]{3,}")
KANJI = re.compile(r"[一-龥々]{2,6}")


def words_of(title):
    ws = set()
    for w in EN_WORD.findall(title):
        lw = w.lower()
        if lw in STOP:
            continue
        ws.add(w if w[0].isupper() else lw)  # 固有名詞らしいものは大文字のまま
    for pat in (KATAKANA, KANJI):
        for w in pat.findall(title):
            if w not in STOP and not set(w) <= {"ー"}:
                ws.add(w)
    return ws


def load_feed_status():
    """ジャンルごとの取得元の成否（fetch_news.py が書く data/feed_status.json）。ファイルがない・壊れているときは空（＝不明。失敗とは扱わない）。"""
    try:
        rows = json.loads((BASE / "data" / "feed_status.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    by = {}
    for r in rows if isinstance(rows, list) else []:
        if isinstance(r, dict) and isinstance(r.get("genre"), str):
            by.setdefault(r["genre"], []).append(r)
    return by


def fetch_failure(feeds):
    """直近の取得で失敗した取得元があれば {"n": 失敗数, "total": 取得元の数, "last_ok": 最後に取得できた時刻（なければ None）}、なければ None。"""
    failed = [f for f in feeds if f.get("ok") is False]
    if not failed:
        return None
    oks = [f["last_ok"] for f in feeds if isinstance(f.get("last_ok"), (int, float)) and not isinstance(f.get("last_ok"), bool) and math.isfinite(f["last_ok"])]
    return {"n": len(failed), "total": len(feeds), "last_ok": int(max(oks)) if oks else None}


QUIET_LIMIT = WEATHER[1][0]   # これ未満は「静か」「やや静か」


def pick_weather(score):
    for limit, icon, label in WEATHER:
        if score < limit:
            return icon, label
    return WEATHER[-1][1], WEATHER[-1][2]


def main():
    items = json.loads((BASE / "data" / "items.json").read_text(encoding="utf-8"))
    meta = json.loads((BASE / "data" / "meta.json").read_text(encoding="utf-8"))
    now = int(time.time())
    day_ago = now - 86400
    first_all = meta.get("first_fetch", now)

    today = datetime.fromtimestamp(now, JST).date()
    feed_status = load_feed_status()
    out = {}
    for g in GENRES:
        gi = [it for it in items if it["g"] == g["id"]]
        # 「ふだん」の期間：そのジャンルの取得開始（最大 KEEP_DAYS 日前）から24時間前まで
        start = max(now - KEEP_DAYS * 86400, meta.get("genre_first", {}).get(g["id"], first_all))
        base_days = max(0.0, (day_ago - start) / 86400)
        recent = [it for it in gi if it["ts"] >= day_ago]
        base = [it for it in gi if start <= it["ts"] < day_ago]
        n24, hot24 = len(recent), sum(it["hot"] for it in recent)

        observing = base_days < MIN_DAYS_FOR_WEATHER
        if base_days > 0:
            avg_n, avg_hot = len(base) / base_days, sum(it["hot"] for it in base) / base_days
        else:
            avg_n = avg_hot = 0.0
        denom = max(1.0, avg_n + HOT_WEIGHT * avg_hot)
        score = (n24 + HOT_WEIGHT * hot24) / denom if not observing else 1.0
        icon, label = pick_weather(score) if not observing else ("🔭", "観測中")
        # 取得元が落ちていると見出しが入らず、数が減って「静か」に見える。落ちているときは天気を出さない（一部だけ落ちていて、
        # 静かな側の天気になるときも出さない。「いつも通り」以上は少なく数えた下限でも成り立つので、そのまま出して注意書きを付ける）
        fail = fetch_failure(feed_status.get(g["id"], []))
        if fail and fail["n"] >= fail["total"]:
            icon, label = "⚠️", "取得できず"
        elif fail and not observing and score < QUIET_LIMIT:
            icon, label = "⚠️", "一部取得できず"

        # 日ごとの見出し数（直近 KEEP_DAYS 日、日本時間）
        daily = Counter(datetime.fromtimestamp(it["ts"], JST).date() for it in gi)
        days = [today - timedelta(days=i) for i in range(KEEP_DAYS - 1, -1, -1)]

        # 話題の言葉：直近24時間で2本以上の見出しに出た言葉
        wc = Counter()
        for it in recent:
            wc.update(words_of(it["t"]))
        words = [[w, c] for w, c in wc.most_common(30) if c >= 2][:8]

        out[g["id"]] = {
            "icon": icon, "label": label, "score": round(score, 2), "observing": observing,
            "n24": n24, "hot24": hot24, "avg": round(avg_n, 1), "base_days": round(base_days, 1),
            "daily": [{"d": f"{d.month}/{d.day}", "n": daily.get(d, 0)} for d in days],
            "words": words,
        }
        if fail:
            out[g["id"]]["fail"] = fail
        print(f"  {g['name']:<8} {icon} {label}（24時間 {n24}件・🔥{hot24}、ふだん {avg_n:.1f}件/日、指数 {score:.2f}）"
              + (f" ⚠取得元 {fail['n']}/{fail['total']} が失敗" if fail else ""))

    hidden = {g["id"] for g in GENRES if g.get("hidden")}
    for name, var, keep in (("weather.js", "WEATHER", False), ("xw.js", "WEATHER_X", True)):
        part = {k: v for k, v in out.items() if (k in hidden) == keep}
        (BASE / "web" / "data" / name).write_text(
            f"window.{var} = " + json.dumps({"updated": now, "genres": part}, ensure_ascii=False) + ";\n", encoding="utf-8")
    data_version.bump()  # ページに「データが変わった」と知らせる
    print("weather.js を書き出しました")


if __name__ == "__main__":
    main()
