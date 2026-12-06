"""設定：ジャンル・ニュースの取得元（RSS）・荒れ判定のキーワード。

取得元を増やしたいときは、各ジャンルの feeds に {"name", "url", "lang"} を足すだけでOK。
Googleニュースの検索RSSは gnews("検索語") で作れる（語の間に OR を入れると「どれか」）。
"""
from urllib.parse import quote


def gnews(query, lang="ja"):
    """Googleニュースの検索結果RSSのURL。when:2d で直近2日に絞る。"""
    q = quote(f"{query} when:2d")
    if lang == "ja":
        return f"https://news.google.com/rss/search?q={q}&hl=ja&gl=JP&ceid=JP:ja"
    return f"https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en"


GENRES = [
    {
        "id": "top", "name": "目玉ニュース", "emoji": "📌", "color": "#c0392b",
        "feeds": [
            {"name": "NHK 主要ニュース", "lang": "ja", "url": "https://www3.nhk.or.jp/rss/news/cat0.xml"},
            {"name": "Yahoo!ニュース 主要", "lang": "ja", "url": "https://news.yahoo.co.jp/rss/topics/top-picks.xml"},
            {"name": "Googleニュース トップ", "lang": "ja", "url": "https://news.google.com/rss?hl=ja&gl=JP&ceid=JP:ja"},
            {"name": "Google News Top (US)", "lang": "en", "url": "https://news.google.com/rss?hl=en-US&gl=US&ceid=US:en"},
        ],
        "hot": ["速報", "地震", "津波", "噴火", "台風", "大雨", "死亡", "辞任", "解散", "緊急", "テロ", "攻撃",
                "breaking", "earthquake", "killed", "resigns", "attack"],
    },
    {
        "id": "fin", "name": "金融", "emoji": "💹", "color": "#1f6fb2",
        "feeds": [
            {"name": "Googleニュース（株・為替）", "lang": "ja",
             "url": gnews("株価 OR 日経平均 OR 為替 OR 日銀 OR 金利")},
            {"name": "NHK 経済", "lang": "ja", "url": "https://www3.nhk.or.jp/rss/news/cat5.xml"},
            {"name": "Google News (markets)", "lang": "en",
             "url": gnews("stock market OR Federal Reserve OR treasury yields", "en")},
        ],
        # 見出しにこれらが入ると🔥（荒れ判定で重く数える）
        "hot": ["急落", "暴落", "急騰", "乱高下", "ショック", "危機", "破綻", "緊急", "利上げ", "利下げ",
                "介入", "最安値", "最高値", "crash", "plunge", "surge", "turmoil", "recession", "selloff"],
    },
    {
        "id": "chem", "name": "化学", "emoji": "⚗️", "color": "#2f8f5b",
        "feeds": [
            {"name": "Googleニュース（化学業界）", "lang": "ja",
             "url": gnews("化学メーカー OR 化学品 OR 石油化学 OR 素材メーカー")},
            {"name": "Googleニュース（化学の研究）", "lang": "ja",
             "url": gnews("化学 研究 OR 新素材 OR 触媒 OR 化合物")},
            {"name": "phys.org Chemistry", "lang": "en", "url": "https://phys.org/rss-feed/chemistry-news/"},
            {"name": "ScienceDaily Chemistry", "lang": "en",
             "url": "https://www.sciencedaily.com/rss/matter_energy/chemistry.xml"},
        ],
        "hot": ["爆発", "火災", "事故", "漏洩", "流出", "リコール", "買収", "統合", "撤退", "値上げ",
                "explosion", "leak", "spill", "acquisition", "merger", "breakthrough"],
    },
    {
        "id": "ai", "name": "AI", "emoji": "🤖", "color": "#7a4fc9",
        "feeds": [
            {"name": "ITmedia AI+", "lang": "ja", "url": "https://rss.itmedia.co.jp/rss/2.0/aiplus.xml"},
            {"name": "Googleニュース（生成AI）", "lang": "ja", "url": gnews("生成AI OR 人工知能 OR LLM")},
            {"name": "TechCrunch AI", "lang": "en",
             "url": "https://techcrunch.com/category/artificial-intelligence/feed/"},
            {"name": "Google News (AI)", "lang": "en", "url": gnews("artificial intelligence OR generative AI", "en")},
        ],
        "hot": ["新モデル", "発表", "公開", "規制", "訴訟", "買収", "障害", "流出",
                "launch", "release", "lawsuit", "regulation", "acquire", "outage"],
    },
    # hidden: True のジャンルは、ふだんの画面に出さない（タイトルを5回タップで表示／非表示）
    {
        "id": "gay", "name": "ゲイ・LGBTQ", "emoji": "🏳️‍🌈", "color": "#d2563c", "hidden": True,
        "feeds": [
            {"name": "Googleニュース（LGBTQ）", "lang": "ja", "url": gnews("LGBTQ OR 同性婚 OR ゲイ OR 性的少数者")},
            {"name": "PinkNews", "lang": "en", "url": "https://www.thepinknews.com/feed/"},
            {"name": "The Advocate", "lang": "en", "url": "https://www.advocate.com/rss.xml"},
        ],
        "hot": ["判決", "違憲", "合憲", "法案", "可決", "成立", "差別", "禁止",
                "ruling", "court", "bill", "ban", "law", "supreme"],
    },
]

KEEP_DAYS = 7            # 何日分の見出しを保存しておくか
MAX_PER_FEED = 40        # 1回の取得で1つの取得元から取り込む最大件数
MAX_PER_GENRE = 1500     # 1ジャンルに保存する最大件数（天気の計算用。古い順に捨てる）
WEB_PER_GENRE = 400      # ページに載せる最大件数（スマホで重くならないように）
TIMEOUT = 20             # 取得のタイムアウト（秒）
USER_AGENT = "Mozilla/5.0 (news-tenki; personal RSS reader)"

# ニュース天気のしきい値：直近24時間の「にぎやかさ」÷ ふだんの1日平均
WEATHER = [
    (0.6, "☀️", "静か"),
    (0.9, "🌤️", "やや静か"),
    (1.2, "⛅", "いつも通り"),
    (1.6, "🌧️", "にぎやか"),
    (2.2, "⛈️", "荒れ模様"),
    (float("inf"), "🌀", "大荒れ"),
]
HOT_WEIGHT = 2           # 🔥の見出しは 1 + この数 件ぶんとして数える
MIN_DAYS_FOR_WEATHER = 3  # これ未満の日数しか貯まっていない間は「観測中」
