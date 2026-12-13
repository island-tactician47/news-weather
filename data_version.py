"""データの版番号（web/data/version.js）を書き出す。

ページは毎回この小さなファイルだけを読み直し、その版番号を付けて news.js などを読む。
データが変わらない間はブラウザのキャッシュが使えるので、約700KBの読み直しが減る。
fetch_news.py と weather.py の最後に呼ぶ（どちらか片方だけ実行しても版が上がる）。
"""
import time
from pathlib import Path

VERSION_JS = Path(__file__).resolve().parent / "web" / "data" / "version.js"


def bump():
    VERSION_JS.write_text(f'window.DATA_VERSION = "{int(time.time() * 1000)}";\n', encoding="utf-8")
