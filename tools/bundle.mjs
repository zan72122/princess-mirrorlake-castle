import { build } from 'esbuild';
await build({ entryPoints: ['src/main.js'], bundle: true, format: 'esm', minify: true, target: 'es2022', outfile: 'public/app.js', logLevel: 'error' });
console.log('bundled');
