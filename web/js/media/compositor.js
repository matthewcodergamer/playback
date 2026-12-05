// Hybrid compositing at runtime (proof of concept): two independently timed videos — the rebuilt environment
// plate and a packed character layer (top half colour, bottom half alpha) — composited on the GPU (WebGL2)
// every frame. No AI runs in the browser; masks and plates were prepared offline. If WebGL2 or decoding is
// unavailable, the engine keeps using ordinary full-video playback.
import { metrics } from '../core/metrics.js';

const VS = `#version 300 es
in vec2 p; out vec2 uv; uniform vec4 rect; uniform vec4 view;
void main(){ vec2 q = rect.xy + p * rect.zw; uv = vec2(p.x, 1.0 - p.y);
  vec2 s = view.xy + q * view.zw; gl_Position = vec4(s * 2.0 - 1.0, 0.0, 1.0); gl_Position.y = -gl_Position.y; }`;
const FS = `#version 300 es
precision mediump float; in vec2 uv; out vec4 o; uniform sampler2D tex; uniform int packed;
void main(){ if (packed == 1) { vec3 c = texture(tex, vec2(uv.x, uv.y * 0.5)).rgb; float a = texture(tex, vec2(uv.x, 0.5 + uv.y * 0.5)).r;
    a = clamp((a - 0.02) / 0.96, 0.0, 1.0); o = vec4(c, a); } else { o = vec4(texture(tex, uv).rgb, 1.0); } }`;

export class Compositor {
  constructor(root) {
    this.canvas = document.createElement('canvas'); this.canvas.className = 'composite';
    root.appendChild(this.canvas);
    const gl = this.gl = this.canvas.getContext('webgl2', { alpha: false, antialias: false, preserveDrawingBuffer: true });
    this.supported = !!gl;
    this.env = this.mkVideo(); this.char = this.mkVideo();
    this.active = null;
    if (!gl) return;
    const sh = (t, s) => { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); return x; };
    const pr = this.prog = gl.createProgram(); gl.attachShader(pr, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(pr);
    if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) { this.supported = false; return; }
    const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(pr, 'p'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    this.tex = [gl.createTexture(), gl.createTexture()];
    for (const t of this.tex) { gl.bindTexture(gl.TEXTURE_2D, t); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); }
    this.u = { rect: gl.getUniformLocation(pr, 'rect'), view: gl.getUniformLocation(pr, 'view'), packed: gl.getUniformLocation(pr, 'packed') };
  }
  mkVideo() { const v = document.createElement('video'); v.muted = true; v.playsInline = true; v.loop = true; v.preload = 'auto'; v.setAttribute('playsinline', ''); return v; }
  async prepare(def, envUrl, charUrl) {
    if (this.preparedId === def.id) return;
    const ld = v => new Promise((res, rej) => { v.addEventListener('loadeddata', res, { once: true }); v.addEventListener('error', () => rej(new Error('composite decode failed')), { once: true }); v.load(); });
    this.env.src = envUrl; this.char.src = charUrl;
    await Promise.all([ld(this.env), ld(this.char)]);
    this.preparedId = def.id; this.def = def;
  }
  attachAudio(ctx, dest) {   // the environment layer carries the world's recorded sound, continuous across Lucia's loop
    if (this.audioNode || !ctx) return;
    try { const s = ctx.createMediaElementSource(this.env); this.gain = ctx.createGain(); this.gain.gain.value = 0; s.connect(this.gain); this.gain.connect(dest); this.env.muted = false; this.audioNode = s; } catch { /* stays muted */ }
  }
  async start(def) {
    this.active = def; this.frames = 0; this.t0 = performance.now();
    await Promise.all([this.env.play(), this.char.play()]);
    if (this.gain) this.gain.gain.setTargetAtTime(1, this.gain.context.currentTime, 0.004);
    const shown = new Promise(res => { this.onFirst = res; });
    const loop = () => { if (!this.active) return; this.draw(); this.raf = requestAnimationFrame(loop); };
    loop();
    await shown; this.canvas.style.opacity = 1; this.canvas.style.zIndex = 3;
  }
  draw() {
    const gl = this.gl, c = this.canvas, d = this.def; if (!gl || !d) return;
    const W = c.clientWidth * devicePixelRatio | 0, H = c.clientHeight * devicePixelRatio | 0;
    if (c.width !== W || c.height !== H) { c.width = W; c.height = H; }
    if (this.env.readyState < 2 || this.char.readyState < 2) return;
    // object-fit: contain for a 16:9 frame
    const s = Math.min(W / 1920, H / 1080), vw = 1920 * s / W, vh = 1080 * s / H;
    gl.viewport(0, 0, W, H); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT); gl.useProgram(this.prog);
    gl.uniform4f(this.u.view, (1 - vw) / 2, (1 - vh) / 2, vw, vh);
    const up = (i, v) => { gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.tex[i]); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, v); };
    up(0, this.env); gl.disable(gl.BLEND); gl.uniform1i(this.u.packed, 0); gl.uniform4f(this.u.rect, 0, 0, 1, 1); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    up(1, this.char); gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.uniform1i(this.u.packed, 1);
    const r = d.char.rect; gl.uniform4f(this.u.rect, r[0], r[1], r[2], r[3]); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    this.frames++; if (this.onFirst) { this.onFirst(performance.now()); this.onFirst = null; }
  }
  charFrame() { return Math.floor(this.char.currentTime * (this.def?.fps || 30)); }
  // Leave at the loop frame where Lucia best matches the next clip's first frame, waiting at most maxWait ms.
  async bestExit(edgeId, maxWait = 450) {
    const ex = this.def?.exits?.[edgeId]; if (!ex || !this.active) return { waited: 0, dist: null };
    const fps = this.def.fps, n = ex.dist.length, now = this.charFrame() % n, ahead = Math.round(maxWait / 1000 * fps);
    let bestK = 0, bestD = Infinity;
    for (let k = 0; k <= ahead; k++) { const d = ex.dist[(now + k) % n]; if (d < bestD) { bestD = d; bestK = k; } }
    const t0 = performance.now(); const target = (now + bestK) % n;
    while (this.active && this.charFrame() % n !== target && performance.now() - t0 < maxWait + 60) await new Promise(r => requestAnimationFrame(r));
    metrics.push('transitions', { kind: 'composite_exit', edge: edgeId, waited_ms: Math.round(performance.now() - t0), lucia_dist: bestD, ms: Math.round(performance.now() - t0) });
    return { waited: performance.now() - t0, dist: bestD };
  }
  stop(hideAfterMs = 34) {
    if (!this.active) return; this.active = null; cancelAnimationFrame(this.raf);
    if (this.gain) this.gain.gain.setTargetAtTime(0, this.gain.context.currentTime, 0.004);
    setTimeout(() => { this.canvas.style.opacity = 0; this.canvas.style.zIndex = 0; this.env.pause(); this.char.pause(); }, hideAfterMs);
  }
  pause() { if (this.active) { this.env.pause(); this.char.pause(); } }
  resume() { if (this.active) { this.env.play().catch(() => {}); this.char.play().catch(() => {}); } }
  times() { return { env: this.env.currentTime, char: this.char.currentTime }; }
}
