"""Build overcast-creators/pages/index.html from the rows of the Overcast Creator Pages sheet.
Usage: python3 build.py rows.json out.html
rows.json = the sheet's values (header row first), as returned by get_values.
"""
import json, re, sys, html, datetime

rows = json.load(open(sys.argv[1]))
head, data = rows[0], rows[1:]
idx = {h: i for i, h in enumerate(head)}
def col(r, name):
    i = idx[name]
    return r[i].strip() if i < len(r) else ''

BRANDS = [
    ('loreal-paris', "L'Oréal Paris", ["L'Oréal Paris"]),
    ('nyx', 'NYX Professional Makeup', ['NYX Professional Makeup']),
    ('dr-g', 'Dr.G', ['Dr. G']),
    ('other', 'Demos & more', None),
]
TYPE_ORDER = ['Contest', 'Product brief', 'Bundle brief', 'Creator hub', 'Launch offer', 'Community', 'Demo']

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
        badge = f'{m.group(1)} audience tabs'
    code = re.search(r'(835\d\d)', url)
    pages.append(dict(brand=col(r, 'Brand'), type=col(r, 'Page type'), name=name, url=url,
                      desc=col(r, 'What the page is'), products=col(r, 'Products / offer'),
                      timing=col(r, 'Timing'), badge=badge, code=code.group(1) if code else ''))

def brand_of(p):
    for slug, label, names in BRANDS:
        if names and p['brand'] in names:
            return slug
    return 'other'

def sort_key(p):
    t = TYPE_ORDER.index(p['type']) if p['type'] in TYPE_ORDER else 99
    return (t, -int(p['code'] or 0), p['name'].lower())

e = lambda s: html.escape(s, quote=True)

def card(p):
    meta = []
    if p['timing']: meta.append(f'<span class="m-time">{e(p["timing"])}</span>')
    if p['code']: meta.append(f'<span class="m-code">#{p["code"]}</span>')
    brand_line = f'<span class="m-brand">{e(p["brand"])}</span>' if brand_of(p) == 'other' else ''
    badge = f'<span class="badge">{e(p["badge"])}</span>' if p['badge'] else ''
    prod = f'<p class="prod"><b>Products</b> {e(p["products"])}</p>' if p['products'] else ''
    host = re.sub(r'^https?://', '', p['url']).rstrip('/')
    search = e(' '.join([p['name'], p['brand'], p['type'], p['desc'], p['products'], p['timing'], p['code']]).lower())
    return f'''
        <article class="card" data-search="{search}">
          <div class="top"><span class="type">{e(p["type"])}</span>{badge}{brand_line}</div>
          <h3><a href="{e(p["url"])}" target="_blank" rel="noopener">{e(p["name"])}</a></h3>
          <p class="desc">{e(p["desc"])}</p>
          {prod}
          <div class="meta">{''.join(meta)}</div>
          <div class="actions">
            <a class="open" href="{e(p["url"])}" target="_blank" rel="noopener">Open page ↗</a>
            <button type="button" class="copy" data-url="{e(p["url"])}">Copy link</button>
          </div>
          <div class="host">{e(host)}</div>
        </article>'''

groups = {slug: [] for slug, _, _ in BRANDS}
for p in pages:
    groups[brand_of(p)].append(p)

tabs, panels = [], []
total = len(pages)
tabs.append(f'<button type="button" role="tab" class="tab" data-tab="all" aria-selected="true">All <span>{total}</span></button>')
for slug, label, _ in BRANDS:
    ps = sorted(groups[slug], key=sort_key)
    if not ps:
        continue
    tabs.append(f'<button type="button" role="tab" class="tab" data-tab="{slug}" aria-selected="false">{e(label)} <span>{len(ps)}</span></button>')
    by_type = {}
    for p in ps:
        by_type.setdefault(p['type'], []).append(p)
    sub = ''.join(f'<span class="subnav-item">{e(t)} <b>{len(v)}</b></span>' for t, v in by_type.items())
    body = ''
    for t, v in by_type.items():
        body += f'''
      <div class="typegroup">
        <h3 class="typehead">{e(t)}s <span>{len(v)}</span></h3>
        <div class="grid">{''.join(card(p) for p in v)}
        </div>
      </div>'''
    panels.append(f'''
    <section class="panel" id="{slug}" data-panel="{slug}" aria-label="{e(label)}">
      <div class="panel-head">
        <h2>{e(label)}</h2>
        <div class="subnav">{sub}</div>
      </div>{body}
    </section>''')

updated = datetime.date.today().strftime('%b %-d, %Y')

PAGE = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>Creator Pages · Overcast Creators</title>
<meta name="description" content="Every Overcast Creators brief, contest and hub, organized by brand.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Fraunces:opsz,wght@9..144,400;9..144,600;9..144,700&display=swap" rel="stylesheet">
<style>
  :root {{
    --cream: #FBF7F4; --paper: #FFFFFF; --plum: #3D0B33; --plum-2: #5A1A4C; --pink: #F7D6E2; --pink-2: #FBE9EF;
    --ink: #2A1424; --muted: #6E5A68; --line: #EADDE3; --radius: 16px;
  }}
  * {{ box-sizing: border-box; }}
  html {{ scroll-behavior: smooth; -webkit-text-size-adjust: 100%; }}
  body {{ margin: 0; background: var(--cream); color: var(--ink); font-family: 'DM Sans', system-ui, sans-serif; font-size: 16px; line-height: 1.55; }}
  a {{ color: var(--plum); }}
  h1, h2, h3, p {{ margin: 0; }}
  .wrap {{ width: min(1180px, 100% - 40px); margin-inline: auto; }}
  .top-bar {{ position: sticky; top: 0; z-index: 20; background: rgba(251,247,244,.94); backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px); border-bottom: 1px solid var(--line); }}
  .top-bar .wrap {{ display: flex; align-items: center; gap: 16px; min-height: 64px; }}
  .logo {{ text-decoration: none; display: inline-flex; align-items: baseline; gap: 8px; }}
  .logo b {{ font-weight: 800; letter-spacing: .02em; color: var(--plum); font-size: 19px; background: linear-gradient(transparent 55%, var(--pink) 55%); padding: 0 2px; }}
  .logo span {{ font-size: 12px; letter-spacing: .2em; text-transform: uppercase; color: var(--plum-2); font-weight: 600; }}
  .top-bar .home {{ margin-left: auto; font-size: 14px; font-weight: 600; text-decoration: none; background: var(--plum); color: #fff; padding: 9px 16px; border-radius: 999px; }}
  .hero {{ padding: clamp(36px, 6vw, 72px) 0 18px; }}
  .pill {{ display: inline-block; background: var(--pink); color: var(--plum); font-size: 12px; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; padding: 6px 12px; border-radius: 999px; }}
  .hero h1 {{ font-family: Fraunces, Georgia, serif; font-weight: 400; font-size: clamp(36px, 5.6vw, 64px); line-height: 1.02; letter-spacing: -.015em; margin-top: 16px; color: var(--plum); }}
  .hero h1 b {{ font-weight: 700; }}
  .hero p {{ color: var(--muted); font-size: 17px; margin-top: 12px; max-width: 620px; }}
  .controls {{ position: sticky; top: 64px; z-index: 15; background: var(--cream); padding: 14px 0 12px; border-bottom: 1px solid var(--line); }}
  .tabs {{ display: flex; gap: 8px; overflow-x: auto; scrollbar-width: none; padding-bottom: 2px; }}
  .tabs::-webkit-scrollbar {{ display: none; }}
  .tab {{ flex: none; font: 600 14px 'DM Sans', sans-serif; color: var(--plum); background: var(--paper); border: 1.5px solid var(--line); border-radius: 999px; padding: 9px 16px; cursor: pointer; white-space: nowrap; }}
  .tab span {{ display: inline-block; min-width: 22px; margin-left: 4px; padding: 1px 7px; border-radius: 999px; background: var(--pink-2); font-size: 12px; text-align: center; }}
  .tab:hover {{ border-color: var(--plum-2); }}
  .tab[aria-selected="true"] {{ background: var(--plum); border-color: var(--plum); color: #fff; }}
  .tab[aria-selected="true"] span {{ background: rgba(255,255,255,.2); }}
  .search {{ margin-top: 10px; display: flex; align-items: center; gap: 10px; background: var(--paper); border: 1.5px solid var(--line); border-radius: 999px; padding: 0 16px; max-width: 460px; }}
  .search input {{ flex: 1; border: 0; outline: 0; background: transparent; font: 15px 'DM Sans', sans-serif; padding: 10px 0; color: var(--ink); min-width: 0; }}
  .search:focus-within {{ border-color: var(--plum-2); }}
  main {{ padding: 8px 0 64px; }}
  .panel {{ padding-top: 28px; scroll-margin-top: 170px; }}
  .panel-head {{ display: flex; flex-wrap: wrap; align-items: baseline; gap: 8px 18px; margin-bottom: 6px; }}
  .panel-head h2 {{ font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: clamp(26px, 3vw, 34px); color: var(--plum); }}
  .subnav {{ display: flex; flex-wrap: wrap; gap: 6px; }}
  .subnav-item {{ font-size: 12.5px; color: var(--muted); border: 1px solid var(--line); border-radius: 999px; padding: 3px 10px; background: var(--paper); }}
  .subnav-item b {{ color: var(--plum); }}
  .typegroup {{ margin-top: 18px; }}
  .typehead {{ font-size: 12px; font-weight: 700; letter-spacing: .16em; text-transform: uppercase; color: var(--muted); margin-bottom: 10px; }}
  .typehead span {{ color: var(--plum); }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 12px; }}
  .card {{ background: var(--paper); border: 1px solid var(--line); border-radius: var(--radius); padding: 18px 18px 14px; display: flex; flex-direction: column; gap: 8px; min-width: 0; }}
  .card:hover {{ border-color: #D7BFCB; box-shadow: 0 10px 24px -18px rgba(61,11,51,.45); }}
  .card .top {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }}
  .type {{ font-size: 11px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--plum); background: var(--pink-2); border-radius: 999px; padding: 3px 9px; }}
  .badge {{ font-size: 11px; font-weight: 700; color: #fff; background: var(--plum-2); border-radius: 999px; padding: 3px 9px; }}
  .m-brand {{ font-size: 12px; color: var(--muted); }}
  .card h3 {{ font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 21px; line-height: 1.2; }}
  .card h3 a {{ text-decoration: none; color: var(--plum); }}
  .card h3 a:hover {{ text-decoration: underline; }}
  .desc {{ font-size: 14.5px; color: #4B3846; }}
  .prod {{ font-size: 13px; color: var(--muted); }}
  .prod b {{ color: var(--ink); font-weight: 600; margin-right: 4px; }}
  .meta {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: auto; padding-top: 4px; }}
  .meta span {{ font-size: 12px; font-weight: 600; color: var(--plum-2); border: 1px solid var(--line); border-radius: 8px; padding: 3px 8px; }}
  .actions {{ display: flex; gap: 8px; margin-top: 6px; }}
  .open {{ font-size: 14px; font-weight: 700; text-decoration: none; background: var(--plum); color: #fff; padding: 9px 14px; border-radius: 999px; }}
  .open:hover {{ background: var(--plum-2); }}
  .copy {{ font: 600 14px 'DM Sans', sans-serif; color: var(--plum); background: transparent; border: 1.5px solid var(--line); border-radius: 999px; padding: 8px 14px; cursor: pointer; }}
  .copy:hover {{ border-color: var(--plum-2); }}
  .host {{ font-size: 12px; color: #9A8693; overflow-wrap: anywhere; }}
  .empty {{ display: none; padding: 40px 0; color: var(--muted); }}
  footer {{ border-top: 1px solid var(--line); padding: 22px 0 34px; color: var(--muted); font-size: 13px; }}
  .js .panel[hidden], .card[hidden], .typegroup[hidden] {{ display: none; }}
  @media (max-width: 560px) {{
    .wrap {{ width: calc(100% - 32px); }}
    .top-bar .home {{ display: none; }}
    .grid {{ grid-template-columns: 1fr; }}
    .controls {{ top: 64px; }}
  }}
</style>
</head>
<body>
<header class="top-bar">
  <div class="wrap">
    <a class="logo" href="../"><b>OVERCAST</b><span>Creators</span></a>
    <a class="home" href="../">Overcast Creators home</a>
  </div>
</header>

<div class="wrap hero">
  <span class="pill">Creator pages</span>
  <h1>Every brief, contest and hub, <b>by brand.</b></h1>
  <p>{total} live pages on overcastcreators.com. Pick a brand tab, search, then open the page or copy its link to send to a creator.</p>
</div>

<div class="controls">
  <div class="wrap">
    <div class="tabs" role="tablist" aria-label="Brands">{''.join(tabs)}</div>
    <label class="search"><span aria-hidden="true">⌕</span><input type="search" id="q" placeholder="Search pages, products, codes…" aria-label="Search pages"></label>
  </div>
</div>

<main class="wrap">{''.join(panels)}
  <p class="empty" id="empty">No pages match that search.</p>
</main>

<footer>
  <div class="wrap">Overcast Creators · Creator pages directory · Updated {updated}</div>
</footer>

<script>
(function () {{
  document.documentElement.classList.add('js');
  var tabs = [].slice.call(document.querySelectorAll('.tab'));
  var panels = [].slice.call(document.querySelectorAll('.panel'));
  var q = document.getElementById('q');
  var current = 'all';
  function apply() {{
    var term = q.value.trim().toLowerCase();
    var shown = 0;
    panels.forEach(function (p) {{
      var inTab = current === 'all' || p.dataset.panel === current;
      var any = false;
      p.querySelectorAll('.typegroup').forEach(function (g) {{
        var gAny = false;
        g.querySelectorAll('.card').forEach(function (c) {{
          var ok = !term || c.dataset.search.indexOf(term) !== -1;
          c.hidden = !ok; if (ok) gAny = true;
        }});
        g.hidden = !gAny; if (gAny) any = true;
      }});
      p.hidden = !(inTab && any);
      if (!p.hidden) shown += p.querySelectorAll('.card:not([hidden])').length;
    }});
    document.getElementById('empty').style.display = shown ? 'none' : 'block';
  }}
  function select(slug, push) {{
    if (!tabs.some(function (t) {{ return t.dataset.tab === slug; }})) slug = 'all';
    current = slug;
    tabs.forEach(function (t) {{ t.setAttribute('aria-selected', t.dataset.tab === slug ? 'true' : 'false'); }});
    apply();
    if (push) history.replaceState(null, '', slug === 'all' ? location.pathname : '#' + slug);
  }}
  tabs.forEach(function (t) {{ t.addEventListener('click', function () {{ select(t.dataset.tab, true); window.scrollTo({{ top: 0 }}); }}); }});
  q.addEventListener('input', apply);
  window.addEventListener('hashchange', function () {{ select(location.hash.slice(1) || 'all', false); }});
  select(location.hash.slice(1) || 'all', false);
  if (location.hash) window.scrollTo({{ top: 0 }});
  document.querySelectorAll('.copy').forEach(function (b) {{
    b.addEventListener('click', function () {{
      var done = function () {{ b.textContent = 'Copied!'; setTimeout(function () {{ b.textContent = 'Copy link'; }}, 1500); }};
      if (navigator.clipboard) navigator.clipboard.writeText(b.dataset.url).then(done, done); else done();
    }});
  }});
}})();
</script>
</body>
</html>
'''
open(sys.argv[2], 'w', encoding='utf-8').write(PAGE)
print('pages', total, {k: len(v) for k, v in groups.items()})
