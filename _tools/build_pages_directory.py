"""Build overcast-creators/pages/index.html from the Overcast Creator Pages sheet.

Usage: python3 build_pages_directory.py rows.json ../pages/index.html
rows.json = the sheet's rows (header row first), e.g. from its CSV export:
  python3 -c "import csv,json,sys; json.dump(list(csv.reader(open(sys.argv[1]))), open('rows.json','w'))" export.csv
Only live rows are listed; rows whose Notes start with "Redirects to" are hidden.
"""
import json, re, sys, html, datetime

rows = json.load(open(sys.argv[1]))
head, data = rows[0], rows[1:]
idx = {h: i for i, h in enumerate(head)}
def col(r, name):
    i = idx.get(name)
    return r[i].strip() if i is not None and i < len(r) else ''

BRANDS = [
    ('loreal-paris', "L'Oréal Paris", ["L'Oréal Paris"]),
    ('nyx', 'NYX', ['NYX Professional Makeup']),
    ('dr-g', 'Dr.G', ['Dr. G']),
    ('too-faced', 'Too Faced', ['Too Faced']),
    ('maybelline', 'Maybelline', ['Maybelline']),
    ('mimitime', 'Mimitime', ['Mimitime']),
    ('cocokind', 'cocokind', ['cocokind']),
    ('matrix', 'Matrix', ['Matrix']),
    ('other', 'Other', None),
]
TYPE_ORDER = ['Contest', 'Product brief', 'Bundle brief', 'Creator hub', 'Launch offer', 'Community', 'Demo']

def brand_slug(b):
    for slug, _, names in BRANDS:
        if names and b in names:
            return slug
    return 'other'

pages = []
for r in data:
    url, live, notes = col(r, 'Live URL'), col(r, 'Live?'), col(r, 'Notes')
    if live != 'Yes' or not url.startswith('http') or notes.startswith('Redirects to'):
        continue
    name = col(r, 'Page name')
    badge = ''
    m = re.search(r'all (\d+) audiences', notes)
    if notes.startswith('Main ') and m:
        name = name.split(' · ')[0]
        badge = f'{m.group(1)} audiences'
    code = re.search(r'(835\d\d)', url)
    pages.append(dict(brand=col(r, 'Brand'), slug=brand_slug(col(r, 'Brand')), type=col(r, 'Page type'),
                      name=name, url=url, desc=col(r, 'What the page is'), products=col(r, 'Products / offer'),
                      timing=col(r, 'Timing'), badge=badge, code=code.group(1) if code else ''))

def sort_key(p):
    t = TYPE_ORDER.index(p['type']) if p['type'] in TYPE_ORDER else 99
    return ([s for s, _, _ in BRANDS].index(p['slug']), -int(p['code'] or 0), t, p['name'].lower())
pages.sort(key=sort_key)

e = lambda s: html.escape(s, quote=True)
counts = {s: sum(1 for p in pages if p['slug'] == s) for s, _, _ in BRANDS}

rows_html = ''
for p in pages:
    host = re.sub(r'^https?://', '', p['url']).rstrip('/')
    search = e(' '.join([p['name'], p['brand'], p['type'], p['desc'], p['products'], p['timing'], p['code'], host]).lower())
    badge = f' <span class="badge">{e(p["badge"])}</span>' if p['badge'] else ''
    sub = f'<div class="sub">{e(p["products"])}</div>' if p['products'] and p['products'].lower() not in p['name'].lower() else ''
    tcls = 't-' + re.sub(r'[^a-z]+', '-', p['type'].lower()).strip('-')
    rows_html += f'''
      <tr data-brand="{p["slug"]}" data-search="{search}" data-code="{p["code"] or 0}">
        <td class="c-name"><a href="{e(p["url"])}" target="_blank" rel="noopener" title="{e(p["desc"])}">{e(p["name"])}</a>{badge}{sub}</td>
        <td class="c-brand">{e(p["brand"])}</td>
        <td class="c-type"><span class="type {tcls}">{e(p["type"])}</span></td>
        <td class="c-time">{e(p["timing"]) or '<span class="na">–</span>'}</td>
        <td class="c-code">{('#' + p["code"]) if p["code"] else '<span class="na">–</span>'}</td>
        <td class="c-act"><a class="btn open" href="{e(p["url"])}" target="_blank" rel="noopener" aria-label="Open {e(p["name"])}" title="{e(host)}">Open</a><button type="button" class="btn copy" data-url="{e(p["url"])}">Copy</button></td>
      </tr>'''

tabs = f'<button type="button" class="tab" data-tab="all" aria-selected="true">All <span>{len(pages)}</span></button>'
for slug, label, _ in BRANDS:
    if counts[slug]:
        tabs += f'<button type="button" class="tab" data-tab="{slug}" aria-selected="false">{e(label)} <span>{counts[slug]}</span></button>'
types = sorted({p['type'] for p in pages}, key=lambda t: TYPE_ORDER.index(t) if t in TYPE_ORDER else 99)
type_opts = ''.join(f'<option value="{e(t)}">{e(t)}</option>' for t in types)
updated = datetime.date.today().strftime('%b %-d, %Y')

PAGE = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>Creator Pages · Overcast Creators</title>
<meta name="description" content="Every Overcast Creators brief, contest and hub in one table, by brand.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Fraunces:opsz,wght@9..144,600&display=swap" rel="stylesheet">
<style>
  :root {{ --cream: #FBF7F4; --paper: #FFFFFF; --plum: #3D0B33; --plum-2: #5A1A4C; --pink: #F7D6E2; --pink-2: #FBEEF3; --ink: #2A1424; --muted: #7A6674; --line: #ECE1E6; }}
  * {{ box-sizing: border-box; }}
  html {{ -webkit-text-size-adjust: 100%; }}
  body {{ margin: 0; background: var(--cream); color: var(--ink); font: 14px/1.45 'DM Sans', system-ui, sans-serif; }}
  a {{ color: var(--plum); }}
  .wrap {{ width: min(1320px, 100% - 32px); margin-inline: auto; }}
  header {{ position: sticky; top: 0; z-index: 20; background: rgba(251,247,244,.96); backdrop-filter: blur(8px); -webkit-backdrop-filter: blur(8px); border-bottom: 1px solid var(--line); }}
  .bar {{ display: flex; flex-wrap: wrap; align-items: center; gap: 10px 14px; padding: 12px 0; }}
  .logo {{ text-decoration: none; display: inline-flex; align-items: baseline; gap: 7px; margin-right: 6px; }}
  .logo b {{ font-weight: 800; letter-spacing: .02em; color: var(--plum); font-size: 17px; background: linear-gradient(transparent 55%, var(--pink) 55%); padding: 0 2px; }}
  .logo span {{ font-size: 11px; letter-spacing: .18em; text-transform: uppercase; color: var(--plum-2); font-weight: 700; }}
  h1 {{ font: 600 20px Fraunces, Georgia, serif; color: var(--plum); margin: 0; }}
  .tabs {{ display: flex; gap: 6px; flex-wrap: wrap; }}
  .tab {{ font: 600 13px 'DM Sans', sans-serif; color: var(--plum); background: var(--paper); border: 1.5px solid var(--line); border-radius: 999px; padding: 6px 12px; cursor: pointer; white-space: nowrap; }}
  .tab span {{ margin-left: 3px; font-size: 11.5px; background: var(--pink-2); border-radius: 999px; padding: 1px 6px; }}
  .tab[aria-selected="true"] {{ background: var(--plum); border-color: var(--plum); color: #fff; }}
  .tab[aria-selected="true"] span {{ background: rgba(255,255,255,.2); }}
  .filters {{ display: flex; gap: 8px; margin-left: auto; flex-wrap: wrap; }}
  .filters input, .filters select {{ font: 14px 'DM Sans', sans-serif; color: var(--ink); background: var(--paper); border: 1.5px solid var(--line); border-radius: 10px; padding: 7px 10px; outline: 0; }}
  .filters input {{ width: 240px; }}
  .filters input:focus, .filters select:focus {{ border-color: var(--plum-2); }}
  main {{ padding: 14px 0 40px; }}
  .count {{ color: var(--muted); font-size: 13px; margin: 0 0 8px; }}
  .table {{ background: var(--paper); border: 1px solid var(--line); border-radius: 14px; }}
  table {{ width: 100%; border-collapse: collapse; }}
  thead th:first-child {{ border-top-left-radius: 14px; }} thead th:last-child {{ border-top-right-radius: 14px; }}
  thead th {{ position: sticky; top: var(--hh, 61px); z-index: 5; background: #F6EEF2; color: var(--plum); font-size: 11.5px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; text-align: left; padding: 9px 10px; border-bottom: 1px solid var(--line); white-space: nowrap; }}
  thead th[data-sort] {{ cursor: pointer; user-select: none; }}
  thead th[data-sort]::after {{ content: ' ↕'; color: #B9A4B2; }}
  thead th.asc::after {{ content: ' ↑'; color: var(--plum); }}
  thead th.desc::after {{ content: ' ↓'; color: var(--plum); }}
  tbody td {{ padding: 8px 10px; border-bottom: 1px solid var(--line); vertical-align: middle; }}
  tbody tr:last-child td {{ border-bottom: 0; }}
  tbody tr:hover {{ background: var(--pink-2); }}
  .c-name a {{ font-weight: 700; text-decoration: none; }}
  .c-name a:hover {{ text-decoration: underline; }}
  .sub {{ color: var(--muted); font-size: 12px; max-width: min(520px, 32vw); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .badge {{ font-size: 10.5px; font-weight: 700; color: #fff; background: var(--plum-2); border-radius: 999px; padding: 1px 7px; margin-left: 4px; vertical-align: 1px; white-space: nowrap; }}
  .c-brand {{ white-space: nowrap; color: #4B3846; }}
  .type {{ display: inline-block; font-size: 11px; font-weight: 700; letter-spacing: .04em; border-radius: 6px; padding: 2px 7px; white-space: nowrap; background: var(--pink-2); color: var(--plum); }}
  .t-contest {{ background: #FFE3D6; color: #8A2E00; }}
  .t-bundle-brief {{ background: #E7F0FF; color: #1F3F8A; }}
  .t-creator-hub {{ background: #E6F6EC; color: #1C6B3A; }}
  .t-launch-offer {{ background: #FFF4CC; color: #7A5A00; }}
  .t-demo {{ background: #EEEEEE; color: #555; }}
  .c-time {{ color: #4B3846; min-width: 96px; }}
  .c-code {{ font-variant-numeric: tabular-nums; color: var(--plum-2); white-space: nowrap; }}
  .host {{ color: var(--muted); font-size: 12px; word-break: break-all; }}
  .na {{ color: #C9B8C3; }}
  .c-act {{ white-space: nowrap; text-align: right; }}
  .btn {{ display: inline-block; font: 700 12.5px 'DM Sans', sans-serif; border-radius: 8px; padding: 6px 10px; cursor: pointer; text-decoration: none; }}
  .open {{ background: var(--plum); color: #fff; border: 1.5px solid var(--plum); }}
  .open:hover {{ background: var(--plum-2); }}
  .copy {{ background: transparent; color: var(--plum); border: 1.5px solid var(--line); margin-left: 6px; }}
  .copy:hover {{ border-color: var(--plum-2); }}
  .copy.done {{ background: #E6F6EC; border-color: #BFE3CB; color: #1C6B3A; }}
  .empty {{ display: none; padding: 26px; text-align: center; color: var(--muted); }}
  footer {{ color: var(--muted); font-size: 12px; padding: 0 0 30px; }}
  @media (max-width: 1000px) {{ .c-brand, th.h-brand {{ display: none; }} }}
  @media (max-width: 860px) {{ .c-brand, th.h-brand {{ display: none; }} .filters {{ margin-left: 0; width: 100%; }} .filters input {{ flex: 1; width: auto; min-width: 0; }} }}
  @media (max-width: 640px) {{
    thead {{ display: none; }}
    table, tbody, tr, td {{ display: block; width: 100%; }}
    tbody tr {{ display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 4px 10px; padding: 10px 12px; border-bottom: 1px solid var(--line); }}
    tbody tr[hidden] {{ display: none; }}
    tbody td {{ border: 0; padding: 0; }}
    .c-name {{ grid-column: 1; }}
    .c-act {{ grid-column: 2; grid-row: 1 / span 3; align-self: center; display: flex; flex-direction: column; gap: 6px; }}
    .copy {{ margin-left: 0; }}
    .c-type, .c-time, .c-code {{ grid-column: 1; width: auto; }}
    .c-time, .c-code {{ font-size: 12px; }}
    .c-time .na, .c-code .na {{ display: none; }}
    .sub {{ white-space: normal; }}
    .c-time {{ min-width: 0; }}
  }}
</style>
</head>
<body>
<header>
  <div class="wrap bar">
    <a class="logo" href="../"><b>OVERCAST</b><span>Creators</span></a>
    <h1>Creator pages</h1>
    <div class="tabs" role="tablist" aria-label="Brands">{tabs}</div>
    <div class="filters">
      <input type="search" id="q" placeholder="Search name, product, code…" aria-label="Search pages">
      <select id="t" aria-label="Filter by page type"><option value="">All types</option>{type_opts}</select>
    </div>
  </div>
</header>

<main class="wrap">
  <p class="count" id="count"></p>
  <div class="table">
    <table>
      <thead><tr>
        <th data-sort="name">Page</th>
        <th class="h-brand" data-sort="brand">Brand</th>
        <th data-sort="type">Type</th>
        <th>Timing</th>
        <th data-sort="code">Code</th>
        <th></th>
      </tr></thead>
      <tbody id="rows">{rows_html}
      </tbody>
    </table>
    <p class="empty" id="empty">No pages match.</p>
  </div>
</main>
<footer class="wrap">Overcast Creators · {len(pages)} live pages · Updated {updated} · Hover a page name to see what it is.</footer>

<script>
(function () {{
  var tabs = [].slice.call(document.querySelectorAll('.tab'));
  var body = document.getElementById('rows');
  var rows = [].slice.call(body.querySelectorAll('tr'));
  var q = document.getElementById('q'), t = document.getElementById('t');
  var brand = 'all';
  function apply() {{
    var term = q.value.trim().toLowerCase(), type = t.value.toLowerCase(), n = 0;
    rows.forEach(function (r) {{
      var ok = (brand === 'all' || r.dataset.brand === brand) && (!term || r.dataset.search.indexOf(term) !== -1) && (!type || r.querySelector('.type').textContent.toLowerCase() === type);
      r.hidden = !ok; if (ok) n++;
    }});
    document.getElementById('count').textContent = n + (n === 1 ? ' page' : ' pages');
    document.getElementById('empty').style.display = n ? 'none' : 'block';
  }}
  function select(slug, push) {{
    if (!tabs.some(function (x) {{ return x.dataset.tab === slug; }})) slug = 'all';
    brand = slug;
    tabs.forEach(function (x) {{ x.setAttribute('aria-selected', x.dataset.tab === slug ? 'true' : 'false'); }});
    apply();
    if (push) history.replaceState(null, '', slug === 'all' ? location.pathname : '#' + slug);
  }}
  tabs.forEach(function (x) {{ x.addEventListener('click', function () {{ select(x.dataset.tab, true); }}); }});
  q.addEventListener('input', apply); t.addEventListener('change', apply);
  window.addEventListener('hashchange', function () {{ select(location.hash.slice(1) || 'all', false); }});
  var sortCol = null, dir = 1;
  [].forEach.call(document.querySelectorAll('th[data-sort]'), function (th) {{
    th.addEventListener('click', function () {{
      var k = th.dataset.sort; dir = sortCol === k ? -dir : (k === 'code' ? -1 : 1); sortCol = k;
      document.querySelectorAll('th[data-sort]').forEach(function (h) {{ h.classList.remove('asc', 'desc'); }});
      th.classList.add(dir === 1 ? 'asc' : 'desc');
      var val = function (r) {{
        if (k === 'code') return +r.dataset.code;
        var c = {{ name: '.c-name a', brand: '.c-brand', type: '.type' }}[k];
        return r.querySelector(c).textContent.toLowerCase();
      }};
      rows.sort(function (a, b) {{ var x = val(a), y = val(b); return (x > y ? 1 : x < y ? -1 : 0) * dir; }});
      rows.forEach(function (r) {{ body.appendChild(r); }});
    }});
  }});
  function hh() {{ document.documentElement.style.setProperty('--hh', document.querySelector('header').offsetHeight + 'px'); }}
  window.addEventListener('resize', hh); hh();
  document.querySelectorAll('.copy').forEach(function (b) {{
    b.addEventListener('click', function () {{
      var done = function () {{ b.textContent = 'Copied'; b.classList.add('done'); setTimeout(function () {{ b.textContent = 'Copy'; b.classList.remove('done'); }}, 1400); }};
      if (navigator.clipboard) navigator.clipboard.writeText(b.dataset.url).then(done, done); else done();
    }});
  }});
  select(location.hash.slice(1) || 'all', false);
}})();
</script>
</body>
</html>
'''
open(sys.argv[2], 'w', encoding='utf-8').write(PAGE)
print('pages', len(pages), counts)
