// ジャンル別ページ：ジャンルのタブ ＋ 絞り込み（すべて／日本語／英語／🔥だけ）＋ 日付ごとの一覧
(() => {
  applyExtra();
  if (!window.NEWS) return;
  document.getElementById("meta").textContent = updatedText();
  const params = new URLSearchParams(location.search);
  let genre = params.get("g") || store.get("lastGenre", NEWS.genres[0].id);
  if (!NEWS.genres.some(g => g.id === genre)) genre = NEWS.genres[0].id;  // 隠しモードを切ったときなど
  let filter = store.get("genreFilter", "all");
  const FILTERS = [["all", "すべて"], ["ja", "日本語"], ["en", "英語"], ["hot", "🔥だけ"], ["new", "NEWだけ"]];

  const gtabs = document.getElementById("gtabs");
  const ftabs = document.getElementById("ftabs");
  const box = document.getElementById("content");

  function render() {
    gtabs.innerHTML = NEWS.genres.map(g =>
      `<button type="button" data-g="${g.id}" class="${g.id === genre ? "active" : ""}">${g.emoji} ${esc(g.name)}</button>`).join("");
    ftabs.innerHTML = FILTERS.map(([k, t]) =>
      `<button type="button" data-f="${k}" class="${k === filter ? "active" : ""}">${t}</button>`).join("");
    let items = NEWS.items.filter(it => it.g === genre);
    if (filter === "ja" || filter === "en") items = items.filter(it => it.lang === filter);
    if (filter === "hot") items = items.filter(it => it.hot);
    if (filter === "new") items = items.filter(it => PREV_VISIT > 0 && it.seen > PREV_VISIT);
    box.innerHTML = items.length
      ? `<div class="note">${items.length}件（直近7日）</div>` + listByDay(items)
      : `<div class="empty">該当する見出しがありません</div>`;
  }

  gtabs.addEventListener("click", e => {
    const b = e.target.closest("button"); if (!b) return;
    genre = b.dataset.g; store.set("lastGenre", genre);
    history.replaceState(null, "", `?g=${genre}`);
    render(); window.scrollTo(0, 0);
  });
  ftabs.addEventListener("click", e => {
    const b = e.target.closest("button"); if (!b) return;
    filter = b.dataset.f; store.set("genreFilter", filter); render();
  });
  bindStars(box, NEWS.items);
  render();
})();
