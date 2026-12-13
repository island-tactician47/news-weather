# ニュース天気

目玉ニュース（全ジャンル）・金融・化学・AI の4ジャンルのニュース見出しを3時間おきに集めて、スマホで読むアプリ。
ジャンルごとに「今日はどれだけにぎやかか」を天気で表示する（ボラ予報の姉妹アプリ）。

- サーバー代なし：GitHub Actions が3時間おきに見出しを集め、GitHub Pages で公開する
- 本文は保存しない：見出し・出典・時刻・リンクだけ。記事は元サイトで読む
- 追加ライブラリ不要：Python標準だけで動く

## ページ

| ページ | 内容 |
|---|---|
| 天気（home.html） | ジャンルごとの天気、7日間の見出し数、話題の言葉、最新の見出し |
| ジャンル別（genre.html） | ジャンルのタブ＋絞り込み（日本語／英語／🔥だけ／NEWだけ）、日付ごとの一覧 |
| 検索（search.html） | 全ジャンルの直近7日から言葉で探す（スペース区切りで「すべて含む」） |
| 保存（saved.html） | ☆を押した見出し。このスマホのブラウザ内に保存され、7日たっても消えない |
| 取得状況（status.html） | 取得元ごとの成否。急に見出しが減ったときの確認用 |

NEW は、前回アプリを開いた後に入った見出しに付く。🔥は急落・速報・事故など大きな動きを表す言葉が入った見出し。

## ファイル

| ファイル | 役割 |
|---|---|
| config.py | ジャンル・取得元（RSS）・🔥の言葉・天気のしきい値。**取得元の追加はここだけ** |
| fetch_news.py | ① ニュース取得 → data/items.json、web/data/news.js・status.js |
| weather.py | ② 天気と話題の言葉 → web/data/weather.js |
| data_version.py | データの版番号 → web/data/version.js（①②の最後に更新。ページはこれを見て、データが変わったときだけ news.js などを読み直す） |
| launcher.py / launch.bat | PCで手動実行・ページを開くランチャー |
| web/ | 表示ページ（ページごとに html・js を分けている。共通部品は common.js・common.css） |
| workflow/update.yml | GitHub Actions の設定（リポジトリでは .github/workflows/update.yml に置く） |
| docs/仕様書.md | 天気の決め方など |

## PCで試す

launch.bat をダブルクリック →「まとめて ①→②」（ネット接続が必要）。終わると天気ページが開く。

## 公開（ボラ予報と同じ手順）

1. GitHubで空の公開リポジトリを作る（例：news-tenki）
2. このフォルダの中身を入れる（workflow/update.yml は .github/workflows/update.yml に置く）
3. リポジトリの Settings → Pages → Source を「GitHub Actions」にする
4. Actions タブ →「ニュース更新」→ Run workflow で初回実行
5. https://（ユーザー名）.github.io/news-tenki/ をスマホで開き、ホーム画面に追加

以後は3時間おきに自動更新（GitHubの混雑で数十分遅れることがある）。取得を始めて3日間は天気が「🔭観測中」。

## 取得元を足す・変える

config.py の各ジャンルの `feeds` に1行足す。

```python
{"name": "表示名", "lang": "ja", "url": "https://…/rss.xml"},
{"name": "Googleニュース（例）", "lang": "ja", "url": gnews("半導体 OR 素材")},
```

読めなくなった取得元は「取得状況」ページに❌で出る（他の取得元は影響を受けない）。
