// 全ページ共通の部品：更新ボタン、データ読み込み、時刻表示、保存（☆）、見出しの描画

// ヘッダーに更新ボタン（ホーム画面から開いたときはブラウザの更新ボタンが無いため）
(() => {
  const header = document.querySelector("header");
  if (!header) return;
  const b = document.createElement("button");
  b.className = "reload";
  b.type = "button";
  b.textContent = "↻ 更新";
  b.onclick = () => { b.textContent = "読み込み中…"; b.disabled = true; location.reload(); };
  header.appendChild(b);
})();

// データの版番号（version.js、数十バイト）だけは毎回最新を読む。
// ここで書き込んだ script は、ページの次の <script>（loadData を呼ぶ所）より先に実行される。
document.write(`<script src="data/version.js?v=${Date.now()}"><\/script>`);

// データファイルは版番号を付けて読む。データが変わらない間はブラウザのキャッシュを使い、
// 更新されたら版番号が変わるので必ず新しいものを読む（古いキャッシュは表示しない）。
// version.js が無い・読めないときは、これまでどおり毎回読み直す。
// 隠しモード中は、隠しジャンルのデータ（x.js・xw.js）も一緒に読む
function loadData(name) {
  const v = encodeURIComponent(window.DATA_VERSION || Date.now());
  document.write(`<script src="data/${name}?v=${v}"><\/script>`);
  if (SECRET && name === "news.js") document.write(`<script src="data/x.js?v=${v}"><\/script>`);
  if (SECRET && name === "weather.js") document.write(`<script src="data/xw.js?v=${v}"><\/script>`);
}

// localStorage は使えない環境もあるので必ず try で包む
const store = {
  get(key, def) { try { const v = localStorage.getItem(key); return v === null ? def : JSON.parse(v); } catch (e) { return def; } },
  set(key, val) { try { localStorage.setItem(key, JSON.stringify(val)); } catch (e) { /* 保存できなくても動作は続ける */ } },
};

// 隠しモード：ヘッダーのタイトルを3秒以内に5回タップで切り替え
const SECRET = store.get("x", false);
(() => {
  const h1 = document.querySelector("header h1");
  if (!h1) return;
  let taps = [];
  h1.addEventListener("click", () => {
    const t = Date.now();
    taps = taps.filter(x => t - x < 3000).concat(t);
    if (taps.length >= 5) {
      store.set("x", !SECRET);
      h1.textContent = SECRET ? "🔒" : "🔓";
      setTimeout(() => location.reload(), 400);
    }
  });
})();

// 隠しジャンルのデータを通常のデータに混ぜる（各ページのスクリプトの最初に呼ぶ）
function applyExtra() {
  if (!SECRET || !window.NEWS || !window.NEWS_X || NEWS._x) return;
  NEWS._x = true;
  NEWS.genres = NEWS.genres.concat(NEWS_X.genres);
  NEWS.items = NEWS.items.concat(NEWS_X.items).sort((a, b) => b.ts - a.ts);
  if (window.FEED_STATUS) FEED_STATUS.feeds = FEED_STATUS.feeds.concat(NEWS_X.feeds);
  if (window.WEATHER && window.WEATHER_X) Object.assign(WEATHER.genres, WEATHER_X.genres);
}

// 前回開いた時刻（この起動中は固定。それ以降に入った見出しに NEW を付ける）
const PREV_VISIT = (() => {
  try {
    let p = sessionStorage.getItem("prevVisit");
    if (p === null) {
      p = String(store.get("lastVisit", 0));
      sessionStorage.setItem("prevVisit", p);
      store.set("lastVisit", Math.floor(Date.now() / 1000));
    }
    return Number(p);
  } catch (e) { return 0; }
})();

function esc(s) {
  return String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function timeAgo(ts) {
  const m = Math.floor((Date.now() / 1000 - ts) / 60);
  if (m < 1) return "たった今";
  if (m < 60) return `${m}分前`;
  const h = Math.floor(m / 60);
  if (h < 24) return `${h}時間前`;
  return `${Math.floor(h / 24)}日前`;
}

function fmtTime(ts) {
  const d = new Date(ts * 1000);
  return `${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
}

function dayLabel(ts) {
  const d = new Date(ts * 1000), t = new Date();
  const diff = Math.round((new Date(t.getFullYear(), t.getMonth(), t.getDate()) - new Date(d.getFullYear(), d.getMonth(), d.getDate())) / 86400000);
  const w = "日月火水木金土"[d.getDay()];
  if (diff === 0) return "今日";
  if (diff === 1) return "昨日";
  return `${d.getMonth() + 1}/${d.getDate()}（${w}）`;
}

function genreOf(id) {
  return (window.NEWS && NEWS.genres.find(g => g.id === id)) || { id, name: id, emoji: "", color: "#33415c" };
}

function updatedText() {
  if (!window.NEWS) return "データ未作成";
  const next = new Date((Math.floor(NEWS.updated / 10800) + 1) * 10800 * 1000);
  return `最終更新 ${fmtTime(NEWS.updated)}（${timeAgo(NEWS.updated)}）・次回 ${next.getHours()}時ごろ`;
}

// ☆保存：見出しそのものを保存するので、7日たって一覧から消えても残る
function savedList() { return store.get("saved", []); }
function isSaved(id) { return savedList().some(s => s.id === id); }
function toggleSave(item) {
  let list = savedList();
  if (list.some(s => s.id === item.id)) list = list.filter(s => s.id !== item.id);
  else list.unshift({ ...item, savedAt: Math.floor(Date.now() / 1000) });
  store.set("saved", list);
  return list.some(s => s.id === item.id);
}

// 見出し1件のHTML。opts.showGenre でジャンル名も出す
function itemHTML(it, opts = {}) {
  const g = genreOf(it.g);
  const tags = [];
  if (it.seen > PREV_VISIT && PREV_VISIT > 0) tags.push(`<span class="tag new">NEW</span>`);
  if (opts.showGenre) tags.push(`<span class="tag g" style="background:${g.color}">${esc(g.name)}</span>`);
  if (it.lang === "en") tags.push(`<span class="tag en">EN</span>`);
  return `<div class="item" data-id="${it.id}">
    <div class="body">
      <a class="title" href="${esc(it.url)}" target="_blank" rel="noopener">${it.hot ? '<span class="hot">🔥</span>' : ""}${esc(it.t)}</a>
      <div class="sub">${tags.join("")}${esc(it.src)} · ${timeAgo(it.ts)}</div>
    </div>
    <button class="star ${isSaved(it.id) ? "on" : ""}" type="button" aria-label="保存">${isSaved(it.id) ? "★" : "☆"}</button>
  </div>`;
}

// コンテナ内の☆ボタンを有効にする。items は id→見出し を引ける配列
function bindStars(container, items, onChange) {
  const byId = Object.fromEntries(items.map(it => [it.id, it]));
  container.addEventListener("click", e => {
    const btn = e.target.closest(".star");
    if (!btn) return;
    const id = btn.closest(".item").dataset.id;
    const on = toggleSave(byId[id]);
    btn.classList.toggle("on", on);
    btn.textContent = on ? "★" : "☆";
    if (onChange) onChange();
  });
}

// 日付ごとに見出しを並べる
function listByDay(items, opts = {}) {
  let html = "", last = "";
  for (const it of items) {
    const d = dayLabel(it.ts);
    if (d !== last) { html += `<div class="dayhead">${d}</div>`; last = d; }
    html += itemHTML(it, opts);
  }
  return html;
}
