#!/usr/bin/env python3
"""One-time patch that lets the built Salas demo serve many restaurants from one copy.

With index.html?r=<slug>, the page loads restaurants/<slug>/data.js (window.SALAS_RESTAURANT)
before salas-server.js; the patched server then seeds that restaurant's brand, menu and branch,
keeps its saved state apart from other restaurants, and serves its logo and hero.
Without ?r= nothing changes: it is still Almarsam.

Safe to run again: each change is skipped when it is already in place.
    python3 tools/patch-salas.py
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
R = 'window.SALAS_RESTAURANT'


def patch(text, old, new, count=1, name=''):
    if new in text:
        return text
    n = text.count(old)
    if n != count:
        sys.exit(f'{name}: expected {count} match(es) of {old[:60]!r}, found {n}')
    return text.replace(old, new)


# ---------- salas-server.js ----------
# The bundle is minified, so its short names change with every build: they are read from the code first.
p = ROOT / 'salas-server.js'
s = p.read_text(encoding='utf8')


def name(pattern, what):
    m = re.search(pattern, s)
    if not m:
        sys.exit(f'{what}: not found in salas-server.js')
    return m.group(1)


if R not in s:
    KEY = name(r'([\w$]+)="almarsam-salas-v4"', 'saved state key')
    DB = name(r'else\{([\w$]+)=new [\w$]+\.Database,\1\.exec\(`', 'database')
    CACHE = name(r'`\),([\w$]+)\.clear\(\);for\(let m of [\w$]+\.values\(\)\)URL\.revokeObjectURL', 'media cache')
    URLS = name(r'for\(let m of ([\w$]+)\.values\(\)\)URL\.revokeObjectURL', 'media urls')
    BASE = name(r'\|\|([\w$]+)\+"seed-media/almarsam-emblem\.png";let c=', 'base path')
    LOGO = name(r'return ([\w$]+)&&' + re.escape(URLS) + r'\.get\(\1\)\|\|', 'logo key')
    API = name(r'window\.SALAS=([\w$]+);', 'SALAS object')
else:
    KEY = DB = CACHE = URLS = BASE = LOGO = API = None

NS = f'({R}?{R}.slug+"-":"almarsam-")'
if KEY:
    s = patch(s, f'{KEY}="almarsam-salas-v4"', f'{KEY}={NS}+"salas-v4"', name='saved state')
s = patch(s, 'new BroadcastChannel("almarsam-salas-rpc")', f'new BroadcastChannel({NS}+"salas-rpc")', name='channel')
s = patch(s, 'c.request("almarsam-salas-leader",', f'c.request({NS}+"salas-leader",', count=2, name='leader lock')

if DB:
    # seed: after the stock Almarsam seed runs on a fresh database, swap in the restaurant
    APPLY = (f'(function(db,X){{if(!X)return;'
             'db.run("UPDATE settings SET value = ? WHERE key = \'brand\'",[JSON.stringify(X.brand)]);'
             'db.run("UPDATE menu SET data = ?, rev = ? WHERE id = 1",[JSON.stringify(X.menu),Date.now()]);'
             'db.run("UPDATE branches SET name_ar = ?, name_en = ?, wifi_ssid = ?, wifi_password = ? WHERE id = \'test\'",[X.branch.nameAr,X.branch.nameEn,X.branch.wifiSsid,X.branch.wifiPassword]);'
             f'db.run("UPDATE customers SET name = ? WHERE id = \'TESTCARD\'",[X.guestName])}})({DB},{R})')
    marker = f'`),{CACHE}.clear();for(let m of {URLS}.values())URL.revokeObjectURL'
    s = patch(s, marker, '`),' + APPLY + f',{CACHE}.clear();for(let m of {URLS}.values())URL.revokeObjectURL', name='seed')

    # media: the restaurant's own files, its logo as the emblem, and hot-linked pictures (hero)
    OLD_LIST = '[["almarsam-emblem.png","seed-media/almarsam-emblem.png","image/png"],["almarsam-hero.jpg","seed-media/almarsam-hero.jpg","image/jpeg"]]'
    s = patch(s, 'of' + OLD_LIST + ')', f'of({R}?{R}.media:{OLD_LIST}))', name='media list')
    s = patch(s, f'return {LOGO}&&{URLS}.get({LOGO})||{BASE}+"seed-media/almarsam-emblem.png";let c={URLS}.get(A);return c||(',
              f'return {LOGO}&&{URLS}.get({LOGO})||{BASE}+({R}?{R}.emblem:"seed-media/almarsam-emblem.png");let c={URLS}.get(A);return c||({R}&&{R}.remote&&{R}.remote[A])||(',
              name='media lookup')
    s = patch(s, f'window.SALAS={API};', f'{API}.restaurant={R}?{R}.slug:"";window.SALAS={API};', name='slug for screens')
p.write_text(s, encoding='utf8')

# ---------- shim.js: keep each restaurant's saved phone state (login, cart, prefs) apart ----------
p = ROOT / 'shim.js'
s = p.read_text(encoding='utf8')
SHIM = '''  var ROOT = H.root
  if (H.restaurant && !Storage.prototype.__salasNs) {
    var NSP = H.restaurant + ':', SP = Storage.prototype, g = SP.getItem, st = SP.setItem, rm = SP.removeItem
    SP.__salasNs = 1
    SP.getItem = function (k) { return this === window.localStorage ? g.call(this, NSP + k) : g.call(this, k) }
    SP.setItem = function (k, v) { return this === window.localStorage ? st.call(this, NSP + k, v) : st.call(this, k, v) }
    SP.removeItem = function (k) { return this === window.localStorage ? rm.call(this, NSP + k) : rm.call(this, k) }
  }'''
s = patch(s, '  var ROOT = H.root', SHIM, name='shim storage')
p.write_text(s, encoding='utf8')

# ---------- index.html and the single-screen pages ----------
LOADER = ('<script>(function(){var r=new URLSearchParams(location.search).get("r");'
          'if(r&&/^[a-z0-9-]+$/.test(r))document.write(\'<script src="restaurants/\'+r+\'/data.js"><\\/script>\')})()</script>\n')
BRANDING = '''<script>
// ?r=<slug>: show the restaurant's name and logo on this page, keep ?r= on every link
const R = window.SALAS_RESTAURANT
const RQ = R ? 'r=' + encodeURIComponent(R.slug) : ''
const withR = u => !RQ ? u : u.replace(/^([^#?]*)(\\?[^#]*)?(#.*)?$/, (m, a, q, h) => a + (q ? q + '&' : '?') + RQ + (h || ''))
if (R) {
  const n = R.brand.nameAr, logo = R.emblem
  document.title = 'سلس × ' + n
  document.querySelector('link[rel=icon]').href = logo
  document.querySelectorAll('header .logo').forEach(i => { i.src = logo; i.alt = n })
  document.querySelector('header h1').textContent = 'سلس × ' + n
  addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('.boot img').forEach(i => { i.src = logo; i.alt = n })
    const b = document.querySelector('.boot div'); if (b) b.textContent = 'عم بجهّز ' + n + '…'
  })
  // the restaurant's own animated intro (restaurants/intro.html) replaces Almarsam's
  const it = document.querySelector('#intro iframe')
  if (it) { it.src = 'restaurants/intro.html?r=' + encodeURIComponent(R.slug) + '#splash'; it.title = n; it.parentNode.style.background = (R.intro && R.intro.colors && R.intro.colors.bg2) || '#111' }
  document.documentElement.style.setProperty('--blue', R.brand.accent)
}
</script>
'''
for name in ['index', 'customer', 'cashier', 'kitchen', 'waiter', 'owner']:
    p = ROOT / f'{name}.html'
    s = p.read_text(encoding='utf8')
    # data.js must load before the branding script below reads window.SALAS_RESTAURANT
    if LOADER in s and s.index(LOADER) > s.index('<div id="intro">'):
        s = s.replace(LOADER, '')
    s = patch(s, '<div id="intro">', LOADER + '<div id="intro">', name=f'{name} loader')
    s = patch(s, '<main id="main">', BRANDING + '<main id="main">', name=f'{name} branding')
    # the intro is Almarsam's; with a restaurant it is gone, so do not wait for it
    # a tab that replays the restaurant's intro
    s = patch(s, "// the guest's link carries the table's key",
              "if (R) VIEWS.intro = { label: 'الأنميشن', src: 'restaurants/intro.html?r=' + encodeURIComponent(R.slug) }\n// the guest's link carries the table's key", name=f'{name} intro tab')
    # keep ?r= on the "open alone" links
    s = patch(s, "a.href = 'customer.html?b=test&t=05' + (liveKey ? '&k=' + liveKey : '')",
              "a.href = withR('customer.html?b=test&t=05' + (liveKey ? '&k=' + liveKey : ''))", name=f'{name} link1')
    s = patch(s, ": PAGES[k]\n", ": (PAGES[k] && withR(PAGES[k]))\n", name=f'{name} link2')
    s = patch(s, "const href = client ? 'customer.html?b=test&t=05' + (liveKey ? '&k=' + liveKey : '')",
              "const href = client ? withR('customer.html?b=test&t=05' + (liveKey ? '&k=' + liveKey : ''))", name=f'{name} link3')
    s = patch(s, "document.title = v.label + ' · المرسم'", "document.title = v.label + ' · ' + (R ? R.brand.nameAr : 'المرسم')", name=f'{name} solo title')
    p.write_text(s, encoding='utf8')

# intro.html: inside a restaurant's pages, Almarsam's intro hands over to the restaurant's own
p = ROOT / 'intro.html'
s = p.read_text(encoding='utf8')
s = patch(s, '<!doctype html><html><head>', '<!doctype html><html><head>' + '<script>try{var X=window.top.SALAS_RESTAURANT;if(X&&/^[a-z0-9-]+$/.test(X.slug))location.replace("restaurants/intro.html?r="+X.slug+location.hash)}catch(e){}</script>', name='intro handover')
p.write_text(s, encoding='utf8')

print('patched')
