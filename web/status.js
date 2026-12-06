// 取得状況ページ：取得元ごとの成否（Googleニュースなどが急に読めなくなったときの確認用）
(() => {
  applyExtra();
  const S = window.FEED_STATUS;
  if (!S) { document.getElementById("content").innerHTML = `<div class="empty">まだ取得していません</div>`; return; }
  document.getElementById("meta").textContent = updatedText();
  const ok = S.feeds.filter(f => f.ok).length;
  const total = window.NEWS ? NEWS.items.length : 0;
  document.getElementById("summary").innerHTML =
    `<h2>${ok === S.feeds.length ? "✅" : "⚠️"} 取得元 ${ok}/${S.feeds.length} 成功</h2>
     <div class="note">最終取得 ${fmtTime(S.updated)}。保存中の見出し ${total}件（直近7日）。更新は3時間おき（GitHubの混雑で数十分遅れることがあります）。</div>`;
  document.getElementById("content").innerHTML = `<table>
    <tr><th>取得元</th><th>結果</th><th>取得</th><th>新着</th><th>最後に成功</th></tr>
    ${S.feeds.map(f => {
      const g = genreOf(f.genre);
      return `<tr>
        <td>${g.emoji} ${esc(f.name)}${f.error ? `<div class="err">${esc(f.error)}</div>` : ""}</td>
        <td>${f.ok ? "✅" : "❌"}</td><td>${f.got}</td><td>${f.added}</td>
        <td>${f.last_ok ? timeAgo(f.last_ok) : "—"}</td></tr>`;
    }).join("")}
  </table>`;
})();
