// node tools/shoot.mjs <outdir> <view,view|all> [w] [h] [--depth] [--over '{"pos":..}'] [--jpg] [--q=high] : headless, SwiftShader, deterministic
import { createRequire } from 'module'; import http from 'http'; import fs from 'fs'; import path from 'path';
const { chromium } = createRequire('/home/user/x.js')('playwright'); const a = process.argv.slice(2), flags = a.filter(x => x.startsWith('--')), pos = a.filter(x => !x.startsWith('--'));
const [out, list, w = 1920, h = 1080] = pos; const opt = n => { const f = flags.find(x => x.startsWith('--' + n)); return f ? (f.split('=').slice(1).join('=') || true) : null; };
const root = path.resolve(process.env.PUB || 'public'), mime = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.webp': 'image/webp', '.png': 'image/png' };
const srv = http.createServer((q, s) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html')); fs.readFile(f, (e, d) => { if (e) { s.writeHead(404); s.end(); return; } s.writeHead(200, { 'content-type': mime[path.extname(f)] || 'application/octet-stream' }); s.end(d); }); }).listen(0);
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: +w, height: +h } }); p.setDefaultTimeout(400000);
p.on('console', m => { const t = m.text(); if (!/GPU stall|GL_CLOSE_PATH/.test(t) && ['error', 'warning'].includes(m.type())) console.log('PAGE', t.slice(0, 1500)); }); p.on('pageerror', e => console.log('ERR', e.stack.slice(0, 800)));
let t = Date.now(); await p.goto(`http://localhost:${srv.address().port}/?cap&w=${w}&h=${h}&q=${opt('q') || 'high'}`); await p.waitForFunction('window.ready', null, { timeout: 400000 }); console.log('load', Date.now() - t, 'ms');
fs.mkdirSync(out, { recursive: true }); const V = opt('views') ? (0, eval)('(' + fs.readFileSync(opt('views'), 'utf8') + ')') : null, names = V ? Object.keys(V) : list === 'all' ? await p.evaluate('Object.keys(__app.VIEWS)') : list.split(',');
if (opt('js')) await p.evaluate(opt('js'));
for (const n of names) {
  t = Date.now(); const base = V ? V[n].base || 'hero' : n, over = V ? V[n] : JSON.parse(opt('over') || '{}'); const i = await p.evaluate(([n, o]) => window.__app.shot(n, o), [base, over]);
  const url = await p.evaluate(j => document.getElementById('view').toDataURL(j ? 'image/jpeg' : 'image/png', .9), !!opt('jpg')); fs.writeFileSync(`${out}/${n}.${opt('jpg') ? 'jpg' : 'png'}`, Buffer.from(url.split(',')[1], 'base64')); console.log(n, Date.now() - t, 'ms', JSON.stringify(i));
  if (opt('depth')) { const rf = `${out}/depth_range.json`, R = fs.existsSync(rf) ? JSON.parse(fs.readFileSync(rf)) : (opt('range') ? JSON.parse(fs.readFileSync(opt('range'))) : {}); const d = await p.evaluate(([n, r]) => window.__app.depth(n, r), [n, R[n] || null]); fs.writeFileSync(`${out}/${n}_depth.png`, Buffer.from(d.png, 'base64')); R[n] = d.range; fs.writeFileSync(rf, JSON.stringify(R)); console.log('  depth range', d.range); }
}
await b.close(); srv.close();
