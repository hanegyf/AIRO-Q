'use strict';

const PAGE_SIZE = 100;
const FLAGS = ['near_threshold', 'near_below', 'and_miss', 'ind_miss', 'disagree', 'c_veto_of_ind'];
const FLAG_TEXT = {
  near_threshold: 'critical, near the threshold', near_below: 'not critical, near the threshold', and_miss: 'AND miss',
  ind_miss: 'IND miss', disagree: 'AND and IND disagree', c_veto_of_ind: 'C vetoes IND'
};
const ROUTER_ROLE = { AND: 'champion', IND: 'industry comparator', 'full-clf-loso': 'research ML', 'full-clf-pooled': 'research ML', 'SP-C': 'span program', oracle: 'reference', 'all-quantum': 'reference' };
const state = {
  meta: null, datasets: [], dsId: null, summary: null, regions: [], byId: new Map(), systems: [], seed: 'all', tab: 'overview',
  filter: { system: '', critical: '', flag: 'all', q: '' }, sort: { key: '', dir: 1 }, page: 0, detailId: null, detailSeed: 0,
  lastFocus: null, loadToken: 0, edgeOpen: new Set()
};

const $ = (id) => document.getElementById(id);

function esc(v) {
  return String(v).replace(/[&<>"']/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
}

function isNum(x) {
  return typeof x === 'number' && isFinite(x);
}

function pct(x, d = 1) {
  return isNum(x) ? (x * 100).toFixed(d) + '%' : '–';
}

function fix(x, d = 3) {
  return isNum(x) ? x.toFixed(d) : '–';
}

function sci(x) {
  if (!isNum(x)) return '–';
  const a = Math.abs(x);
  return a !== 0 && (a < 1e-3 || a >= 1e5) ? x.toExponential(2) : x.toFixed(4);
}

function int(x) {
  return isNum(x) ? Math.round(x).toLocaleString('en-US') : '–';
}

function seedIdx() {
  return state.seed === 'all' ? null : Number(state.seed);
}

function count(arr) {
  return Array.isArray(arr) ? arr.reduce((n, b) => n + (b ? 1 : 0), 0) : 0;
}

async function api(path, opts) {
  let res;
  try {
    res = await fetch(path, opts);
  } catch (e) {
    throw new Error('The server does not answer. Make sure that prototype/server.py runs.');
  }
  const ct = res.headers.get('Content-Type') || '';
  const body = ct.includes('json') ? await res.json().catch(() => null) : await res.text();
  if (!res.ok) throw new Error((body && body.error) || `The server answered with status ${res.status}.`);
  return body;
}

function setLoading(text) {
  $('load-status').textContent = text || '';
  $('load-status').hidden = !text;
}

function showLoadError(msg, retry) {
  const box = $('load-error');
  box.innerHTML = `${esc(msg)} <button type="button" class="btn" id="retry-btn">Try again</button>`;
  box.hidden = false;
  $('retry-btn').addEventListener('click', retry);
}

async function init() {
  bindEvents();
  setLoading('Loading the datasets…');
  try {
    const [meta, datasets] = await Promise.all([api('/api/meta'), api('/api/datasets')]);
    state.meta = meta;
    renderAbout();
    fillDatasets(datasets, null);
  } catch (e) {
    setLoading('');
    showLoadError('The datasets did not load: ' + e.message, () => { $('load-error').hidden = true; init(); });
    return;
  }
  const hash = location.hash.replace('#', '');
  if (['overview', 'regions', 'edge', 'about'].includes(hash)) setTab(hash, false);
  if (state.dsId) selectDataset(state.dsId);
  else setLoading('No dataset is available. Upload a CSV file to start.');
}

function fillDatasets(datasets, pick) {
  state.datasets = datasets;
  const sel = $('dataset-select');
  sel.innerHTML = datasets.map((d) => `<option value="${esc(d.id)}">${esc(d.label)} (${int(d.n_regions)} regions${d.has_labels ? '' : ', no labels'})</option>`).join('');
  sel.disabled = datasets.length === 0;
  const id = pick && datasets.some((d) => d.id === pick) ? pick : (datasets.some((d) => d.id === state.dsId) ? state.dsId : (datasets[0] || {}).id);
  state.dsId = id || null;
  if (id) sel.value = id;
}

async function selectDataset(id) {
  const token = ++state.loadToken;
  state.dsId = id;
  $('load-error').hidden = true;
  const d = state.datasets.find((x) => x.id === id);
  setLoading(`Loading ${d ? d.label : id}…`);
  closeDetail();
  try {
    const base = '/api/datasets/' + encodeURIComponent(id);
    const [summary, regions] = await Promise.all([api(base + '/summary'), api(base + '/regions')]);
    if (token !== state.loadToken) return;
    state.summary = summary;
    setRegions(regions);
    setLoading('');
    renderAll();
  } catch (e) {
    if (token !== state.loadToken) return;
    setLoading('');
    showLoadError('The dataset did not load: ' + e.message, () => selectDataset(id));
  }
}

function setRegions(regions) {
  regions.forEach((r, i) => { r._i = i; r._m = count(r.m_bit); r._and = count(r.and); r._ind = count(r.ind); r._fcp = count(r.fcp); });
  state.regions = regions;
  state.byId = new Map(regions.map((r) => [r.id, r]));
  state.systems = [...new Set(regions.map((r) => r.system))].sort();
  state.page = 0;
  state.edgeOpen.clear();
  const cur = state.filter.system;
  $('filter-system').innerHTML = '<option value="">All systems</option>' + state.systems.map((s) => `<option value="${esc(s)}">${esc(s)}</option>`).join('');
  state.filter.system = state.systems.includes(cur) ? cur : '';
  $('filter-system').value = state.filter.system;
}

function renderAll() {
  renderOverview();
  renderRegions();
  renderEdge();
  if (state.detailId) renderDetail();
}

function setTab(name, push = true) {
  state.tab = name;
  document.querySelectorAll('.tabs [role="tab"]').forEach((b) => {
    const on = b.dataset.tab === name;
    b.setAttribute('aria-selected', String(on));
    b.tabIndex = on ? 0 : -1;
  });
  ['overview', 'regions', 'edge', 'about'].forEach((t) => { $('panel-' + t).hidden = t !== name; });
  if (push) try { history.replaceState(null, '', '#' + name); } catch (e) { /* hash routing is optional */ }
  if (name === 'overview' && state.summary) renderChart();
}

function routerCost(r, si) {
  return si === null || !Array.isArray(r.total_cost_per_seed) ? r.total_cost : r.total_cost_per_seed[si];
}

function missText(r, si) {
  if (!Array.isArray(r.misses_per_seed)) return 'no labels';
  if (si !== null) return String(r.misses_per_seed[si]);
  const tot = r.misses_per_seed.reduce((a, b) => a + b, 0);
  return tot === 0 ? '0' : r.misses_per_seed.join(', ');
}

function missChip(r, si) {
  if (!Array.isArray(r.misses_per_seed)) return '<span class="chip">no labels</span>';
  const n = si === null ? r.misses_per_seed.reduce((a, b) => a + b, 0) : r.misses_per_seed[si];
  return n === 0 ? '<span class="chip chip-good">✓ safe</span>' : `<span class="chip chip-bad">✕ ${n} missed</span>`;
}

function cardHtml(r, si) {
  const cls = r.name === 'AND' ? ' is-champion' : (r.name === 'IND' ? ' is-industry' : '');
  const role = ROUTER_ROLE[r.name] || r.family;
  const chipCls = r.name === 'AND' ? 'chip chip-champion' : (r.name === 'IND' ? 'chip chip-industry' : 'chip');
  const cost = routerCost(r, si);
  const maxMiss = isNum(r.max_missed_ec) ? `<dt>Largest missed E_c/site</dt><dd>${fix(r.max_missed_ec)}</dd>` : '';
  return `<article class="card${cls}" data-testid="summary-card" data-router="${esc(r.name)}">
    <div class="card-top"><div><div class="card-name">${esc(r.name)}</div>${r.label && r.label !== r.name ? `<div class="card-label">${esc(r.label)}</div>` : ''}</div><span class="${chipCls}">${esc(role)}</span></div>
    <div class="card-value"><span class="big">${pct(cost)}</span><span class="unit">of all-quantum cost</span></div>
    <div class="meter" aria-hidden="true"><span style="width:${Math.max(0, Math.min(100, (cost || 0) * 100))}%"></span></div>
    <dl class="kv">
      <dt>Misses ${si === null ? '(per seed)' : '(seed ' + (si + 1) + ')'}</dt><dd>${esc(missText(r, si))} ${missChip(r, si)}</dd>
      <dt>Recall</dt><dd>${isNum(r.recall) ? r.recall.toFixed(3) : 'no labels'}</dd>
      <dt>Routed to quantum</dt><dd>${pct(r.routed_frac)}</dd>${maxMiss}
    </dl>
  </article>`;
}

function renderOverview() {
  const s = state.summary;
  const si = seedIdx();
  const panel = $('panel-overview');
  if (!s) { panel.innerHTML = ''; return; }
  const lead = s.routers.filter((r) => r.name === 'AND' || r.name === 'IND');
  const rest = s.routers.filter((r) => r.name !== 'AND' && r.name !== 'IND');
  const seedNote = si === null ? 'Total cost is the mean over the 5 seeds.' : `Total cost is for seed ${si + 1} (${state.meta ? state.meta.seeds[si] : ''}).`;
  panel.innerHTML = `
    <div class="dataset-line">
      <span>Dataset <strong>${esc(s.label)}</strong></span>
      <span><strong>${int(s.n_regions)}</strong> regions</span>
      <span>${s.has_labels ? `<strong>${int(s.n_critical)}</strong> critical` : 'no labels: misses are not known'}</span>
    </div>
    <div class="section">
      <div class="section-head"><h2>Routers</h2><p class="section-note">${seedNote} Recall and routed fraction are means over the 5 seeds. A miss is a critical region that the router skips.</p></div>
      <div class="cards-lead">${lead.map((r) => cardHtml(r, si)).join('')}</div>
      <div class="cards-rest">${rest.map((r) => cardHtml(r, si)).join('')}</div>
    </div>
    <div class="section">
      <div class="section-head"><h2>Total cost per router</h2><p class="section-note">Percent of the cost to send every region to quantum hardware. Lower is better.</p></div>
      <div class="box"><div class="chart" id="cost-chart"></div><div class="chart-legend" id="cost-legend"></div></div>
    </div>
    <div class="section">
      <div class="section-head"><h2>Per system</h2><p class="section-note">Cost is normalised by the all-quantum cost of the system and is the mean over 5 seeds. Misses are summed over the 5 seeds.</p></div>
      <div class="table-box">${systemTable(s)}</div>
    </div>
    <div class="section">
      <div class="section-head"><h2>Edge cases</h2><p class="section-note">Counts over all regions. Counts that depend on the seed use seed 1. The Edge cases tab lists the regions.</p></div>
      <div class="tiles">${edgeTiles(s.edge || {})}</div>
    </div>`;
  renderChart();
}

function systemTable(s) {
  const names = s.routers.map((r) => r.name);
  const head = `<tr><th>System</th><th class="r">Regions</th><th class="r">Critical</th>${names.map((n) => `<th class="r">${esc(n)}</th>`).join('')}</tr>`;
  const rows = (s.per_system || []).map((p) => {
    const cells = names.map((n) => {
      const v = (p.routers || {})[n];
      if (!v) return '<td class="r dim">–</td>';
      const m = isNum(v.misses) ? (v.misses > 0 ? `<span class="miss">${v.misses} missed</span>` : '<span class="dim">0 missed</span>') : '<span class="dim">no labels</span>';
      return `<td class="r router-cell">${pct(v.total_cost)}<br>${m}</td>`;
    }).join('');
    return `<tr><td>${esc(p.system)}</td><td class="r">${int(p.n_regions)}</td><td class="r">${isNum(p.n_critical) ? int(p.n_critical) : '–'}</td>${cells}</tr>`;
  }).join('');
  return `<table class="data sys-table"><thead>${head}</thead><tbody>${rows || `<tr><td class="empty" colspan="${names.length + 3}">No systems.</td></tr>`}</tbody></table>`;
}

function edgeTiles(e) {
  const tiles = [
    ['near_threshold', 'Critical, near the threshold', 'E_c/site in (0.07, 0.08]'],
    ['near_threshold_and_missed', 'AND misses near the threshold', 'Summed over the 5 seeds', true],
    ['near_threshold_ind_missed', 'IND misses near the threshold', 'Summed over the 5 seeds', true],
    ['near_below', 'Not critical, near the threshold', 'E_c/site in [0.06, 0.07]'],
    ['c_vetoes', 'C vetoes of IND', 'C = 1 and IND routes the region to quantum'],
    ['k_forces', 'K forces quantum', 'K = 1: the region is proved critical'],
    ['disagree', 'AND and IND disagree', 'The two routers make different decisions']
  ];
  return tiles.map(([k, label, note, alarm]) => {
    const v = e[k];
    const bad = alarm && isNum(v) && v > 0;
    return `<div class="tile${bad ? ' alert' : ''}"><span class="tile-value">${isNum(v) ? int(v) : 'no labels'}</span><span class="tile-label">${esc(label)}</span><span class="tile-note">${esc(note)}</span></div>`;
  }).join('');
}

function renderChart() {
  const box = $('cost-chart');
  if (!box || !state.summary || box.clientWidth === 0) return;
  const si = seedIdx();
  const routers = state.summary.routers;
  const W = Math.max(280, box.clientWidth);
  const narrow = W < 520;
  const labelW = narrow ? 104 : 150;
  const right = narrow ? 48 : 64;
  const rowH = 30;
  const top = 26;
  const H = top + routers.length * rowH + 26;
  const x = (v) => labelW + Math.max(0, Math.min(1, v)) * (W - labelW - right);
  const oracle = routers.find((r) => r.name === 'oracle');
  let svg = '';
  [0, 0.25, 0.5, 0.75, 1].forEach((t) => {
    svg += `<line class="grid" x1="${x(t)}" x2="${x(t)}" y1="${top - 4}" y2="${H - 22}"/><text x="${x(t)}" y="${H - 6}" text-anchor="middle">${t * 100}%</text>`;
  });
  routers.forEach((r, i) => {
    const y = top + i * rowH;
    const v = routerCost(r, si);
    const cls = r.name === 'AND' ? 'bar bar-and' : (r.name === 'IND' ? 'bar bar-ind' : (r.name === 'oracle' ? 'bar-ref' : 'bar'));
    const w = Math.max(0, x(v) - x(0));
    const bh = 16;
    const by = y + (rowH - bh) / 2;
    // bar with a 4 px rounded data end and a square end at the baseline
    const rr = Math.min(4, w / 2);
    const path = `M${x(0)},${by} h${w - rr} a${rr},${rr} 0 0 1 ${rr},${rr} v${bh - 2 * rr} a${rr},${rr} 0 0 1 ${-rr},${rr} h${-(w - rr)} Z`;
    const strong = r.name === 'AND' || r.name === 'IND';
    svg += `<g class="row" tabindex="0" data-router="${esc(r.name)}" aria-label="${esc(r.name)}: total cost ${pct(v)}, misses ${esc(missText(r, si))}">`;
    svg += `<rect class="hit" x="0" y="${y}" width="${W}" height="${rowH}"/>`;
    svg += `<text class="${strong ? 'label-strong' : ''}" x="${labelW - 10}" y="${y + rowH / 2 + 4}" text-anchor="end">${esc(r.name)}</text>`;
    if (w > 0) svg += `<path class="${cls}" d="${path}"/>`;
    if (si === null && Array.isArray(r.total_cost_per_seed) && new Set(r.total_cost_per_seed.map((c) => c.toFixed(4))).size > 1) {
      r.total_cost_per_seed.forEach((c) => { svg += `<line class="seed-tick" x1="${x(c)}" x2="${x(c)}" y1="${by - 3}" y2="${by + bh + 3}"/>`; });
    }
    svg += `<text class="${strong ? 'label-strong' : ''}" x="${x(v) + 6}" y="${y + rowH / 2 + 4}">${pct(v)}</text></g>`;
  });
  if (oracle) {
    const ox = x(routerCost(oracle, si));
    svg += `<line class="limit" x1="${ox}" x2="${ox}" y1="${top - 8}" y2="${H - 22}"/><text class="limit-label" x="${ox + 4}" y="${top - 12}">oracle = lower limit</text>`;
  }
  box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Horizontal bar chart of total cost per router">${svg}</svg>`;
  const ticks = si === null ? '<span><svg width="10" height="12" aria-hidden="true"><line x1="5" x2="5" y1="0" y2="12" stroke="currentColor" stroke-width="1.5"/></svg> one seed</span>' : '';
  $('cost-legend').innerHTML = `<span><span class="sw" style="background:var(--accent-mark)"></span>AND (champion)</span><span><span class="sw" style="background:var(--ind)"></span>IND (industry comparator)</span><span><span class="sw" style="background:var(--bar-muted)"></span>other routers</span>${oracle ? '<span><span class="sw" style="border:1.5px dashed var(--good)"></span>oracle: perfect routing, the lower limit</span>' : ''}${ticks}`;
  box.querySelectorAll('g.row').forEach((g) => {
    const r = routers.find((q) => q.name === g.dataset.router);
    const html = `<strong>${esc(r.name)}</strong><br>${esc(r.label)}<br>Total cost ${pct(routerCost(r, si), 2)}<br>Misses: ${esc(missText(r, si))}<br>Routed to quantum: ${pct(r.routed_frac)}`;
    g.addEventListener('mousemove', (ev) => showTip(html, ev.clientX, ev.clientY));
    g.addEventListener('mouseleave', hideTip);
    g.addEventListener('focus', () => { const b = g.getBoundingClientRect(); showTip(html, b.left + 160, b.top); });
    g.addEventListener('blur', hideTip);
  });
}

function showTip(html, cx, cy) {
  const tip = $('tooltip');
  tip.innerHTML = html;
  tip.hidden = false;
  const w = tip.offsetWidth;
  const h = tip.offsetHeight;
  tip.style.left = Math.max(8, Math.min(window.innerWidth - w - 8, cx + 14)) + 'px';
  tip.style.top = Math.max(8, Math.min(window.innerHeight - h - 8, cy + 14)) + 'px';
}

function hideTip() {
  $('tooltip').hidden = true;
}

const COLUMNS = [
  { key: 'id', label: 'Region id', get: (r) => r.id, cell: (r) => `<td class="mono">${esc(r.id)}${r.flags.includes('and_miss') || r.flags.includes('ind_miss') ? '<span class="flag-dot" title="a router misses this critical region"></span>' : ''}</td>` },
  { key: 'system', label: 'System', get: (r) => r.system, cell: (r) => `<td>${esc(r.system)}</td>` },
  { key: 'n_sites', label: 'Sites', num: true, get: (r) => r.n_sites, cell: (r) => `<td class="r">${esc(r.n_sites)}</td>` },
  { key: 'E_c_site', label: 'E_c/site', num: true, get: (r) => r.E_c_site, cell: (r) => `<td class="r">${fix(r.E_c_site)}</td>` },
  { key: 'critical', label: 'Critical', get: (r) => (r.critical === null || r.critical === undefined ? null : (r.critical ? 1 : 0)), cell: (r) => `<td>${r.critical === null || r.critical === undefined ? '<span class="crit-no">–</span>' : (r.critical ? '<span class="crit-yes">yes</span>' : '<span class="crit-no">no</span>')}</td>` },
  { key: 'C', label: 'C', get: (r) => (r.C ? 1 : 0), cell: (r) => `<td class="c">${bitHtml(r.C)}</td>` },
  { key: 'K', label: 'K', get: (r) => (r.K ? 1 : 0), cell: (r) => `<td class="c">${bitHtml(r.K)}</td>` },
  { key: 'M', label: 'M', seedKey: 'm_bit', cnt: '_m', bit: true },
  { key: 'AND', label: 'AND', seedKey: 'and', cnt: '_and' },
  { key: 'IND', label: 'IND', seedKey: 'ind', cnt: '_ind' },
  { key: 'fcp', label: 'full-clf-pooled', seedKey: 'fcp', cnt: '_fcp' },
  { key: 'flags', label: 'Flags', get: (r) => r.flags.length, cell: (r) => `<td class="flags-cell">${r.flags.length ? esc(r.flags.join(', ')) : '<span class="crit-no">–</span>'}</td>` }
];

function bitHtml(b) {
  return `<span class="bit${b ? ' on' : ''}">${b ? 1 : 0}</span>`;
}

function seedCell(col, r, si) {
  if (si !== null) {
    const b = !!r[col.seedKey][si];
    if (col.bit) return `<td class="c">${bitHtml(b)}</td>`;
    return `<td class="c"><span class="route ${b ? 'q' : 's'}">${b ? 'Q' : 'S'}</span></td>`;
  }
  const n = r[col.cnt];
  const total = r[col.seedKey].length;
  return `<td class="c"><span class="route ${n === total ? 'q' : (n === 0 ? 's' : 'part')}">${n}/${total}</span></td>`;
}

function sortValue(col, r, si) {
  if (col.seedKey) return si === null ? r[col.cnt] : (r[col.seedKey][si] ? 1 : 0);
  return col.get(r);
}

function filteredRegions() {
  const f = state.filter;
  const q = f.q.trim().toLowerCase();
  const si = seedIdx();
  let rows = state.regions.filter((r) => (!f.system || r.system === f.system)
    && (!f.critical || (f.critical === 'yes' ? r.critical === true : r.critical === false))
    && (f.flag === 'all' || r.flags.includes(f.flag))
    && (!q || r.id.toLowerCase().includes(q)));
  const col = COLUMNS.find((c) => c.key === state.sort.key);
  if (col) {
    const dir = state.sort.dir;
    rows = rows.map((r) => [sortValue(col, r, si), r]);
    rows.sort((a, b) => {
      const va = a[0];
      const vb = b[0];
      if (va === null || va === undefined) return vb === null || vb === undefined ? a[1]._i - b[1]._i : 1;  // missing values go last in both directions
      if (vb === null || vb === undefined) return -1;
      const c = typeof va === 'string' ? va.localeCompare(vb, 'en', { numeric: true }) : va - vb;
      return c !== 0 ? c * dir : a[1]._i - b[1]._i;
    });
    rows = rows.map((p) => p[1]);
  }
  return rows;
}

function renderRegions() {
  const si = seedIdx();
  const table = $('regions-table');
  table.querySelector('thead').innerHTML = '<tr>' + COLUMNS.map((c) => {
    const sorted = state.sort.key === c.key ? (state.sort.dir > 0 ? 'ascending' : 'descending') : 'none';
    const align = c.num ? ' class="r"' : (c.seedKey || c.key === 'C' || c.key === 'K' ? ' class="c"' : '');
    return `<th${align} aria-sort="${sorted}"><button type="button" data-sort="${c.key}">${esc(c.label)}</button></th>`;
  }).join('') + '</tr>';
  $('table-key').innerHTML = si === null
    ? '<span>Cells for M and the routers show on how many of the 5 seeds the value is 1 (route to quantum).</span><span>Select a seed to see each decision.</span>'
    : `<span>Seed ${si + 1}.</span><span><span class="route q">Q</span> route to quantum</span><span><span class="route s">S</span> skip (classical)</span><span>${bitHtml(true)} ${bitHtml(false)} bit value</span>`;
  const rows = filteredRegions();
  const pages = Math.max(1, Math.ceil(rows.length / PAGE_SIZE));
  state.page = Math.min(state.page, pages - 1);
  const start = state.page * PAGE_SIZE;
  const shown = rows.slice(start, start + PAGE_SIZE);
  const body = shown.map((r) => `<tr data-testid="region-row" data-region-id="${esc(r.id)}" tabindex="0" class="${r.id === state.detailId ? 'is-open' : ''}">${COLUMNS.map((c) => (c.seedKey ? seedCell(c, r, si) : c.cell(r))).join('')}</tr>`).join('');
  table.querySelector('tbody').innerHTML = body || `<tr><td class="empty" colspan="${COLUMNS.length}">No region matches the filters.</td></tr>`;
  const end = Math.min(rows.length, start + PAGE_SIZE);
  $('pager').innerHTML = `<button type="button" data-page="prev" ${state.page === 0 ? 'disabled' : ''}>Previous</button>
    <span class="num">Rows ${rows.length ? int(start + 1) : 0} to ${int(end)} of ${int(rows.length)}${rows.length !== state.regions.length ? ` (filtered from ${int(state.regions.length)})` : ''}</span>
    <button type="button" data-page="next" ${state.page >= pages - 1 ? 'disabled' : ''}>Next</button><span class="num">Page ${state.page + 1} of ${pages}</span>`;
  updateExport(rows);
}

function updateExport(rows) {
  const link = $('export-link');
  if (!state.dsId) return;
  let href = '/api/datasets/' + encodeURIComponent(state.dsId) + '/export.csv';
  if (rows.length !== state.regions.length) href += '?ids=' + encodeURIComponent(rows.map((r) => r.id).join(','));
  const ok = rows.length > 0 && href.length < 60000;
  link.href = ok ? href : '#';
  link.setAttribute('aria-disabled', String(!ok));
  link.textContent = rows.length === state.regions.length ? `Export all ${int(rows.length)} regions` : `Export ${int(rows.length)} shown regions`;
  link.title = ok ? 'Download a CSV file that you can edit and upload again' : 'Make the selection smaller to export it';
}

function edgeHit(r, key, si) {
  if (si === null || key === 'near_threshold' || key === 'near_below') return r.flags.includes(key);
  if (key === 'and_miss') return r.critical === true && !r.and[si];
  if (key === 'ind_miss') return r.critical === true && !r.ind[si];
  if (key === 'disagree') return !!r.and[si] !== !!r.ind[si];
  if (key === 'c_veto_of_ind') return !!r.C && !!r.ind[si];
  return false;
}

function renderEdge() {
  const si = seedIdx();
  const labels = state.summary ? state.summary.has_labels : true;
  const onSeed = si === null ? 'on at least one seed' : `on seed ${si + 1}`;
  const lists = [
    ['ind_miss', 'IND misses', `Critical regions that IND skips ${onSeed}. These are the errors of the industry router.`, true],
    ['and_miss', 'AND misses', `Critical regions that AND skips ${onSeed}.`, true],
    ['near_threshold', 'Critical regions near the threshold', 'Critical regions with E_c/site in (0.07, 0.08]. A small error moves them below the threshold.', true],
    ['near_below', 'Non-critical regions near the threshold', 'Non-critical regions with E_c/site in [0.06, 0.07].', true],
    ['c_veto_of_ind', 'C vetoes IND', `Regions with C = 1 that IND routes to quantum ${onSeed}. AND skips them because the certificate proves that they are not critical.`, false],
    ['disagree', 'AND and IND disagree', `Regions where AND and IND make different decisions ${onSeed}.`, false]
  ];
  $('panel-edge').innerHTML = `<div class="section-head"><h2>Edge cases</h2><p class="section-note">Select a region id to open its details.</p></div><div class="edge-grid">${lists.map(([key, title, note, needLabels]) => {
    if (needLabels && !labels) return `<div class="box edge-list"><h3>${esc(title)}</h3><p class="section-note">${esc(note)}</p><p class="section-note">No labels: this list is not available.</p></div>`;
    const items = state.regions.filter((r) => edgeHit(r, key, si));
    const open = state.edgeOpen.has(key);
    const cut = open ? items : items.slice(0, 40);
    const chips = cut.map((r) => `<button type="button" data-open="${esc(r.id)}">${esc(r.id)}${isNum(r.E_c_site) ? `<span class="ec">${fix(r.E_c_site)}</span>` : ''}</button>`).join('');
    const more = items.length > cut.length ? `<button type="button" class="link-btn" data-more="${key}">Show all ${int(items.length)}</button>` : '';
    return `<div class="box edge-list"><div class="section-head"><h3>${esc(title)}</h3><span class="count">${int(items.length)}</span></div><p class="section-note">${esc(note)}</p>${items.length ? `<div class="edge-items">${chips}</div>${more}` : '<p class="edge-none">none</p>'}</div>`;
  }).join('')}</div>`;
}

function openDetail(id, from) {
  if (!state.byId.has(id)) return;
  if (!state.detailId) state.lastFocus = from || document.activeElement;
  state.detailId = id;
  const si = seedIdx();
  state.detailSeed = si === null ? (state.detailSeed || 0) : si;
  renderDetail();
  $('region-detail').hidden = false;
  $('detail-scrim').hidden = false;
  $('region-detail').scrollTop = 0;
  $('region-detail').focus();
  document.querySelectorAll('.regions-table tbody tr').forEach((tr) => tr.classList.toggle('is-open', tr.dataset.regionId === id));
}

function closeDetail() {
  if (!state.detailId) return;
  state.detailId = null;
  $('region-detail').hidden = true;
  $('detail-scrim').hidden = true;
  document.querySelectorAll('.regions-table tbody tr.is-open').forEach((tr) => tr.classList.remove('is-open'));
  const back = state.lastFocus;
  state.lastFocus = null;
  if (back && document.body.contains(back)) back.focus();
}

function whySentence(c, k, m) {
  if (c && k) return 'C = 1 and K = 1: the two certificates disagree, and NOT C = 0, so AND skips the region.';
  if (c) return 'C = 1: the SDP certificate proves that the region is not critical, so AND skips it.';
  if (k) return 'C = 0 and K = 1: the Krylov certificate proves that the region is critical, so AND routes it to quantum.';
  if (m) return 'C = 0 and K = 0, and the ML score is at or above its threshold (M = 1), so AND routes the region to quantum.';
  return 'C = 0 and K = 0, and the ML score is below its threshold (M = 0), so AND skips the region.';
}

function gateSvg(c, k, m) {
  const notC = !c;
  const or = k || m;
  const and = notC && or;
  const w = (on) => (on ? 'w-on' : 'w-off');
  const g = (on) => (on ? 'g-on' : 'g-off');
  const val = (on, x, y) => `<text class="t-val ${on ? 'val-on' : 'val-off'}" x="${x}" y="${y}">${on ? 1 : 0}</text>`;
  const pin = (on, x, y) => `<circle class="${on ? 'pin-on' : 'pin-off'}" cx="${x}" cy="${y}" r="5"/>`;
  const input = (name, sub, on, y) => `<text x="12" y="${y - 2}" font-weight="700">${name}</text><text class="t-sub" x="12" y="${y + 13}">${sub}</text>${pin(on, 150, y)}`;
  // gate geometry: AND is a flat back plus a half circle, OR has a curved back, NOT is a triangle with a bubble
  const andPath = (x, y, h) => `M${x},${y - h} h${h} a${h},${h} 0 0 1 0,${2 * h} h${-h} Z`;
  const orPath = (x, y, h) => `M${x},${y - h} Q${x + 14},${y} ${x},${y + h} Q${x + 38},${y + h} ${x + 56},${y} Q${x + 38},${y - h} ${x},${y - h} Z`;
  return `<svg viewBox="0 0 600 200" role="img" aria-label="Gate diagram of AND(NOT C, OR(K, M)) with C = ${+c}, K = ${+k}, M = ${+m}, output ${+and}">
    ${input('C', 'SDP certificate', c, 40)}${input('K', 'Krylov certificate', k, 115)}${input('M', 'ML leaf (full-clf-loso)', m, 170)}
    <path class="${w(c)}" d="M155,40 H200"/>${val(c, 172, 33)}
    <path class="${g(notC)}" d="M200,26 L228,40 L200,54 Z"/><circle class="${g(notC)}" cx="233" cy="40" r="5"/>
    <text class="t-sub" x="200" y="70">NOT</text>
    <path class="${w(notC)}" d="M238,40 H330 V82 H372"/>${val(notC, 280, 33)}
    <path class="${w(k)}" d="M155,115 H205 V131 H230"/>${val(k, 172, 108)}
    <path class="${w(m)}" d="M155,170 H205 V155 H230"/>${val(m, 172, 163)}
    <path class="${g(or)}" d="${orPath(222, 143, 22)}"/><text class="t-sub" x="236" y="182">OR</text>
    <path class="${w(or)}" d="M278,143 H345 V108 H372"/>${val(or, 300, 136)}
    <path class="${g(and)}" d="${andPath(366, 95, 26)}"/><text class="t-sub" x="374" y="138">AND</text>
    <path class="${w(and)}" d="M418,95 H462"/>${val(and, 434, 88)}
    <rect class="${and ? 'out-q' : 'out-s'}" x="462" y="76" width="132" height="38" rx="6"/>
    <text class="${and ? 'out-q-text' : 'out-s-text'}" x="528" y="100" text-anchor="middle">${and ? 'route to quantum' : 'skip (classical)'}</text>
  </svg>`;
}

function numberLine(r, tau, W) {
  const lo = 0;
  const hi = 0.15;
  const L = 14;
  const R = W - 14;
  const x = (v) => L + (Math.max(lo, Math.min(hi, v)) - lo) / (hi - lo) * (R - L);
  const axisY = 62;
  let s = `<line class="nl-axis" x1="${L}" x2="${R}" y1="${axisY}" y2="${axisY}"/>`;
  [0, 0.03, 0.06, 0.09, 0.12, 0.15].forEach((t) => { s += `<line class="nl-tick" x1="${x(t)}" x2="${x(t)}" y1="${axisY}" y2="${axisY + 5}"/><text x="${x(t)}" y="${axisY + 18}" text-anchor="middle">${t.toFixed(2)}</text>`; });
  const lb = isNum(r.lb_site) ? r.lb_site : null;
  const ub = isNum(r.ub_site) ? r.ub_site : null;
  const x0 = lb === null ? L : x(lb);
  const x1 = ub === null ? R : x(ub);
  s += `<rect class="nl-interval" x="${Math.min(x0, x1)}" y="34" width="${Math.max(2, Math.abs(x1 - x0))}" height="10" rx="2"/>`;
  const out = (v) => (v > hi ? ' (> 0.15)' : (v < lo ? ' (< 0)' : ''));
  if (lb !== null) s += `<rect class="nl-bound" x="${x0 - 1}" y="31" width="2" height="16"/><text class="nl-strong" x="${Math.max(L, x0 - 4)}" y="26" text-anchor="${x0 - 4 < L + 40 ? 'start' : 'end'}">lb ${fix(lb)}${out(lb)}</text>`;
  if (ub !== null) s += `<rect class="nl-bound" x="${x1 - 1}" y="31" width="2" height="16"/><text class="nl-strong" x="${Math.min(R, x1 + 4)}" y="26" text-anchor="${x1 + 4 > R - 40 ? 'end' : 'start'}">ub ${fix(ub)}${out(ub)}</text>`;
  s += `<line class="nl-tau" x1="${x(tau)}" x2="${x(tau)}" y1="8" y2="${axisY + 4}"/><text class="nl-tau-text" x="${x(tau) + 4}" y="12">τ = ${tau}</text>`;
  if (isNum(r.E_c_site)) {
    const ex = x(r.E_c_site);
    s += `<circle class="nl-ec" cx="${ex}" cy="${axisY}" r="5.5"/><text class="nl-strong" x="${Math.max(L, Math.min(R, ex))}" y="${axisY + 34}" text-anchor="${ex < L + 60 ? 'start' : (ex > R - 60 ? 'end' : 'middle')}">E_c/site ${fix(r.E_c_site)}${out(r.E_c_site)}</text>`;
  }
  return `<svg viewBox="0 0 ${W} 104" width="${W}" height="104" role="img" aria-label="Number line from 0 to 0.15">${s}</svg>`;
}

function routerRows(r, s, labels) {
  const all = (arr) => `${count(arr)} of ${arr.length}`;
  const spc = !!r.spc;
  const rows = [
    ['AND', r.and[s], all(r.and), r.and],
    ['IND', r.ind[s], all(r.ind), r.ind],
    ['full-clf-loso', r.m_bit[s], all(r.m_bit), r.m_bit],
    ['full-clf-pooled', r.fcp[s], all(r.fcp), r.fcp],
    ['SP-C', spc, spc ? '5 of 5' : '0 of 5', [spc, spc, spc, spc, spc]]
  ];
  if (labels) rows.push(['oracle', !!r.critical, r.critical ? '5 of 5' : '0 of 5', Array(5).fill(!!r.critical)]);
  rows.push(['all-quantum', true, '5 of 5', Array(5).fill(true)]);
  return rows.map(([name, on, n, arr]) => {
    let miss = '<span class="crit-no">no labels</span>';
    let misses = '–';
    if (labels) {
      const isMiss = r.critical === true && !on;
      miss = isMiss ? '<span class="chip chip-bad">✕ miss</span>' : '<span class="crit-no">no</span>';
      misses = r.critical === true ? String(arr.filter((b) => !b).length) : '0';
    }
    return `<tr><td>${esc(name)}</td><td><span class="route ${on ? 'q' : 's'}">${on ? 'Q' : 'S'}</span> ${on ? 'route to quantum' : 'skip (classical)'}</td><td class="r">${n}</td><td>${miss}</td><td class="r">${misses}</td></tr>`;
  }).join('');
}

function renderDetail() {
  const r = state.byId.get(state.detailId);
  const box = $('region-detail');
  if (!r) { box.innerHTML = '<p class="empty">The region is not in this dataset.</p>'; return; }
  const meta = state.meta || {};
  const tau = isNum(meta.tau) ? meta.tau : 0.07;
  const th = meta.thresholds || {};
  const s = state.detailSeed;
  const c = !!r.C;
  const k = !!r.K;
  const m = !!r.m_bit[s];
  const a = !!r.and[s];
  const labels = r.critical !== null && r.critical !== undefined;
  const prices = meta.prices || {};
  const usd = isNum(prices.shot_s) && isNum(prices.qpu_usd_s) ? r.quantum_cost * prices.shot_s * prices.qpu_usd_s : null;
  const mT = (th.m || [])[s];
  const iT = (th.ind || [])[s];
  const cmp = (v, t) => (isNum(v) && isNum(t) ? (v >= t ? '≥' : '<') : '?');
  const seedBtns = [0, 1, 2, 3, 4].map((i) => `<button type="button" data-dseed="${i}" aria-pressed="${i === s}">Seed ${i + 1}</button>`).join('');
  const nlW = Math.max(300, Math.min(580, (box.clientWidth || 580) - 40));
  box.innerHTML = `
    <div class="drawer-head">
      <div><h2 id="detail-title">${esc(r.id)}</h2><p>System ${esc(r.system)} · ${esc(r.n_sites)} sites · base ${esc(r.base_id)} · fragment ${esc(r.frag_id)}</p></div>
      <button type="button" class="close-btn" id="detail-close">Close (Esc)</button>
    </div>
    <div class="seed-row"><span>Bits and decisions for</span><div class="seed-seg" role="group" aria-label="Seed">${seedBtns}</div></div>
    <div class="box decision">
      <div class="decision-line">
        <div class="bits">
          <span class="bitbox">C <span class="bit${c ? ' on' : ''}" data-testid="bit-C">${c ? 1 : 0}</span></span>
          <span class="bitbox">K <span class="bit${k ? ' on' : ''}" data-testid="bit-K">${k ? 1 : 0}</span></span>
          <span class="bitbox">M <span class="bit${m ? ' on' : ''}" data-testid="bit-M">${m ? 1 : 0}</span></span>
        </div>
        <span class="verdict ${a ? 'q' : 's'}" data-testid="decision-AND">${a ? 'route to quantum' : 'skip (classical)'}</span>
      </div>
      <p class="why">${esc(whySentence(c, k, m))}</p>
      <div class="gate-box">${gateSvg(c, k, m)}</div>
    </div>
    <div class="box section">
      <h3>Bounds and threshold</h3>
      <div class="nl-box">${numberLine(r, tau, nlW)}</div>
      <p class="nl-legend"><span>Band: the certified interval [lb_site, ub_site] of E_c per site.</span><span>Dot: the true E_c per site${labels ? '' : ' (no labels in this dataset)'}.</span><span>Dashed line: the threshold τ = ${tau}.</span></p>
      <p class="section-note">The region is critical when E_c per site &gt; ${tau}. C = 1 when ub_site ≤ ${tau}. K = 1 when lb_site &gt; ${tau}. SDP status: ${esc(r.sec_status || '–')}.${r.ub_site === null ? ' ub_site is not available.' : ''}${r.lb_site === null ? ' lb_site is not available.' : ''}</p>
      <div class="score-rows">
        <div class="score-row"><span class="lbl">M score (seed ${s + 1})</span><span class="num mono">${sci(r.m_score[s])} ${cmp(r.m_score[s], mT)} threshold ${sci(mT)}, so M = ${m ? 1 : 0}</span></div>
        <div class="score-row"><span class="lbl">IND score (seed ${s + 1})</span><span class="num mono">${sci(r.ind_score[s])} ${cmp(r.ind_score[s], iT)} threshold ${sci(iT)}, so IND ${r.ind[s] ? 'routes to quantum' : 'skips'}</span></div>
      </div>
    </div>
    <div class="box section">
      <h3>Decision of every router</h3>
      <div class="table-box"><table class="data"><thead><tr><th>Router</th><th>Seed ${s + 1}</th><th class="r">Seeds routed</th><th>Miss (seed ${s + 1})</th><th class="r">Misses (5 seeds)</th></tr></thead><tbody>${routerRows(r, s, labels)}</tbody></table></div>
    </div>
    <div class="box section">
      <h3>Cost and flags</h3>
      <dl class="facts">
        <div><dt>Critical</dt><dd>${labels ? (r.critical ? 'yes' : 'no') : 'no labels'}</dd></div>
        <div><dt>Quantum cost</dt><dd>${int(r.quantum_cost)} circuit executions</dd></div>
        <div><dt>Share of all-quantum cost</dt><dd>${pct(r.cost_share, 3)}</dd></div>
        <div><dt>Quantum price</dt><dd>${usd === null ? '–' : '$' + int(usd)}</dd></div>
      </dl>
      <div class="flag-list">${r.flags.length ? r.flags.map((f) => `<span class="chip ${f.endsWith('miss') ? 'chip-bad' : (f.startsWith('near') ? 'chip-warn' : '')}" title="${esc(FLAG_TEXT[f] || f)}">${esc(f)}</span>`).join('') : '<span class="section-note">No flags.</span>'}</div>
    </div>`;
}

function bindEvents() {
  document.querySelectorAll('.tabs [role="tab"]').forEach((b) => b.addEventListener('click', () => setTab(b.dataset.tab)));
  document.querySelector('.tabs').addEventListener('keydown', (e) => {
    if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
    const tabs = [...document.querySelectorAll('.tabs [role="tab"]')];
    const i = tabs.indexOf(document.activeElement);
    if (i < 0) return;
    const next = tabs[(i + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length];
    next.focus();
    setTab(next.dataset.tab);
  });
  $('dataset-select').addEventListener('change', (e) => selectDataset(e.target.value));
  $('seed-select').addEventListener('change', (e) => {
    state.seed = e.target.value;
    if (state.seed !== 'all') state.detailSeed = Number(state.seed);
    if (state.summary) renderAll();
  });
  $('upload-input').addEventListener('change', onUpload);
  $('filter-system').addEventListener('change', (e) => { state.filter.system = e.target.value; state.page = 0; renderRegions(); });
  $('filter-critical').addEventListener('change', (e) => { state.filter.critical = e.target.value; state.page = 0; renderRegions(); });
  $('flag-filter').addEventListener('change', (e) => { state.filter.flag = e.target.value; state.page = 0; renderRegions(); });
  let t = null;
  $('filter-search').addEventListener('input', (e) => { clearTimeout(t); t = setTimeout(() => { state.filter.q = e.target.value; state.page = 0; renderRegions(); }, 120); });
  $('regions-table').querySelector('thead').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-sort]');
    if (!b) return;
    const key = b.dataset.sort;
    state.sort = state.sort.key === key ? { key, dir: -state.sort.dir } : { key, dir: 1 };
    renderRegions();
    const again = $('regions-table').querySelector(`button[data-sort="${key}"]`);
    if (again) again.focus();
  });
  const tbody = $('regions-table').querySelector('tbody');
  tbody.addEventListener('click', (e) => {
    const tr = e.target.closest('tr[data-region-id]');
    if (tr) openDetail(tr.dataset.regionId, tr);
  });
  tbody.addEventListener('keydown', (e) => {
    const tr = e.target.closest('tr[data-region-id]');
    if (!tr) return;
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); openDetail(tr.dataset.regionId, tr); }
    if (e.key === 'ArrowDown' && tr.nextElementSibling) { e.preventDefault(); tr.nextElementSibling.focus(); }
    if (e.key === 'ArrowUp' && tr.previousElementSibling) { e.preventDefault(); tr.previousElementSibling.focus(); }
  });
  $('pager').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-page]');
    if (!b) return;
    state.page += b.dataset.page === 'next' ? 1 : -1;
    renderRegions();
    $('panel-regions').scrollIntoView({ block: 'start' });
  });
  $('panel-edge').addEventListener('click', (e) => {
    const more = e.target.closest('button[data-more]');
    if (more) { state.edgeOpen.add(more.dataset.more); renderEdge(); return; }
    const b = e.target.closest('button[data-open]');
    if (b) openDetail(b.dataset.open, b);
  });
  $('region-detail').addEventListener('click', (e) => {
    if (e.target.closest('#detail-close')) { closeDetail(); return; }
    const b = e.target.closest('button[data-dseed]');
    if (b) { state.detailSeed = Number(b.dataset.dseed); renderDetail(); const f = $('region-detail').querySelector(`button[data-dseed="${b.dataset.dseed}"]`); if (f) f.focus(); }
  });
  $('detail-scrim').addEventListener('click', closeDetail);
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && state.detailId) { e.preventDefault(); closeDetail(); } });
  $('export-link').addEventListener('click', (e) => { if (e.currentTarget.getAttribute('aria-disabled') === 'true') e.preventDefault(); });
  let rt = null;
  window.addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => { renderChart(); if (state.detailId) renderDetail(); }, 150); });
}

async function onUpload(e) {
  const input = e.target;
  const file = input.files && input.files[0];
  if (!file) return;
  const err = $('upload-error');
  const status = $('upload-status');
  err.hidden = true;
  status.textContent = `Uploading ${file.name} (${(file.size / 1048576).toFixed(1)} MB). The server checks the file and computes the bits. This can take some time.`;
  status.hidden = false;
  try {
    const entry = await api('/api/upload', { method: 'POST', headers: { 'X-Filename': encodeURIComponent(file.name), 'Content-Type': 'application/octet-stream' }, body: file });
    const datasets = await api('/api/datasets');
    fillDatasets(datasets, entry.id);
    status.textContent = `The upload is complete. The app shows ${entry.label} (${int(entry.n_regions)} regions).`;
    selectDataset(entry.id);
  } catch (ex) {
    status.hidden = true;
    err.textContent = `The upload failed: ${ex.message}`;
    err.hidden = false;
  } finally {
    input.value = '';
  }
}

function renderAbout() {
  const m = state.meta || {};
  const p = m.prices || {};
  const th = m.thresholds || {};
  const tau = isNum(m.tau) ? m.tau : 0.07;
  const routers = Object.entries(m.routers || {}).map(([k, v]) => `<li><strong>${esc(k)}</strong>: ${esc(v)}</li>`).join('');
  const truth = [];
  for (let i = 0; i < 8; i++) {
    const c = (i >> 2) & 1;
    const k = (i >> 1) & 1;
    const mm = i & 1;
    const out = !c && (k || mm);
    truth.push(`<tr><td class="c">${c}</td><td class="c">${k}</td><td class="c">${mm}</td><td class="c">${out ? 1 : 0}</td><td>${out ? 'route to quantum' : 'skip (classical)'}</td></tr>`);
  }
  const thRows = (m.seeds || []).map((sd, i) => `<tr><td>Seed ${i + 1} (${esc(sd)})</td><td class="r mono">${sci((th.m || [])[i])}</td><td class="r mono">${sci((th.ind || [])[i])}</td><td class="r mono">${sci((th.fcp || [])[i])}</td></tr>`).join('');
  $('panel-about').innerHTML = `
    <div class="section"><h2>What this app shows</h2>
      <p>A region is a small group of 3 to 5 atom sites in an alloy. Some regions are critical: a classical method is not accurate enough for them, so they need a quantum computer. A router decides for each region. It routes the region to quantum or it skips it (classical). A miss is a critical region that the router skips.</p>
      <p>The app compares the AIRO-Q span program AND with machine learning routers. It shows the total cost, the misses and the bits of every region.</p></div>
    <div class="section"><h2>The three bits</h2>
      <ul>
        <li><strong>C</strong> (SDP certificate): C = 1 when the SDP upper bound ub_site ≤ ${tau}. C = 1 proves that the region is not critical.</li>
        <li><strong>K</strong> (Krylov certificate): K = 1 when the Krylov lower bound lb_site &gt; ${tau}. K = 1 proves that the region is critical.</li>
        <li><strong>M</strong> (ML leaf): M = 1 when the score of the full-clf-loso classifier is at or above its threshold. The threshold is the lowest score of a critical region in leave-one-system-out tests.</li>
      </ul>
      <p>A region is critical when its correlation energy per site, E_c/site, is more than τ = ${tau}.</p></div>
    <div class="section"><h2>The function</h2>
      <p class="formula">${esc(m.formula || 'AND = AND(NOT C, OR(K, M))')}</p>
      <p>The domain is {0,1}^3: the three bits C, K and M. The range is {0,1}: 1 means route to quantum, 0 means skip (classical).</p>
      <div class="table-box truth"><table class="data"><thead><tr><th class="c">C</th><th class="c">K</th><th class="c">M</th><th class="c">AND</th><th>Decision</th></tr></thead><tbody>${truth.join('')}</tbody></table></div>
      <p>AND skips a region only when C = 1 or when K = 0 and M = 0. C is a proof, so the veto never adds a miss. AND can never miss more critical regions than its leaf M, and it never costs more.</p></div>
    <div class="section"><h2>Total cost</h2>
      <p class="formula">total(r) = Σ_i [ q_i · r_i · SHOT_S · QPU_USD_S + s_i(r) · CPU_USD_S ] / Σ_i q_i · SHOT_S · QPU_USD_S</p>
      <ul>
        <li>q_i is the modelled number of circuit executions of region i. r_i = 1 when the router routes region i to quantum.</li>
        <li>SHOT_S = ${esc(p.shot_s)} QPU-seconds for each circuit execution.</li>
        <li>QPU_USD_S = ${esc(p.qpu_usd_s)} USD for each QPU-second.</li>
        <li>CPU_USD_S = ${isNum(p.cpu_usd_s) ? p.cpu_usd_s.toExponential(4) : '–'} USD for each CPU core-second (${isNum(p.cpu_usd_s) ? (p.cpu_usd_s * 3600).toFixed(2) : '–'} USD for each core-hour).</li>
        <li>s_i(r) is the SDP CPU time of region i. The router pays it only when it reads the certificate.</li>
        <li>A total cost of 1.0 (100%) means that every region goes to quantum hardware.</li>
      </ul></div>
    <div class="section"><h2>Routers</h2><ul>${routers}</ul></div>
    <div class="section"><h2>Thresholds per seed</h2>
      <div class="table-box"><table class="data"><thead><tr><th>Seed</th><th class="r">M (full-clf-loso)</th><th class="r">IND</th><th class="r">full-clf-pooled</th></tr></thead><tbody>${thRows}</tbody></table></div></div>
    <div class="section"><h2>Limits</h2>
      <ul>
        <li>The regions have 3 to 5 sites. At this size, a classical computer can solve them exactly.</li>
        <li>The quantum cost is a model of circuit executions. It is not a measured hardware run.</li>
        <li>The gain over IND comes mostly from the certificate information. IND does not read the certificates.</li>
        <li>full-clf-loso is the leaf M of AND. The gain of AND over full-clf-loso is small.</li>
      </ul></div>`;
}

document.addEventListener('DOMContentLoaded', init);
