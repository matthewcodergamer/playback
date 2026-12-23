// LookField: a free camera around Lucia at the window, and one unbroken walk from there to Zoey.
//
// The camera is a yaw/pitch the LOOK stick turns with acceleration; there are no clips to join. Around the
// window ~200 views of the same take are placed at their measured camera angle (pipeline/lookfield). Every
// frame the GPU takes the three views around the current angle, moves each one along its measured motion
// field to exactly that angle, and blends them. Small copies of all views stay in memory, so a view that is
// still being decoded is softer for a moment and never missing.
//
// The rest of the cell is a small map (data/lookfield.json, "cell"): places where Lucia can stand, and the ways
// between them. A way plays while MOVE is held; let go and she finishes her step to the next place, where she and
// everyone around her keep moving. Which way she takes depends on where the stick points and where the camera
// looks. At the table and beside Yolanda LOOK turns the camera through the whole room; elsewhere it leans.
// Talks, answers and the guard are scripted moments and play through once they have started.
import { bus } from '../core/bus.js';
import { metrics } from '../core/metrics.js';

const VS = `#version 300 es
in vec2 p; out vec2 uv; uniform vec4 view;
void main(){ uv = vec2(p.x, 1.0 - p.y); vec2 s = view.xy + p * view.zw; gl_Position = vec4(s * 2.0 - 1.0, 0.0, 1.0); }`;
const FS = `#version 300 es
precision highp float; precision highp sampler2DArray; in vec2 uv; out vec4 o;
uniform sampler2DArray lo, field, mask, sway; uniform sampler2D h0, h1, h2, yard;
uniform vec3 layer, w, ready, el, es; uniform vec4 loopT, yardT, yardRect, yardGrid; uniform vec2 swayScale; uniform float life; uniform mat3 toHub; uniform vec2 foc;
const vec2 PX = vec2(1.0 / 960.0, 1.0 / 540.0);
vec3 yardAt(float i, vec2 c) { vec2 g = vec2(mod(i, yardGrid.x), floor(i / yardGrid.x)); return texture(yard, (g + clamp(c, 0.004, 0.996)) / yardGrid.xy).rgb - 128.0 / 255.0; }
void main(){
  vec2 d01 = texture(field, vec3(uv, el.x)).rg * es.x, d12 = texture(field, vec3(uv, el.y)).rg * es.y, d02 = texture(field, vec3(uv, el.z)).rg * es.z;
  vec2 a = uv + (w.y * d01 + w.z * d02) * PX, b = uv + (-w.x * d01 + w.z * d12) * PX, c = uv + (-w.x * d02 - w.y * d12) * PX;
  vec2 m = w.x * texture(mask, vec3(a, layer.x)).rg + w.y * texture(mask, vec3(b, layer.y)).rg + w.z * texture(mask, vec3(c, layer.z)).rg;
  vec2 s = mix(texture(sway, vec3(uv, loopT.x)).rg, texture(sway, vec3(uv, loopT.y)).rg, loopT.z) * swayScale * m.r * life * PX;
  a -= s; b -= s; c -= s;
  vec3 ca = mix(texture(lo, vec3(a, layer.x)).rgb, texture(h0, a).rgb, ready.x), cb = mix(texture(lo, vec3(b, layer.y)).rgb, texture(h1, b).rgb, ready.y),
       cc = mix(texture(lo, vec3(c, layer.z)).rgb, texture(h2, c).rgb, ready.z);
  vec3 k = pow(max(w, 0.0), vec3(2.2)); k /= k.x + k.y + k.z;            // position uses the exact weights; colour favours the nearest view, so far detail stays crisp
  vec3 col = k.x * ca + k.y * cb + k.z * cc;
  vec3 r = toHub * vec3((uv - 0.5) / foc, 1.0); vec2 y = ((r.xy / r.z) * foc + 0.5 - yardRect.xy) / yardRect.zw;
  if (life > 0.0 && m.g > 0.01 && y.x > 0.0 && y.y > 0.0 && y.x < 1.0 && y.y < 1.0)
    col += mix(yardAt(yardT.x, y), yardAt(yardT.y, y), yardT.z) * yardGrid.z * yardT.w * m.g * life;
  o = vec4(col, 1.0);
}`;
const FV = `#version 300 es
precision highp float; in vec2 uv; out vec4 o; uniform sampler2D v, st; uniform vec3 pan; uniform float k;
void main(){ vec2 u = 0.5 + (uv - 0.5) / pan.z + pan.xy; vec3 c = texture(v, u).rgb; if (k > 0.0) c = mix(c, texture(st, u).rgb, k); o = vec4(c, 1.0); }`;

// a hair under opaque: the browser then keeps drawing what lies underneath, so the hand-over never shows an unpainted (black) layer
const SHOW = 0.996;
// A look-around strip: neighbouring views of one camera turn, moved along their motion field and blended.
const FL = `#version 300 es
precision highp float; precision highp sampler2DArray; in vec2 uv; out vec4 o;
uniform sampler2DArray lo, field, mask, sway; uniform sampler2D h0, h1; uniform vec2 layer, ready, swayScale; uniform float w, el, es, alpha; uniform vec4 t0, t1; uniform vec3 pan;
const vec2 PX = vec2(1.0 / 960.0, 1.0 / 540.0);
vec2 sw(vec4 t, vec2 u) { return mix(texture(sway, vec3(u, t.x)).rg, texture(sway, vec3(u, t.y)).rg, t.z) * swayScale; }
void main(){
  vec2 u = 0.5 + (uv - 0.5) / pan.z + pan.xy, d = texture(field, vec3(u, el)).rg * es * PX, a = u + w * d, b = u - (1.0 - w) * d;
  vec2 m = mix(texture(mask, vec3(a, layer.x)).rg, texture(mask, vec3(b, layer.y)).rg, w);
  vec2 s = (sw(t0, u) * m.r * 0.8 + sw(t1, vec2(0.25, 0.35)) * m.g * 0.45) * PX; a -= s; b -= s;       // Lucia and the others each keep their own rhythm
  vec3 ca = mix(texture(lo, vec3(a, layer.x)).rgb, texture(h0, a).rgb, ready.x), cb = mix(texture(lo, vec3(b, layer.y)).rgb, texture(h1, b).rgb, ready.y);
  float k = w * w * (3.0 - 2.0 * w); o = vec4(mix(ca, cb, k), alpha);
}`;
const HI = 18, clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const rotMat = ([x, y, z]) => {       // rotation vector -> row-major 3x3
  const t = Math.hypot(x, y, z); if (t < 1e-9) return [1, 0, 0, 0, 1, 0, 0, 0, 1];
  const c = Math.cos(t), s = Math.sin(t), k = 1 - c; x /= t; y /= t; z /= t;
  return [c + x * x * k, x * y * k - z * s, x * z * k + y * s, y * x * k + z * s, c + y * y * k, y * z * k - x * s, z * x * k - y * s, z * y * k + x * s, c + z * z * k];
};
const gunzip = async part => new Uint8Array(await new Response(part.stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());

export class LookField {
  constructor(root, def) {
    this.def = def; this.canvas = document.createElement('canvas'); this.canvas.className = 'composite lookfield'; root.appendChild(this.canvas);
    const gl = this.gl = this.canvas.getContext('webgl2', { alpha: false, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
    this.supported = !!gl && typeof DecompressionStream === 'function' && typeof createImageBitmap === 'function' && gl.getParameter(gl.MAX_ARRAY_TEXTURE_LAYERS) >= 1024;
    this.active = false; this.mode = 'look'; this.yaw = def.start[0]; this.pitch = def.start[1]; this.vy = this.vp = 0; this.stick = { ls: { x: 0, y: 0, m: 0 }, rs: { x: 0, y: 0, m: 0 } };
    this.strips = {}; this.strip = null; this.life = 1; this.rate = 0; this.pan = { x: 0, y: 0, vx: 0, vy: 0, z: 1 }; this.stats = { frames: 0, slow: 0, soft: 0 };
    const v = this.video = document.createElement('video'); v.muted = true; v.playsInline = true; v.preload = 'auto'; v.disablePictureInPicture = true; v.setAttribute('playsinline', ''); v.className = 'composite-src'; root.appendChild(v);
    const q = this.still = document.createElement('video'); q.muted = true; q.loop = true; q.playsInline = true; q.preload = 'auto'; q.disablePictureInPicture = true; q.setAttribute('playsinline', ''); q.className = 'composite-src'; root.appendChild(q);
    bus.on('input-frame', st => { this.stick = st; });
    bus.on('look-answer', id => this.answer(id)); bus.on('button', b => { if (b.kind === 'press' && this.asking) this.answer(this.asking.find(a => a.btn === b.button)?.id); });
    this.canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); this.supported = this.ready = false; metrics.push('decoderErrors', { kind: 'lookfield', msg: 'context lost' }); if (this.active) { this.stop(0); this.onFail?.(); } });
  }
  get variants() { return this.def.files; }

  // urls: { core, views, walk } blob URLs from the asset loader
  prepare(urls) { return this.loading ||= this.load(urls).catch(e => { this.supported = false; metrics.push('decoderErrors', { kind: 'lookfield', msg: String(e) }); throw e; }); }
  async load(urls) {
    const t0 = performance.now(), gl = this.gl;
    const core = await (await fetch(urls.core)).blob(), n = new DataView(await core.slice(0, 4).arrayBuffer()).getUint32(0, true);
    const h = this.h = JSON.parse(await core.slice(4, 4 + n).text()), seg = k => core.slice(4 + n + h.seg[k][0], 4 + n + h.seg[k][0] + h.seg[k][1]);
    const sh = (t, s) => { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) throw new Error('shader: ' + gl.getShaderInfoLog(x)); return x; };
    const prog = fs => { const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, fs)); gl.bindAttribLocation(p, 0, 'p'); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('link'); const u = {}; for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const a = gl.getActiveUniform(p, i); u[a.name] = gl.getUniformLocation(p, a.name); } return { p, u }; };
    this.pl = prog(FS); this.pv = prog(FV); this.ps = prog(FL);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    const [edges, masks, sway] = await Promise.all(['edges', 'masks', 'sway'].map(k => gunzip(seg(k))));
    const arr = (fmt, w, hh, layers, data) => { const t = this.tex(gl.TEXTURE_2D_ARRAY); gl.texStorage3D(gl.TEXTURE_2D_ARRAY, 1, fmt, w, hh, layers); if (data) gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, 0, w, hh, layers, gl.RG, data.constructor === Int8Array ? gl.BYTE : gl.UNSIGNED_BYTE, data); return t; };
    const i8 = a => new Int8Array(a.buffer);
    this.tField = arr(gl.RG8_SNORM, h.field[0], h.field[1], h.edges.length, i8(edges)); this.tMask = arr(gl.RG8, h.mask[0], h.mask[1], h.views, masks);
    this.tSway = arr(gl.RG8_SNORM, h.loop.sway[0], h.loop.sway[1], h.loop.n, i8(sway));
    const yard = await createImageBitmap(new Blob([seg('yard')], { type: 'image/jpeg' })); this.tYard = this.tex(gl.TEXTURE_2D); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, yard);
    this.tLo = arr(gl.RGBA8, h.lo_size[0], h.lo_size[1], h.views); const lo = seg('lo');
    for (let i = 0; i < h.views; i += 12) {
      const b = await Promise.all(Array.from({ length: Math.min(12, h.views - i) }, (_, k) => createImageBitmap(lo.slice(h.lo_index[i + k], h.lo_index[i + k + 1], 'image/jpeg'))));
      gl.bindTexture(gl.TEXTURE_2D_ARRAY, this.tLo); b.forEach((x, k) => { gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, i + k, h.lo_size[0], h.lo_size[1], 1, gl.RGBA, gl.UNSIGNED_BYTE, x); x.close?.(); });
    }
    this.hi = Array.from({ length: HI }, () => { const t = this.tex(gl.TEXTURE_2D); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, h.size[0], h.size[1]); return { t, view: -1, used: 0, a: 0 }; });
    this.slot = new Map(); this.pending = new Map(); this.inbox = [];
    this.tVid = this.tex(gl.TEXTURE_2D); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([0, 0, 0, 255]));
    this.tStill = this.tex(gl.TEXTURE_2D); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([0, 0, 0, 255])); this.urls = urls;
    this.rot = h.rot.map(rotMat);
    this.edge = new Map(h.edges.map(([a, b, s], i) => [a + '|' + b, [i, s * 127]]));    // snorm: 127 -> 1.0
    const cnt = new Map(); for (const t of h.tri) for (const [a, b] of [[0, 1], [1, 2], [0, 2]]) { const k = [t[a], t[b]].sort((x, y) => x - y).join('|'); cnt.set(k, (cnt.get(k) || 0) + 1); }
    this.rim = [...cnt].filter(([, c]) => c === 1).map(([k]) => k.split('|').map(Number));
    const packs = { '': await (await fetch(urls.views)).blob() };
    for (const id of this.def.cell.strips) { this.strips[id] = await this.loadStrip(id, urls[id + '_core'], arr, i8); packs[id] = await (await fetch(urls[id + '_views'])).blob(); }
    this.workers = [0, 1].map(() => { const w = new Worker('js/media/view-worker.js'); w.postMessage({ packs }); w.busy = 0; w.onmessage = ({ data }) => { w.busy--; if (data.bmp) this.inbox.push(data); else this.pending.delete(data.id); }; return w; });
    // the walk: decode its first frame now (iOS decodes only after play())
    const v = this.video; v.src = urls.cell; v.load();
    await new Promise(res => { v.addEventListener('loadeddata', res, { once: true }); setTimeout(() => { if (v.readyState < 2) v.play().then(() => { if (this.mode === 'look') v.pause(); }, () => {}); }, 250); setTimeout(res, 8000); });
    this.ready = true; metrics.push('startup', { kind: 'lookfield', ms: Math.round(performance.now() - t0) });
  }
  async loadStrip(id, url, arr, i8) {
    const gl = this.gl, core = await (await fetch(url)).blob(), n = new DataView(await core.slice(0, 4).arrayBuffer()).getUint32(0, true), h = JSON.parse(await core.slice(4, 4 + n).text());
    const seg = k => core.slice(4 + n + h.seg[k][0], 4 + n + h.seg[k][0] + h.seg[k][1]), [e, m] = await Promise.all([gunzip(seg('edges')), gunzip(seg('masks'))]), S = { id, h };
    S.field = arr(gl.RG8_SNORM, h.field[0], h.field[1], h.edges.length, i8(e)); S.mask = arr(gl.RG8, h.mask[0], h.mask[1], h.views, m); S.lo = arr(gl.RGBA8, h.lo_size[0], h.lo_size[1], h.views); const lo = seg('lo');
    const b = await Promise.all(Array.from({ length: h.views }, (_, k) => createImageBitmap(lo.slice(h.lo_index[k], h.lo_index[k + 1], 'image/jpeg'))));
    gl.bindTexture(gl.TEXTURE_2D_ARRAY, S.lo); b.forEach((x, k) => { gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, k, h.lo_size[0], h.lo_size[1], 1, gl.RGBA, gl.UNSIGNED_BYTE, x); x.close?.(); }); return S;
  }
  tex(target) { const gl = this.gl, t = gl.createTexture(); gl.bindTexture(target, t); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(target, k, v); return t; }
  bless() { const v = this.video; if (this.active || !v.src) return; this.still.play().then(() => { if (!this.idling) this.still.pause(); }, () => {}); v.play().then(() => { if (this.mode === 'look') v.pause(); }, () => {}); }

  // --- camera geometry ---
  locate(x, y) {                                  // triangle and weights around an angle, or null outside the covered area
    const { pts, tri } = this.h;
    for (let n = 0; n < tri.length; n++) {
      const i = (n + (this.last || 0)) % tri.length, [a, b, c] = tri[i], A = pts[a], B = pts[b], C = pts[c];
      const d = (B[0] - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (B[1] - A[1]);
      const u = ((x - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (y - A[1])) / d, v = ((B[0] - A[0]) * (y - A[1]) - (x - A[0]) * (B[1] - A[1])) / d;
      if (u >= -1e-4 && v >= -1e-4 && u + v <= 1 + 1e-4) { const w = [1 - u - v, u, v].map(k => Math.max(0, k)), n1 = w[0] + w[1] + w[2]; this.last = i; return { v: [A[2], B[2], C[2]], w: w.map(k => k / n1) }; }   // never negative: the shader takes powers of these
    }
    return null;
  }
  hold(x, y) {                                    // nearest covered angle: the camera slides along the edge
    if (this.locate(x, y)) return [x, y];
    let best = null, bd = Infinity;
    for (const [i, j] of this.rim) {
      const A = this.h.pts[i], B = this.h.pts[j], ex = B[0] - A[0], ey = B[1] - A[1], t = clamp(((x - A[0]) * ex + (y - A[1]) * ey) / (ex * ex + ey * ey), 0.001, 0.999);
      const px = A[0] + t * ex, py = A[1] + t * ey, d = (px - x) ** 2 + (py - y) ** 2; if (d < bd) { bd = d; best = [px, py]; }
    }
    return best;
  }

  // --- life cycle ---
  // from: 'cut' (start of play) or 'cinematic' (the opening ends on the hub framing: hand over from there)
  start({ from = 'cut', at = 'window' } = {}) {
    if (!this.ready) return false;
    const [sy, sp] = this.def.start; this.vy = this.vp = 0; this.rate = 0; this.life = 1; this.done = false; this.said = -1; this.pan = { x: 0, y: 0, vx: 0, vy: 0, z: 1 };
    this.idling = this.seeking = false; this.go = null; this.mix = 0; this.strip = null; this.ask(null); this.used = new Set(); this.hurry = 0; const N = this.def.cell.nodes[at];
    if (N) { this.mode = 'walk'; this.seg = N.seg; this.video.currentTime = N.t; this.gotFrame = false; this.watch(); this.stand(at); }
    else { this.mode = 'look'; this.seg = this.def.cell.first; this.cue(this.ahead(0)?.node); this.video.pause(); if (this.video.currentTime > 0.001) this.video.currentTime = 0; [this.yaw, this.pitch] = from === 'cinematic' ? [0, 0] : [sy, sp]; this.glide = from === 'cinematic' ? { t: -0.25, d: 1.1, a: [0, 0], b: [sy, sp] } : null; }
    this.active = true; this.paused = this.ending = false; this.prev = performance.now(); cancelAnimationFrame(this.raf);
    const c = this.canvas; c.style.transition = 'none'; c.style.opacity = from === 'cinematic' ? 0 : SHOW; c.style.zIndex = 6;
    this.frame(this.prev); if (from === 'cinematic') { void c.offsetWidth; c.style.transition = 'opacity 260ms linear'; c.style.opacity = SHOW; }
    return true;
  }
  stop(fade = 120, wait = 0) {                     // wait: keep the last picture up until the clip underneath is surely painted
    if (!this.active) return; this.active = false; cancelAnimationFrame(this.raf); this.video.pause(); this.still.pause(); this.hush();
    const c = this.canvas; c.style.transition = fade ? `opacity ${fade}ms linear ${wait}ms` : 'none'; c.style.opacity = 0; setTimeout(() => { if (!this.active) c.style.zIndex = 0; }, fade + wait + 20);
  }
  pause() { this.paused = true; this.video.pause(); this.still.pause(); this.hush(); }
  resume() { if (this.ending) return; this.paused = false; this.prev = performance.now(); if (this.idling) this.still.play().catch(() => {}); }

  frame(now) {
    if (!this.active) return; this.raf = requestAnimationFrame(t => this.frame(t));
    const raw = now - this.prev, dt = clamp(raw / 1000, 0, 0.05); this.prev = now;
    if (!this.paused) { this.stats.frames++; if (raw > 34) this.stats.slow++; this.pace(raw); this.mode === 'look' ? this.turn(dt) : this.walk(dt, now); }
    if (this.mode === 'look' || (!this.gotFrame && !this.place)) this.drawLook(now, dt); else if (this.gotFrame) { this.drawWalk(); if (this.strip?.on > 0) this.drawStrip(now, dt); }
  }
  // slower devices: draw fewer pixels rather than fewer frames
  pace(ms) {
    const q = this.q ||= { n: 0, t: 0 }; if (ms > 400) return; q.t += ms; if (++q.n < 45) return;
const avg = q.t / q.n, low = devicePixelRatio >= 2 ? 0.5 : 0.7; this.res ||= 1;
    if (avg > 23 && this.res > low) { this.res = Math.max(low, this.res * 0.8); q.good = 0; q.drops = (q.drops || 0) + 1; }
    else if (avg < 18 && this.res < 1 && q.drops < 4 && ++q.good >= 6) { this.res = Math.min(1, this.res / 0.8); q.good = 0; }   // a hiccup while loading must not cost sharpness for good
    q.n = q.t = 0;
  }
  turn(dt) {
    const { rs, ls } = this.stick;
    if (this.glide) {                             // hand-over from the cinematic; any LOOK input takes over at once
      const g = this.glide; g.t += dt; if (rs.m > 0.05 || ls.m > 0.4) this.glide = null;
      else { const u = clamp(g.t / g.d, 0, 1), e = u * u * u * (u * (6 * u - 15) + 10); [this.yaw, this.pitch] = this.hold(g.a[0] + (g.b[0] - g.a[0]) * e, g.a[1] + (g.b[1] - g.a[1]) * e); if (u >= 1) this.glide = null; return; }
    }
    let ty, tp, tau = 0.085;
    if (ls.m > 0.4) {                             // MOVE: swing to the angle where Lucia turns from the window, then she goes
      const end = this.def.walk.from, via = this.via(), [py, pp] = via || end, ey = py - this.yaw, ep = pp - this.pitch, d = Math.hypot(ey, ep);
      if (!this.leaving) { this.leaving = true; bus.emit('look-leave', {}); }
      if (!via && d < 0.25) { this.vy = this.vp = 0; this.yaw = py; this.pitch = pp; return this.beginWalk(); }
      const sp = via ? 115 : Math.min(115, 14 + d * 9); ty = ey / d * sp; tp = ep / d * sp; tau = 0.05;
      if (!via && d < sp * dt) { this.yaw = py; this.pitch = pp; this.vy = this.vp = 0; return; }
    } else {
      this.leaving = false; const k = rs.m ? Math.pow(rs.m, 0.35) : 0; ty = rs.x * k * this.def.speed[0]; tp = -rs.y * k * this.def.speed[1]; if (rs.m < 0.02) tau = 0.07;
    }
    const f = 1 - Math.exp(-dt / tau); this.vy += (ty - this.vy) * f; this.vp += (tp - this.vp) * f;
    if (Math.abs(this.vy) < 0.05 && !ty) this.vy = 0; if (Math.abs(this.vp) < 0.05 && !tp) this.vp = 0;
    if (!this.vy && !this.vp) return;
    const x = this.yaw + this.vy * dt, y = this.pitch + this.vp * dt, [nx, ny] = this.hold(x, y);
    if (dt > 0 && (nx !== x || ny !== y)) { this.vy = clamp((nx - this.yaw) / dt, -200, 200) * 0.8; this.vp = clamp((ny - this.pitch) / dt, -200, 200) * 0.8; }   // slide, do not push through
    this.yaw = nx; this.pitch = ny;
  }

  // the covered angles are not a convex shape: from the far left the way back leads below the notch
  via() { for (const [x, y, px, py] of this.def.walk.via || []) if (this.yaw < x && this.pitch > y) return [px ?? this.yaw, py]; return null; }

  // --- the walk ---
  beginWalk() { this.mode = 'walk'; this.seg = this.def.cell.first; this.place = null; this.gotFrame = false; this.rate = 0.75; this.leaving = false; this.said = -1; this.video.playbackRate = 1; this.watch(); this.video.play().catch(() => {}); bus.emit('look-walk', {}); }
  watch() {
    const v = this.video;
    if (v.requestVideoFrameCallback) { const cb = () => { if (this.mode !== 'walk') return; this.gotFrame = this.fresh = true; this.waitRail = false; v.requestVideoFrameCallback(cb); }; v.requestVideoFrameCallback(cb); }
    else this.poll = true;
  }
  walk(dt, now) {
    const v = this.video, C = this.def.cell, t = v.currentTime, { ls, rs } = this.stick; if (this.poll && v.readyState >= 2) { this.gotFrame = this.fresh = true; if (t !== this.lastT) this.waitRail = false; this.lastT = t; }
    const node = this.place && C.nodes[this.place], turns = !!node?.strip;
    // where the room was recorded from one side only, LOOK leans the view a little inside the picture; it stays where you leave it
    const P = this.pan, f = 1 - Math.exp(-dt / 0.09), lx = turns ? 0 : rs.x; P.vx += (lx * 0.09 - P.vx) * f; P.vy += (rs.y * 0.07 - P.vy) * f; P.z += (((turns ? Math.abs(rs.y) > 0.2 : rs.m) || P.z > 1.02 ? 1.1 : 1) - P.z) * (1 - Math.exp(-dt / 0.35));
    const lim = 0.5 * (1 - 1 / P.z); P.x = clamp(P.x + P.vx * dt, -lim, lim); P.y = clamp(P.y + P.vy * dt, -lim, lim);
    if (this.strip) this.turnStrip(dt, node, rs);
    if (this.idling) {                            // standing: she and the others live on until the player does something
      this.mix = Math.min(1, this.mix + (this.stillReady ? dt / 0.09 : 0));
      if (this.go) { const g = this.go, T = this.strip; if (g.ready && this.mix >= 1 && (!T || (Math.abs(T.x - g.x) < 0.5 && T.m >= 1 && (T.on >= 1 || !g.x)))) this.depart(); return; }
      if (turns && !this.strip && Math.abs(rs.x) > 0.05 && this.mix >= 1) this.strip = this.openStrip(node);
      if (ls.m < 0.2) this.lift = false;               // arrived with MOVE still pushed: she stops here, a new push goes on
      if (ls.m > 0.4 && !this.lift && this.mix >= 1 && node.exits) this.leave(this.choose(node.exits, ls));
      return;
    }
    if (!this.waitRail) this.mix = Math.max(0, this.mix - dt / 0.12);        // the standing picture stays until the walk really runs
    const stop = this.ahead(t), held = ls.m > 0.3; if (this.mix === 0) this.cue(stop.node);
    if (this.ending) return;
    if (t >= stop.t - 0.012 || v.ended) {
      if (stop.end) { this.ending = true; v.pause(); bus.emit('look-end', {}); return; }
      if (held && stop.pass) { this.passed = stop.node; return; }              // walking straight through
      return this.stand(stop.node);
    }
    const scripted = C.scripted.some(([a, b]) => t >= a && t < b), left = stop.t - t;
    const want = scripted ? 1 : held ? (ls.m > 0.65 ? 1 : 0.7) : clamp(0.3 + left * 2.6, 0.3, 1);   // letting go: she slows into the next place
    this.rate += (want - this.rate) * (1 - Math.exp(-dt / 0.09)); if (want === 1 && this.rate > 0.97) this.rate = 1;
    const k = Math.max(0.25, Math.round(this.rate * 20) / 20); if (v.playbackRate !== k) v.playbackRate = k; if (v.paused) v.play().catch(() => {});
    this.speak(t);
  }
  // the next place on this way
  ahead(t) { const W = this.def.cell.ways[this.seg].stops; return W.find(s => s.t > t - 0.3 && (s.end || (s.node !== this.passed && s.node !== this.left))) || W[W.length - 1]; }
  cue(id) {                                       // load the next standing picture ahead of time
    if (!id || this.cued === id) return; this.cued = id; this.stillReady = false; const q = this.still; q.pause(); q.src = this.urls['idle_' + this.def.cell.nodes[id].still]; q.load();
  }
  stand(id) {
    const N = this.def.cell.nodes[id], q = this.still; this.cue(id); this.video.pause(); this.idling = true; this.place = id; this.go = null; this.strip = null; this.passed = this.left = null; this.rate = 0; this.stillReady = false; this.lift = this.stick.ls.m > 0.3;
    if (q.currentTime > 0.001) q.currentTime = 0; q.play().catch(() => {});
    if (q.requestVideoFrameCallback) { const cb = () => { if (this.cued !== id) return; if (this.idling || this.waitRail) this.stillReady = this.freshStill = true; q.requestVideoFrameCallback(cb); }; q.requestVideoFrameCallback(cb); } else this.pollStill = true;
    if (N.ask) this.ask(N.ask.filter(a => !this.used.has(a.id)));
    bus.emit('look-stand', { id, prompt: N.talk && !this.used.has(id) ? N.talk.prompt : null, hint: N.hint });
  }
  // MOVE at a place: the way that fits the stick best, seen from where the camera looks
  choose(exits, ls) {
    if (exits.length < 2) return exits[0]; const x = this.strip?.on ? this.strip.x : 0, L = exits.find(e => e.dir === 'left'), A = exits.find(e => e !== L);
    const turn = Math.atan2(ls.x, -ls.y) * 57.3 + x * 1.6;                // 0 = straight ahead of the middle view, negative = to the left
    return turn < -28 && turn > -200 ? L : A;
  }
  leave(e) {
    const v = this.video, g = this.go = { x: e.x || 0, seg: e.seg || this.seg, ready: false, t: e.t ?? (e.seg ? this.def.cell.ways[e.seg].from : null) }; this.ask(null); bus.emit('look-go', {});
    const N = this.def.cell.nodes[this.place]; if (N.exits?.includes(e) && (g.x || N.alt) && !this.strip) this.strip = this.openStrip(N);
    if (g.t == null) { g.ready = true; return; }
    let once = false; const ok = () => { if (!once) { once = true; g.ready = true; } }; v.addEventListener('seeked', ok, { once: true }); setTimeout(ok, 450); v.currentTime = g.t;
  }
  depart() {
    const v = this.video, g = this.go; this.left = g.seg === this.seg ? this.place : null; this.seg = g.seg; this.go = null; this.idling = false; this.place = null; this.said = -1; this.rate = 0.8; this.waitRail = true; v.playbackRate = 1; v.play().catch(() => {});
  }
  // INTERACT: talk where somebody can be talked to
  interact() {
    const N = this.place && this.def.cell.nodes[this.place]; if (!this.idling || this.go || !N?.talk || this.used.has(this.place)) return false; this.used.add(this.place);
    const u = N.u ? N.u[Math.min(N.u.length - 1, Math.round(this.still.currentTime * 30))] : N.talk.t; this.leave({ seg: N.talk.seg || this.seg, t: u }); return true;
  }
  ask(items) { this.asking = items; bus.emit('look-ask', items); }
  answer(id) { const a = this.asking?.find(x => x.id === id); if (!a || this.go) return; this.used.add(a.id); this.leave({ seg: a.seg }); }
  openStrip(N) { return { S: this.strips[N.strip], x: 0, v: 0, on: 0, m: N.alt ? 0 : 1, alt: !!N.alt }; }   // m: settling from the picture before the talk into the turn
  turnStrip(dt, node, rs) {
    const T = this.strip, X = T.S.h.x, lo = X[0], hi = X[X.length - 1]; let want, tau = 0.085;
    if (this.go) { const d = this.go.x - T.x, sp = Math.min(150, 16 + Math.abs(d) * 9); want = Math.abs(d) < sp * dt ? d / Math.max(dt, 1e-3) : Math.sign(d) * sp; tau = 0.04; if (Math.abs(d) < 0.6) { T.x = this.go.x; T.v = want = 0; } }
    else { want = rs.x * (rs.m ? Math.pow(rs.m, 0.35) : 0) * this.def.speed[0]; if (rs.m < 0.02) tau = 0.07; }
    if (T.m < 1) { if (T.on >= 1) T.m = Math.min(1, T.m + dt / 0.24); want = 0; }
    T.v += (want - T.v) * (1 - Math.exp(-dt / tau)); if (Math.abs(T.v) < 0.05 && !want) T.v = 0;
    const x = T.x + T.v * dt; T.x = clamp(x, lo, hi); if (x !== T.x) T.v = 0;
    T.rest = !this.go && !T.alt && !rs.m && Math.abs(T.x) < 0.8 ? (T.rest || 0) + dt : 0;            // back in the middle for a while: the recorded idle takes over again
    const show = (this.idling || this.waitRail) && T.rest < 1.2; T.on = clamp(T.on + (show ? dt / 0.11 : -dt / 0.12), 0, 1); if (!show && !T.on) this.strip = null;
  }
  // recorded sound of every way, in pieces cut at quiet moments: each starts when the picture reaches it and plays to
  // its end, so stopping never chops a word
  setAudio(ctx, dest, buffer) { this.au = { ctx, dest, buffer, on: new Set() }; }
  speak(t) {
    const au = this.au, q = this.def.cell.cues; if (!au?.buffer || this.video.paused) return;
    let k = -1; for (let i = 0; i < q.length; i++) if (q[i][0] <= t && t < q[i][1]) { k = i; break; }
    if (k < 0 || k === this.said) return; const [a, b] = q[k]; this.said = k; if (t - a > 0.35 && b - a > 1.2) return;
    const len = b - t; if (len < 0.05) return;
    const s = au.ctx.createBufferSource(), g = au.ctx.createGain(), n = au.ctx.currentTime; s.buffer = au.buffer; s.connect(g); g.connect(au.dest);
    g.gain.setValueAtTime(0, n); g.gain.linearRampToValueAtTime(1, n + 0.03); g.gain.setValueAtTime(1, n + len); g.gain.linearRampToValueAtTime(0, n + len + 0.05);
    s.start(n, t, len + 0.06); au.on.add(g); s.onended = () => au.on.delete(g);
  }
  hush() { const au = this.au; if (!au) return; for (const g of au.on) { const n = au.ctx.currentTime; g.gain.cancelScheduledValues(n); g.gain.setTargetAtTime(0, n, 0.03); } au.on.clear(); }

  // --- drawing ---
  viewport() {
    const gl = this.gl, c = this.canvas, dpr = Math.min(devicePixelRatio || 1, 2) * (this.res || 1), W = c.clientWidth * dpr | 0, H = c.clientHeight * dpr | 0; if (c.width !== W || c.height !== H) { c.width = W; c.height = H; }
    const [fw, fh] = this.h.size, s = Math.min(W / fw, H / fh), vw = fw * s / W, vh = fh * s / H; gl.viewport(0, 0, W, H); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT); return this.view = [(1 - vw) / 2, (1 - vh) / 2, vw, vh];
  }
  bind(unit, target, t) { const gl = this.gl; gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(target, t); }
  want(v, now, S = this) {                        // S: the window, or one strip; decoded full views share one pool
    const key = (S.id || '') + ':' + v, s = this.slot.get(key); if (s) { s.used = now; return; }
    if (this.pending.has(key)) return; const w = this.workers[0].busy <= this.workers[1].busy ? this.workers[0] : this.workers[1]; if (w.busy >= 2) return;
    w.busy++; this.pending.set(key, now); w.postMessage({ id: key, pack: S.id || '', a: S.h.hi_index[v], b: S.h.hi_index[v + 1] });
  }
  receive(now) {                                  // at most one full-size upload per frame
    const gl = this.gl, got = this.inbox.shift(); if (!got) return;
    this.pending.delete(got.id); const s = this.hi.reduce((a, b) => b.used < a.used ? b : a); this.slot.delete(s.view); s.view = got.id; s.used = now; s.a = 0; this.slot.set(got.id, s);
    this.bind(0, gl.TEXTURE_2D, s.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, gl.RGBA, gl.UNSIGNED_BYTE, got.bmp); got.bmp.close?.();
  }
  ripe(key, now, dt) { const s = this.slot.get(key); if (!s) return 0; s.used = now; return s.a = Math.min(1, s.a + dt / 0.09); }
  drawLook(now, dt) {
    const gl = this.gl, h = this.h, { p, u } = this.pl, at = this.locate(this.yaw, this.pitch) || this.locate(...this.hold(this.yaw, this.pitch)) || this.at; if (!at) return; this.at = at;
    // decode what is needed now, then what the current turn will reach
    at.v.forEach((v, i) => { if (at.w[i] > 0.01) this.want(v, now); });
    if (this.vy || this.vp) for (const k of [0.08, 0.16, 0.26]) { const q = this.locate(...this.hold(this.yaw + this.vy * k, this.pitch + this.vp * k)); if (q) for (const v of q.v) this.want(v, now - k); }
    else at.v.forEach(v => this.want(v, now));
    this.receive(now); const rdy = at.v.map(v => this.ripe(':' + v, now, dt));
    if (rdy.some((r, i) => r < 0.5 && at.w[i] > 0.2)) this.stats.soft++;
    const view = this.viewport(); gl.useProgram(p);
    this.bind(0, gl.TEXTURE_2D_ARRAY, this.tLo); this.bind(1, gl.TEXTURE_2D_ARRAY, this.tField); this.bind(2, gl.TEXTURE_2D_ARRAY, this.tMask); this.bind(3, gl.TEXTURE_2D_ARRAY, this.tSway); this.bind(7, gl.TEXTURE_2D, this.tYard);
    at.v.forEach((v, i) => this.bind(4 + i, gl.TEXTURE_2D, (this.slot.get(':' + v) || this.hi[0]).t));
    ['lo', 'field', 'mask', 'sway', 'h0', 'h1', 'h2', 'yard'].forEach((k, i) => gl.uniform1i(u[k], i));
    const e = [[0, 1], [1, 2], [0, 2]].map(([a, b]) => { const i = at.v[a], j = at.v[b]; if (i === j) return [0, 0]; const m = this.edge.get(i < j ? i + '|' + j : j + '|' + i) || [0, 0]; return [m[0], i < j ? m[1] : -m[1]]; });
    gl.uniform4f(u.view, ...view); gl.uniform3f(u.layer, ...at.v); gl.uniform3f(u.w, ...at.w); gl.uniform3f(u.ready, ...rdy); gl.uniform3f(u.el, ...e.map(x => x[0])); gl.uniform3f(u.es, ...e.map(x => x[1]));
    // the world keeps living at any angle; it settles while Lucia is about to turn
    this.life += ((this.leaving ? 0 : 1) - this.life) * (1 - Math.exp(-dt / 0.07)); if (this.mode === 'walk') this.life = 0;
    const L = h.loop, ph = (now / 1000 * L.fps) % L.n, i0 = Math.floor(ph), Y = L.yard;
    gl.uniform4f(u.loopT, i0, (i0 + 1) % L.n, ph - i0, 0); gl.uniform2f(u.swayScale, L.sway_scale * 127, L.sway_scale * 127); gl.uniform1f(u.life, this.life); gl.uniform4f(u.yardGrid, Y.cols, Y.rows, Y.gain, 0);
// the yard's own movement, seen from the nearest angle it was recorded at and turned to this one
    const near = Y.src[this.yaw < -11 ? 1 : 0], yw = clamp((this.yaw < -11 ? -12.5 - this.yaw : this.yaw + 9.5) / 3, 0, 1), yp = (now / 1000 * L.fps) % near.n, y0 = Math.floor(yp);
    gl.uniform4f(u.yardT, near.first + y0, near.first + (y0 + 1) % near.n, yp - y0, yw); gl.uniform4f(u.yardRect, ...near.rect);
    const P = new Float32Array(9), S = near.m ||= rotMat(near.rot), H = new Float32Array(9); at.v.forEach((v, i) => { for (let k = 0; k < 9; k++) P[k] += at.w[i] * this.rot[v][k]; });
    for (let a = 0; a < 3; a++) for (let b = 0; b < 3; b++) H[b * 3 + a] = S[a * 3] * P[b * 3] + S[a * 3 + 1] * P[b * 3 + 1] + S[a * 3 + 2] * P[b * 3 + 2];   // S * P^T, column-major
    gl.uniformMatrix3fv(u.toHub, false, H);
    gl.uniform2f(u.foc, h.focal, h.focal * 16 / 9); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }
  drawWalk() {
    const gl = this.gl, { p, u } = this.pv, v = this.video, view = this.viewport(); gl.useProgram(p); this.bind(0, gl.TEXTURE_2D, this.tVid);
    if (this.fresh && v.readyState >= 2) { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, v); this.fresh = false; }
    if (this.pollStill && this.idling && this.still.readyState >= 2) this.stillReady = this.freshStill = true;
    this.bind(1, gl.TEXTURE_2D, this.tStill); if (this.freshStill && this.still.readyState >= 2) { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, this.still); this.freshStill = false; }
    if (!v) return; gl.uniform1i(u.st, 1); gl.uniform1f(u.k, this.mix); gl.uniform1i(u.v, 0); gl.uniform4f(u.view, ...view); gl.uniform3f(u.pan, this.pan.x, this.pan.y, this.pan.z); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }
  drawStrip(now, dt) {
    const gl = this.gl, { p, u } = this.ps, T = this.strip, S = T.S, X = S.h.x, L = this.h.loop; let i = 0; while (i < X.length - 2 && T.x > X[i + 1]) i++;
    let j = i + 1, e = i, w = clamp((T.x - X[i]) / (X[i + 1] - X[i]), 0, 1); if (T.m < 1) { i = S.h.alt; j = S.h.mid; e = S.h.edges.length - 1; w = T.m * T.m * (3 - 2 * T.m); }
    this.want(w < 0.5 ? i : j, now, S); this.want(w < 0.5 ? j : i, now, S);
    const next = T.v > 0 ? [j + 1, j + 2, j + 3] : T.v < 0 ? [i - 1, i - 2, i - 3] : [j + 1, i - 1]; next.forEach((v, k) => { if (v >= 0 && v < X.length) this.want(v, now - 1 - k, S); });
    this.receive(now); const a = this.ripe(S.id + ':' + i, now, dt), b = this.ripe(S.id + ':' + j, now, dt); if ((w < 0.5 ? a : b) < 0.5) this.stats.soft++;
    const view = this.view; gl.useProgram(p); gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    this.bind(0, gl.TEXTURE_2D_ARRAY, S.lo); this.bind(1, gl.TEXTURE_2D_ARRAY, S.field); this.bind(2, gl.TEXTURE_2D_ARRAY, S.mask); this.bind(3, gl.TEXTURE_2D_ARRAY, this.tSway);
    [i, j].forEach((v, k) => this.bind(4 + k, gl.TEXTURE_2D, (this.slot.get(S.id + ':' + v) || this.hi[0]).t)); ['lo', 'field', 'mask', 'sway', 'h0', 'h1'].forEach((k, n) => gl.uniform1i(u[k], n));
    const tm = o => { const ph = (now / 1000 * L.fps * o[1] + o[0]) % L.n, k = Math.floor(ph); return [k, (k + 1) % L.n, ph - k, 0]; };
    gl.uniform4f(u.view, ...view); gl.uniform2f(u.layer, i, j); gl.uniform2f(u.ready, a, b); gl.uniform2f(u.swayScale, L.sway_scale * 127, L.sway_scale * 127); gl.uniform1f(u.w, w); gl.uniform1f(u.el, e); gl.uniform1f(u.es, S.h.edges[e][2] * 127);
    gl.uniform1f(u.alpha, T.on * T.on * (3 - 2 * T.on)); gl.uniform4f(u.t0, ...tm([0, 1])); gl.uniform4f(u.t1, ...tm([31, 0.8])); gl.uniform3f(u.pan, this.pan.x, this.pan.y, this.pan.z); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); gl.disable(gl.BLEND);
  }
}
