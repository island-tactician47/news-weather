// 検索ページ：全ジャンルの見出し（直近7日）から言葉で探す。スペース区切りは「すべて含む」
(() => {
  applyExtra();
  if (!window.NEWS) return;
  document.getElementById("meta").textContent = updatedText();
  const q = document.getElementById("q");
  const gf = document.getElementById("gfilter");
  const hint = document.getElementById("hint");
  const box = document.getElementById("content");
  let genre = "all";
  q.value = new URLSearchParams(location.search).get("q") || "";

  // 入力が空のときは、全ジャンルの話題の言葉を候補として出す
  const W = (window.WEATHER && WEATHER.genres) || {};
  const trending = NEWS.genres.flatMap(g => (W[g.id] ? W[g.id].words : []).slice(0, 4).map(([w]) => w));

  function render() {
    gf.innerHTML = [["all", "全ジャンル"], ...NEWS.genres.map(g => [g.id, `${g.emoji} ${g.name}`])]
      .map(([k, t]) => `<button type="button" data-g="${k}" class="${k === genre ? "active" : ""}">${esc(t)}</button>`).join("");
    const terms = q.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    if (!terms.length) {
      hint.innerHTML = trending.length ? "いまの話題：" + trending.map(w => `<a href="#" data-w="${esc(w)}">${esc(w)}</a>`).join("　") : "";
      box.innerHTML = `<div class="empty">言葉を入れると、直近7日の見出しから探します</div>`;
      return;
    }
    hint.textContent = "";
    let items = NEWS.items.filter(it => terms.every(t => (it.t + " " + it.src).toLowerCase().includes(t)));
    if (genre !== "all") items = items.filter(it => it.g === genre);
    box.innerHTML = items.length
      ? `<div class="note">${items.length}件</div>` + listByDay(items, { showGenre: true })
      : `<div class="empty">見つかりませんでした</div>`;
  }

  q.addEventListener("input", () => {
    history.replaceState(null, "", q.value ? `?q=${encodeURIComponent(q.value)}` : location.pathname);
    render();
  });
  gf.addEventListener("click", e => { const b = e.target.closest("button"); if (b) { genre = b.dataset.g; render(); } });
  hint.addEventListener("click", e => {
    const a = e.target.closest("a[data-w]"); if (!a) return;
    e.preventDefault(); q.value = a.dataset.w; q.dispatchEvent(new Event("input"));
  });
  bindStars(box, NEWS.items);
  render();
})();
