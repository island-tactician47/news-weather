// 保存ページ：☆を押した見出し（このブラウザのlocalStorageに保存。7日たっても消えない）
(() => {
  applyExtra();
  if (window.NEWS) document.getElementById("meta").textContent = updatedText();
  const box = document.getElementById("content");

  function render() {
    const list = savedList();
    if (!list.length) {
      box.innerHTML = `<div class="empty">☆を押した見出しがここに残ります（このスマホ・このブラウザの中だけに保存）。</div>`;
      return;
    }
    box.innerHTML = `<div class="note">${list.length}件（保存した順）</div>` +
      list.map(it => itemHTML({ ...it, seen: 0 }, { showGenre: true })).join("");
  }
  // ★を外すとその場で一覧から消える（render し直す）
  bindStars(box, savedList(), render);
  render();
})();
