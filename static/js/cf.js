import { CFGalaxy3D } from '/static/js/cf3d.js';

let galaxy3d = null;

function esc(s) {
  return String(s ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
}

async function init() {
  galaxy3d = new CFGalaxy3D(
    document.getElementById('cf3d'),
    (msg) => { document.getElementById('hover3d').textContent = msg; }
  );

  const [m, all] = await Promise.all([
    fetch('/api/metrics').then((r) => r.json()),
    fetch('/api/movies?limit=1500').then((r) => r.json()),
  ]);

  document.getElementById('kpiRatings').textContent = m.total_ratings.toLocaleString();
  document.getElementById('kpiUsers').textContent = m.total_users.toLocaleString();
  document.getElementById('kpiMovies').textContent = m.indexed_movies.toLocaleString();
  document.getElementById('kpiMean').textContent = `${m.mean_rating} ★`;

  galaxy3d.setStars(all);
  document.getElementById('searchInput').addEventListener('input', loadList);
  document.getElementById('themeBtn').addEventListener('click', () => {
    const cur = document.documentElement.getAttribute('data-theme');
    document.documentElement.setAttribute('data-theme', cur === 'dark' ? 'light' : 'dark');
  });

  const list = await loadList();
  if (list.length) await selectMovie(list[0].id);
}

async function loadList() {
  const q = encodeURIComponent(document.getElementById('searchInput').value.trim());
  const list = await fetch(`/api/movies?search=${q}&limit=100`).then((r) => r.json());
  const container = document.getElementById('movieList');
  container.innerHTML = list.map((m) => `
    <button type="button" class="movie-btn" data-id="${m.id}">
      <div style="font-weight:600;font-size:13px">${esc(m.title)}</div>
      <div style="font-family:var(--font-mono);font-size:11px;color:var(--text-muted)">${m.num_ratings} ratings · ★ ${m.avg_rating}</div>
    </button>
  `).join('');
  container.querySelectorAll('.movie-btn').forEach((b) => {
    b.addEventListener('click', () => selectMovie(Number(b.dataset.id)));
  });
  return list;
}

async function selectMovie(id) {
  const res = await fetch(`/api/similar/${id}`).then((r) => r.json());
  const s = res.seed;
  document.getElementById('seedBox').innerHTML = `
    <div style="font-family:var(--font-mono);font-size:11px;color:var(--amber)">SEED · ${esc(s.genres.join(' · '))}</div>
    <div style="font-size:17px;font-weight:700;margin:3px 0">${esc(s.title)}</div>
    <div style="font-size:12px;color:var(--text-muted)">${s.num_ratings} user ratings · ★ ${s.avg_rating}</div>
  `;

  document.getElementById('recGrid').innerHTML = (res.recommendations || []).map((r) => `
    <button type="button" class="rec-card" data-id="${r.id}">
      <div style="display:flex;justify-content:space-between;font-family:var(--font-mono);font-size:11px;color:var(--cyan)">
        <span>★ ${r.avg_rating}</span>
        <span>${(r.similarity * 100).toFixed(1)}% sim</span>
      </div>
      <div style="font-weight:600;font-size:13px;margin:4px 0">${esc(r.title)}</div>
      <div style="font-size:11px;color:var(--text-muted)">${esc(r.genres.slice(0, 2).join(', '))}</div>
    </button>
  `).join('');

  document.getElementById('recGrid').querySelectorAll('.rec-card').forEach((b) => {
    b.addEventListener('click', () => selectMovie(Number(b.dataset.id)));
  });
  galaxy3d.highlight(s, res.recommendations);
}

init();
