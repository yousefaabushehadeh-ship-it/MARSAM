// Checks one restaurant's version without a browser: runs salas-server.js in Node with small stubs
// and prints the menu, branch and brand it seeds.   node tools/check-restaurant.cjs <slug>
// (no slug = Almarsam)
const fs = require('fs'), path = require('path'), vm = require('vm')
const root = path.resolve(__dirname, '..'), slug = process.argv[2] || ''
const ctx = { console, setTimeout, clearTimeout, setInterval: () => 0, clearInterval() {}, URL, URLSearchParams, TextEncoder, TextDecoder, Request, Response, Headers, Blob, crypto: globalThis.crypto, atob, btoa, Uint8Array, ArrayBuffer, Promise, structuredClone, queueMicrotask, performance, WebAssembly }
ctx.window = ctx; ctx.self = ctx; ctx.globalThis = ctx
ctx.location = { href: 'http://localhost/index.html' + (slug ? '?r=' + slug : ''), origin: 'http://localhost', pathname: '/index.html', search: slug ? '?r=' + slug : '' }
ctx.navigator = {}
ctx.addEventListener = () => {}
ctx.document = { addEventListener() {}, createElement: () => ({}), querySelectorAll: () => [] }
ctx.fetch = async (u) => { const p = path.join(root, String(u).replace('http://localhost/', '').split('?')[0]); try { const d = fs.readFileSync(p); return new Response(d, { status: 200 }) } catch { return new Response('', { status: 404 }) } }
ctx.URL.createObjectURL = () => 'blob:x'; ctx.URL.revokeObjectURL = () => {}
vm.createContext(ctx)
if (slug) vm.runInContext(fs.readFileSync(path.join(root, 'restaurants', slug, 'data.js'), 'utf8'), ctx)
vm.runInContext(fs.readFileSync(path.join(root, 'salas-server.js'), 'utf8'), ctx)
;(async () => {
  await ctx.SALAS_START(false)
  const get = async (p, tok) => { const r = await ctx.SALAS.fetch(p, tok ? { headers: { Authorization: 'Bearer ' + tok } } : {}, p); const t = await r.text(); try { return JSON.parse(t) } catch { return t } }
  const menu = await get('/api/menu')
  const cfg = await get('/api/admin/settings', 'dev-owner-token')
  const branch = await get('/api/branch', 'dev-staff-token')
  const cats = (menu.categories || menu.menu?.categories || [])
  console.log('== ' + (slug || 'almarsam'))
  console.log('menu:', cats.map(c => c.ar + ' ' + c.items.length).join(' | ') || JSON.stringify(menu).slice(0, 300))
  console.log('first item:', JSON.stringify(cats[0]?.items[0]))
  console.log('config brand:', JSON.stringify(cfg.brand || cfg).slice(0, 400))
  console.log('branch:', JSON.stringify(branch).slice(0, 200))
  console.log('emblem:', ctx.SALAS.media('emblem.png'), 'hero:', ctx.SALAS.media((slug || 'almarsam') + '-hero.jpg'), 'slug:', ctx.SALAS.restaurant)
  process.exit(0)
})().catch(e => { console.error('FAIL', e); process.exit(1) })
