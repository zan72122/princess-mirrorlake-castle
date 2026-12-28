/** small synthesised sound set: lapping water, glass bells, one great bell, morning birds. Starts only after a user gesture. */
const S = [392, 440, 493.88, 587.33, 659.25, 783.99, 987.77];
export class Sound {
  constructor() { this.on = true; }
  start() {
    if (this.c) return; const A = window.AudioContext || window.webkitAudioContext; if (!A) return; const c = this.c = new A(); this.m = c.createGain(); this.m.gain.value = this.on ? .5 : 0; const d = c.createDelay(1.5), f = c.createGain(), l = c.createBiquadFilter(); d.delayTime.value = .47; f.gain.value = .42; l.type = 'lowpass'; l.frequency.value = 2200; this.wet = c.createGain(); this.wet.gain.value = .7; this.wet.connect(d); d.connect(l); l.connect(f); f.connect(d); l.connect(this.m); this.m.connect(c.destination);
    const n = c.createBuffer(1, c.sampleRate * 5, c.sampleRate), x = n.getChannelData(0); let b = 0; for (let i = 0; i < x.length; i++) { b = b * .97 + (Math.random() * 2 - 1) * .03; x[i] = b * 5 * Math.min(1, i / 9000, (x.length - i) / 9000); }
    const loop = (freq, q, vol, rate) => { const s = c.createBufferSource(), bp = c.createBiquadFilter(), g = c.createGain(), lfo = c.createOscillator(), lg = c.createGain(); s.buffer = n; s.loop = true; bp.type = 'bandpass'; bp.frequency.value = freq; bp.Q.value = q; g.gain.value = vol; lfo.frequency.value = rate; lg.gain.value = vol * .5; lfo.connect(lg); lg.connect(g.gain); lfo.start(); s.connect(bp); bp.connect(g); g.connect(this.m); s.start(); return g; };
    loop(300, .5, .035, .11); loop(900, 1.2, .012, .27); this.glide = loop(1500, .7, 0, .5);
  }
  enable(v) { this.on = v; if (this.c) this.m.gain.setTargetAtTime(v ? .5 : 0, this.c.currentTime, .1); }
  move(k) { if (this.c) this.glide.gain.setTargetAtTime(k * .10, this.c.currentTime, .25); }
  bell(f, t = 0, v = .2, len = 2.4, parts = [[1, 1], [2.756, .42], [5.404, .18]]) { if (!this.c) return; const c = this.c, T = c.currentTime + t; parts.forEach(([k, a], i) => { if (f * k > 9000) return; const o = c.createOscillator(), g = c.createGain(); o.frequency.value = f * k; g.gain.setValueAtTime(0, T); g.gain.linearRampToValueAtTime(v * a, T + .006); g.gain.exponentialRampToValueAtTime(.0001, T + len / (1 + i * .8)); o.connect(g); g.connect(this.m); g.connect(this.wet); o.start(T); o.stop(T + len); }); }
  chime(n) { const f = S[(n - 1) % 7]; this.bell(f, 0, .15); this.bell(f * 1.5, .10, .06); for (let i = 0; i < 6; i++) this.bell(f * [2, 2.5, 3, 4, 3, 5][i], 1.6 + i * .34, .022, 1.4); }
  tower(n = 5) { for (let i = 0; i < n; i++) { this.bell(130.8, i * 2.1, .17, 5.5, [[.5, .5], [1, 1], [1.19, .55], [1.5, .3], [2, .45], [2.74, .16]]); if (i % 2) this.bell(196, i * 2.1 + .9, .09, 4, [[.5, .4], [1, 1], [1.2, .5], [2, .4]]); } }
  finale() { [392, 493.88, 587.33, 783.99, 987.77, 1174.66, 1567.98].forEach((f, i) => this.bell(f, i * .16, .09, 3.6)); this.tower(); this.birds(7); }
  birds(t0 = 0) { if (!this.c) return; const c = this.c; for (let i = 0; i < 26; i++) { const T = c.currentTime + t0 + i * .5 + Math.random() * .4, o = c.createOscillator(), g = c.createGain(), f = 2300 + Math.random() * 1500; o.frequency.setValueAtTime(f, T); o.frequency.exponentialRampToValueAtTime(f * (1.2 + Math.random() * .3), T + .05); o.frequency.exponentialRampToValueAtTime(f * .85, T + .13); g.gain.setValueAtTime(0, T); g.gain.linearRampToValueAtTime(.018, T + .02); g.gain.exponentialRampToValueAtTime(.0001, T + .16); o.connect(g); g.connect(this.wet); g.connect(this.m); o.start(T); o.stop(T + .2); } }
}
