// Confirm dialogs for destructive / committing actions
document.querySelectorAll('form[data-confirm]').forEach(f =>
  f.addEventListener('submit', e => { if (!confirm(f.dataset.confirm)) e.preventDefault(); }));

// Animated counters on the home page
document.querySelectorAll('[data-count]').forEach(el => {
  const end = parseFloat(el.dataset.count); if (!end) return;
  let cur = 0; const step = end / 40;
  const t = setInterval(() => { cur += step; if (cur >= end) { cur = end; clearInterval(t); }
    el.textContent = Number.isInteger(end) ? Math.round(cur) : cur.toFixed(1); }, 25);
});

// Show friendly "time left" next to pickup deadlines
document.querySelectorAll('time.when').forEach(el => {
  const ms = new Date(el.getAttribute('datetime')) - new Date();
  const h = Math.floor(ms / 36e5), m = Math.floor((ms % 36e5) / 6e4);
  if (ms > 0) { const s = document.createElement('small'); s.className = 'left';
    s.textContent = ` (${h}h ${m}m left)`; el.after(s); }
});

// Live search: submit filter form after typing pauses
const search = document.getElementById('search');
if (search) { let t; search.addEventListener('input', () => { clearTimeout(t); t = setTimeout(() => search.form.submit(), 600); }); }
