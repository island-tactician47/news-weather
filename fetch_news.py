"""① ニュース取得：各取得元のRSSを読み、見出しを貯めてページ用データを作る。

出力
  data/items.json        … 貯めている見出し（直近 KEEP_DAYS 日分）
  data/meta.json         … 初回取得日など
  web/data/news.js       … ページ用の見出しデータ
  web/data/status.js     … 取得元ごとの成否（状況ページ用）
  web/data/x.js          … 隠しジャンル（hidden: True）の見出しと成否

本文は保存しない（見出し・出典・時刻・リンクだけ）。記事は元サイトで読む。
追加ライブラリ不要（Python標準のみ）。
"""
import hashlib
import json
import re
import time
import urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from xml.etree import ElementTree as ET

from config import GENRES, KEEP_DAYS, MAX_PER_FEED, MAX_PER_GENRE, TIMEOUT, USER_AGENT, WEB_PER_GENRE
import data_version

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
WEB_DATA = BASE / "web" / "data"
ATOM = "{http://www.w3.org/2005/Atom}"


def load_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def write_js(path, var, obj):
    path.write_text(f"window.{var} = " + json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + ";\n",
                    encoding="utf-8")


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/rss+xml, application/xml, */*"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.read()


def parse_date(text, now):
    if not text:
        return now
    text = text.strip()
    try:
        d = parsedate_to_datetime(text)          # RSS（RFC 822）
    except (TypeError, ValueError, IndexError):
        try:
            d = datetime.fromisoformat(text.replace("Z", "+00:00"))  # Atom（ISO 8601）
        except ValueError:
            return now
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    ts = int(d.timestamp())
    return min(ts, now)  # 未来の日付は今に丸める


def clean(text):
    text = re.sub(r"<[^>]+>", "", text or "")
    return re.sub(r"\s+", " ", text).strip()


def parse_feed(raw, feed, now):
    """RSS 2.0 と Atom の両方を読む。[(title, link, ts, source)]"""
    root = ET.fromstring(raw)
    out = []
    for it in root.iter("item"):                       # RSS
        title = clean(it.findtext("title"))
        link = (it.findtext("link") or "").strip()
        ts = parse_date(it.findtext("pubDate") or it.findtext("{http://purl.org/dc/elements/1.1/}date"), now)
        src = clean(it.findtext("source")) or feed["name"]
        out.append((title, link, ts, src))
    for it in root.iter(ATOM + "entry"):               # Atom
        title = clean(it.findtext(ATOM + "title"))
        link_el = it.find(ATOM + "link[@rel='alternate']")
        if link_el is None:  # Elementは子が無いと偽になるので or は使わない
            link_el = it.find(ATOM + "link")
        link = link_el.get("href", "") if link_el is not None else ""
        ts = parse_date(it.findtext(ATOM + "published") or it.findtext(ATOM + "updated"), now)
        out.append((title, link, ts, feed["name"]))
    return [o for o in out if o[0] and o[1].startswith("http")][:MAX_PER_FEED]


def split_source(title, src, feed):
    """Googleニュースの見出しは末尾に「 - 出典」が付くので分ける。"""
    if "news.google.com" in feed["url"]:
        m = re.match(r"^(.*)\s+-\s+([^-]{1,40})$", title)
        if m:
            return m.group(1).strip(), m.group(2).strip()
    return title, src


def norm_key(title):
    """重複判定用：記号と空白を消して小文字化、先頭40文字。"""
    return re.sub(r"[\W_]+", "", title.lower())[:40]


def is_hot(title, words):
    low = title.lower()
    return any(w.lower() in low for w in words)


def main():
    DATA.mkdir(exist_ok=True)
    WEB_DATA.mkdir(parents=True, exist_ok=True)
    now = int(time.time())
    cutoff = now - KEEP_DAYS * 86400

    items = load_json(DATA / "items.json", [])
    meta = load_json(DATA / "meta.json", {})
    meta.setdefault("first_fetch", now)
    # ジャンルごとの取得開始時刻（あとから足したジャンルの天気が、取得前の期間で薄まらないように）
    # すでに見出しがあるジャンルは全体の取得開始時刻、新しく足したジャンルは今
    have = {it["g"] for it in items}
    for g in GENRES:
        meta.setdefault("genre_first", {}).setdefault(g["id"], meta["first_fetch"] if g["id"] in have else now)
    old_status = {s["url"]: s for s in load_json(DATA / "feed_status.json", [])}

    seen_ids = {it["id"] for it in items}
    seen_keys = {(it["g"], norm_key(it["t"])) for it in items}
    status, added_total = [], 0

    for g in GENRES:
        for feed in g["feeds"]:
            st = {"genre": g["id"], "name": feed["name"], "url": feed["url"], "lang": feed["lang"],
                  "checked": now, "last_ok": old_status.get(feed["url"], {}).get("last_ok")}
            try:
                entries = parse_feed(fetch(feed["url"]), feed, now)
                added = 0
                for title, link, ts, src in entries:
                    title, src = split_source(title, src, feed)
                    iid = hashlib.md5(link.encode()).hexdigest()[:12]
                    key = (g["id"], norm_key(title))
                    if iid in seen_ids or key in seen_keys or ts < cutoff:
                        continue
                    items.append({"id": iid, "g": g["id"], "t": title, "src": src, "url": link,
                                  "ts": ts, "seen": now, "lang": feed["lang"],
                                  "hot": is_hot(title, g["hot"])})
                    seen_ids.add(iid)
                    seen_keys.add(key)
                    added += 1
                st.update(ok=True, got=len(entries), added=added, last_ok=now, error="")
                added_total += added
                print(f"  ✓ {g['name']:<8} {feed['name']}: {len(entries)}件取得 / 新着 {added}件")
            except Exception as e:  # 1つの取得元が落ちても他は続ける
                st.update(ok=False, got=0, added=0, error=f"{type(e).__name__}: {e}"[:200])
                print(f"  ✗ {g['name']:<8} {feed['name']}: {st['error']}")
            status.append(st)

    # 古いものを捨て、ジャンルごとの上限をかける
    items = [it for it in items if it["ts"] >= cutoff]
    items.sort(key=lambda it: it["ts"], reverse=True)
    kept, per = [], {}
    for it in items:
        per[it["g"]] = per.get(it["g"], 0) + 1
        if per[it["g"]] <= MAX_PER_GENRE:
            kept.append(it)

    meta["last_fetch"] = now
    (DATA / "items.json").write_text(json.dumps(kept, ensure_ascii=False, indent=0), encoding="utf-8")
    (DATA / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    (DATA / "feed_status.json").write_text(json.dumps(status, ensure_ascii=False, indent=1), encoding="utf-8")

    hidden = {g["id"] for g in GENRES if g.get("hidden")}
    web, per = [], {}
    for it in kept:  # kept は新しい順
        per[it["g"]] = per.get(it["g"], 0) + 1
        if per[it["g"]] <= WEB_PER_GENRE:
            web.append({k: it[k] for k in ("id", "g", "t", "src", "url", "ts", "seen", "lang", "hot")})

    def genre_list(want_hidden):
        return [{k: g[k] for k in ("id", "name", "emoji", "color")} for g in GENRES if bool(g.get("hidden")) == want_hidden]

    write_js(WEB_DATA / "news.js", "NEWS", {"updated": now, "genres": genre_list(False),
             "items": [it for it in web if it["g"] not in hidden]})
    write_js(WEB_DATA / "status.js", "FEED_STATUS", {"updated": now,
             "feeds": [st for st in status if st["genre"] not in hidden]})
    # 隠しジャンル（タイトルを5回タップしたときだけページが読み込む）
    write_js(WEB_DATA / "x.js", "NEWS_X", {"genres": genre_list(True),
             "items": [it for it in web if it["g"] in hidden],
             "feeds": [st for st in status if st["genre"] in hidden]})
    data_version.bump()  # ページに「データが変わった」と知らせる

    ok = sum(s["ok"] for s in status)
    print(f"\n取得元 {ok}/{len(status)} 成功、新着 {added_total}件、保存 {len(kept)}件")
    if ok == 0:
        raise SystemExit("すべての取得元で失敗しました（ネット接続を確認してください）")


if __name__ == "__main__":
    main()
