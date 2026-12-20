// 天気ページ：ジャンルごとの天気・7日間の見出し数・話題の言葉・最新の見出し
(() => {
  applyExtra();
  if (!window.NEWS) return;
  document.getElementById("meta").textContent = updatedText();
  const W = (window.WEATHER && WEATHER.genres) || {};
  const box = document.getElementById("content");

  box.innerHTML = NEWS.genres.map(g => {
    const w = W[g.id] || { icon: "❔", label: "未計算", n24: 0, avg: 0, daily: [], words: [] };
    // 先頭のジャンル（目玉ニュース）は多めに出す
    const items = NEWS.items.filter(it => it.g === g.id).slice(0, g.id === NEWS.genres[0].id ? 8 : 4);
    const max = Math.max(1, ...w.daily.map(d => d.n));
    const bars = w.daily.map((d, i) =>
      `<div class="${i === w.daily.length - 1 ? "today" : ""}" style="height:${(d.n / max) * 100}%" title="${d.d} ${d.n}件"></div>`).join("");
    const labels = w.daily.map(d => `<span>${d.d}</span>`).join("");
    const usual = w.observing ? `データを貯めています（${w.base_days}日分）` : `ふだん ${w.avg}件/日`;
    // 取得元が落ちているとき（weather.py の fail）：全部なら件数は出さず、一部なら件数は少なめかもしれないと添える
    const f = w.fail, down = !!f && f.n >= f.total;
    const warn = f ? `<div class="count warn">⚠ 取得元 ${f.total}件中${f.n}件が取得できていません（${f.last_ok ? `最後に取得できたのは${timeAgo(f.last_ok)}` : "取得できた記録がありません"}）${down ? "" : "。件数は少なめかもしれません"} <a href="status.html">取得状況</a></div>` : "";
    const words = w.words.length
      ? `<div class="chips small">${w.words.map(([t, c]) => `<a href="search.html?q=${encodeURIComponent(t)}">${esc(t)} ${c}</a>`).join("")}</div>` : "";
    return `<div class="card gcard" style="--gc:${g.color}">
      <div class="wx">
        <div class="icon">${w.icon}</div>
        <div>
          <div class="name">${g.emoji} ${esc(g.name)} <span class="label">… ${esc(w.label)}</span></div>
          ${down ? "" : `<div class="count">直近24時間 ${w.n24}件${w.hot24 ? `（🔥${w.hot24}）` : ""} ／ ${usual}</div>`}
          ${warn}
        </div>
      </div>
      <div class="bars">${bars}</div>
      <div class="barlabels">${labels}</div>
      ${words}
      <div class="list">${items.map(it => itemHTML(it)).join("") || '<div class="note">見出しがありません</div>'}</div>
      <a class="more" href="genre.html?g=${g.id}">${esc(g.name)}をもっと見る →</a>
    </div>`;
  }).join("");

  bindStars(box, NEWS.items);
})();
