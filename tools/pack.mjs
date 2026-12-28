// world.bin (raw, quantised) -> world.mz : vertex-cache order, meshopt codecs, gzip. The page unpacks it with DecompressionStream + meshopt_decoder
import fs from 'fs'; import zlib from 'zlib'; import { MeshoptEncoder as E } from 'meshoptimizer';
const dir = process.argv[2] || 'public/assets'; await E.ready; const raw = fs.readFileSync(`${dir}/world.bin`), man = JSON.parse(fs.readFileSync(`${dir}/world.raw.json`)); const out = []; let off = 0; const sz = { uint16: 2, int16: 2, int8: 1, uint8: 1, uint32: 4, float32: 4 };
for (const e of man.meshes) {
  const ix = e.a.idx, idx = new Uint32Array(raw.buffer.slice(raw.byteOffset + ix.off, raw.byteOffset + ix.off + ix.len)); const [remap, unique] = E.reorderMesh(idx, true, true);
  for (const [k, a] of Object.entries(e.a)) { let src = new Uint8Array(raw.buffer, raw.byteOffset + a.off, a.len), enc, st; if (k === 'idx') { enc = E.encodeIndexBuffer(new Uint8Array(idx.buffer), idx.length, 4); a.count = idx.length; a.st = 4; } else { st = sz[a.t] * a.n; const dst = new Uint8Array(unique * st); for (let i = 0; i < remap.length; i++) if (remap[i] !== 0xffffffff) dst.set(src.subarray(i * st, i * st + st), remap[i] * st); enc = E.encodeVertexBuffer(dst, unique, st); a.count = unique; a.st = st; } a.off = off; a.len = enc.length; out.push(enc); off += enc.length; }
  e.nv = unique;
}
const buf = zlib.gzipSync(Buffer.concat(out.map(x => Buffer.from(x))), { level: 9 }); fs.writeFileSync(`${dir}/world.mz`, buf); fs.writeFileSync(`${dir}/world.json`, JSON.stringify(man)); console.log('packed', (raw.length / 1e6).toFixed(1), '->', (buf.length / 1e6).toFixed(1), 'MB', man.meshes.length, 'meshes');
