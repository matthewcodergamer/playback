// Hybrid compositing at runtime: a living-world idle built from two independently looping recordings.
// Offline (pipeline/playback_pipeline/composite.py, method "zone") the game camera was tracked and a
// conservative "Lucia zone" fixed in one reference camera. Here, every pixel is either
//   inside the zone  -> Lucia's own recorded frame k (her and the real room behind her), on her loop, or
//   outside the zone -> the recorded world frame t, on the world's loop,
// joined by a feather that only crosses background. The Lucia layer is re-projected into the world frame's
// camera with that frame's homography, so it rides with the camera drift. Subtitles and letterbox rows always
// come from the world frame. No AI runs in the browser; if WebGL2 or decoding fails, the engine keeps using
// ordinary full-video playback.
import { metrics } from '../core/metrics.js';

const VS = `#version 300 es
in vec2 p; out vec2 uv; uniform vec4 view;
void main(){ uv = vec2(p.x, 1.0 - p.y); vec2 s = view.xy + p * view.zw; gl_Position = vec4(s * 2.0 - 1.0, 0.0, 1.0); }`;
const FS = `#version 300 es
precision highp float; in vec2 uv; out vec4 o;
uniform sampler2D envT, charT, zoneT; uniform mat3 toRef, fromRef; uniform vec4 crect; uniform vec2 size, bars, band; uniform int subs, lockCam; uniform float zoom;
float white(vec2 u){ vec3 b = texture(envT, u).rgb; float mn = min(b.r, min(b.g, b.b)), mx = max(b.r, max(b.g, b.b));
  return clamp((mn - 0.72) / 0.12, 0.0, 1.0) * step(mx - mn, 0.2); }
void main(){
  vec2 p = uv * size, euv = uv, cu;
  if (lockCam == 1) {
    // locked camera: draw in the reference camera (the recording's slow drift removed) with a tiny zoom
    // that hides the edges; the world frame is pulled into that camera instead of Lucia into the world's
    vec2 pr = size * 0.5 + (p - size * 0.5) / zoom; vec3 pe = fromRef * vec3(pr, 1.0);
    euv = (pe.xy / pe.z) / size; cu = (pr - crect.xy) / crect.zw;
  } else { vec3 q = toRef * vec3(p, 1.0); cu = (q.xy / q.z - crect.xy) / crect.zw; }
  vec3 e = texture(envT, euv).rgb;
  vec3 c = e; float z = 0.0;
  if (cu.x >= 0.0 && cu.y >= 0.0 && cu.x <= 1.0 && cu.y <= 1.0) { z = texture(zoneT, cu).r; c = texture(charT, cu).rgb; }
  vec3 outc = mix(e, c, z);
  if (subs == 1 && p.y >= band.x && p.y < band.y) {          // world-clock subtitle strokes on top (3x3 max)
    float m = 0.0; vec2 px = 1.0 / size;
    for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) m = max(m, white(uv + vec2(float(dx), float(dy)) * px));
    outc = mix(outc, e, m);
  }
  if (p.y < bars.x || p.y >= bars.y) outc = e;
  o = vec4(outc, 1.0);
}`;

function inv3(m) {
  const [a, b, c, d, e, f, g, h, i] = m, A = e * i - f * h, B = -(d * i - f * g), C = d * h - e * g, det = a * A + b * B + c * C || 1;
  return [A / det, -(b * i - c * h) / det, (b * f - c * e) / det, B / det, (a * i - c * g) / det, -(a * f - c * d) / det, C / det, -(a * h - b * g) / det, (a * e - b * d) / det];
}

export class Compositor {
  constructor(root) {
    this.canvas = document.createElement('canvas'); this.canvas.className = 'composite';
    root.appendChild(this.canvas);
    const gl = this.gl = this.canvas.getContext('webgl2', { alpha: false, antialias: false, preserveDrawingBuffer: true });
    this.supported = !!gl;
    this.env = this.mkVideo(); this.char = this.mkVideo();
    // keep the decoders in the document (tiny, invisible): detached videos may not present new frames while
    // paused or seeking, and iOS Safari throttles detached media
    for (const v of [this.env, this.char]) { v.className = 'composite-src'; root.appendChild(v); }
    this.active = null; this.envFrame = 0; this.lock = true;
    if (!gl) return;
    const sh = (t, s) => { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); return x; };
    const pr = this.prog = gl.createProgram(); gl.attachShader(pr, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(pr);
    if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) { this.supported = false; return; }
    gl.useProgram(pr);
    const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(pr, 'p'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    this.tex = [0, 1, 2].map(() => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); return t; });
    const U = n => gl.getUniformLocation(pr, n);
    this.u = { view: U('view'), toRef: U('toRef'), fromRef: U('fromRef'), crect: U('crect'), size: U('size'), bars: U('bars'), band: U('band'), subs: U('subs'), lockCam: U('lockCam'), zoom: U('zoom') };
    gl.uniform1i(U('envT'), 0); gl.uniform1i(U('charT'), 1); gl.uniform1i(U('zoneT'), 2);
  }
  mkVideo() { const v = document.createElement('video'); v.muted = true; v.playsInline = true; v.loop = true; v.preload = 'auto'; v.setAttribute('playsinline', ''); v.crossOrigin = 'anonymous'; return v; }
  async prepare(def, urls = {}) {     // urls: blob URLs from the asset loader (seekable, cached offline); falls back to the file paths
    if (this.preparedId === def.id) return;
    const ld = v => new Promise((res, rej) => {
      v.addEventListener('loadeddata', res, { once: true }); v.addEventListener('error', () => rej(new Error('composite decode failed')), { once: true }); v.load();
      setTimeout(() => { if (v.readyState < 2) { v.muted = true; v.play().then(() => { v.pause(); v.currentTime = 0; }, () => {}); } }, 250);   // iOS: decode only after play()
      setTimeout(() => rej(new Error('composite decode timed out')), 10000);
    });
    const img = new Image(); img.crossOrigin = 'anonymous';
    const zone = new Promise((res, rej) => { img.onload = res; img.onerror = () => rej(new Error('composite zone failed')); });
    this.env.src = urls.env || def.env.url; this.char.src = urls.char || def.char.url; img.src = def.char.zone;
    await Promise.all([ld(this.env), ld(this.char), zone]);
    const gl = this.gl;
    if (gl) { gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, this.tex[2]); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img); }
    this.preparedId = def.id; this.def = def;
  }
  attachAudio(ctx, dest) {   // the world layer carries the recorded sound, continuous across Lucia's loop
    if (this.audioNode || !ctx) return;
    try { const s = ctx.createMediaElementSource(this.env); this.gain = ctx.createGain(); this.gain.gain.value = 0; s.connect(this.gain); this.gain.connect(dest); this.env.muted = false; this.audioNode = s; } catch { /* stays muted */ }
  }
  trackEnv() {               // which world frame is on screen, for its camera homography
    const fps = this.def.fps, n = this.def.env.frames;
    if ('requestVideoFrameCallback' in this.env) {
      const cb = (_, md) => { if (!this.active) return; this.envFrame = Math.round(md.mediaTime * fps) % n; this.env.requestVideoFrameCallback(cb); };
      this.env.requestVideoFrameCallback(cb);
    } else this.envClock = true;
  }
  async start(def, fadeMs = 220) {
    this.active = def; this.frames = 0; this.t0 = performance.now();
    this.env.currentTime = 0; this.char.currentTime = 0;
    const go = async v => { try { await v.play(); } catch (e) { if (e?.name !== 'NotAllowedError') throw e; v.muted = true; await v.play(); } };
    await Promise.all([go(this.env), go(this.char)]);
    this.trackEnv();
    if (this.gain) this.gain.gain.setTargetAtTime(1, this.gain.context.currentTime, 0.004);
    const shown = new Promise(res => { this.onFirst = res; });
    const loop = () => { if (!this.active) return; this.draw(); this.raf = requestAnimationFrame(loop); };
    loop();
    // fade in over whatever is on screen (a held frame or a finishing move): entering the living idle never pops
    await shown; this.canvas.style.transition = 'none'; this.canvas.style.opacity = 0; this.canvas.style.zIndex = 5;
    void this.canvas.offsetWidth; this.canvas.style.transition = `opacity ${fadeMs}ms linear`; this.canvas.style.opacity = 1;
    metrics.push('transitions', { kind: 'composite_start', id: def.id, ms: Math.round(performance.now() - this.t0) });
  }
  draw() {
    const gl = this.gl, c = this.canvas, d = this.def; if (!gl || !d) return;
    const W = c.clientWidth * devicePixelRatio | 0, H = c.clientHeight * devicePixelRatio | 0;
    if (c.width !== W || c.height !== H) { c.width = W; c.height = H; }
    if (this.env.readyState < 2 || this.char.readyState < 2) return;
    const [fw, fh] = d.size, s = Math.min(W / fw, H / fh), vw = fw * s / W, vh = fh * s / H;   // object-fit: contain
    gl.viewport(0, 0, W, H); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT); gl.useProgram(this.prog);
    gl.uniform4f(this.u.view, (1 - vw) / 2, (1 - vh) / 2, vw, vh);
    const up = (i, v) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, this.tex[i]); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, v); };
    up(0, this.env); up(1, this.char); gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, this.tex[2]);
    if (this.envClock) this.envFrame = Math.floor(this.env.currentTime * d.fps) % d.env.frames;
    const h = d.env.to_ref[Math.min(this.envFrame, d.env.to_ref.length - 1)];
    gl.uniformMatrix3fv(this.u.toRef, false, [h[0], h[3], h[6], h[1], h[4], h[7], h[2], h[5], h[8]]);   // row-major -> column-major
    const iv = inv3(h); gl.uniformMatrix3fv(this.u.fromRef, false, [iv[0], iv[3], iv[6], iv[1], iv[4], iv[7], iv[2], iv[5], iv[8]]);
    const drift = d.quality?.camera?.window_drift_px_max ?? 14;
    gl.uniform1i(this.u.lockCam, this.lock ? 1 : 0); gl.uniform1f(this.u.zoom, 1 + 2 * (drift + 4) / fw);
    const px = d.char.px; gl.uniform4f(this.u.crect, px[0], px[1], px[2], px[3]);
    gl.uniform2f(this.u.size, fw, fh);
    const lb = d.env.letterbox || [0, fh]; gl.uniform2f(this.u.bars, lb[0], lb[1]);
    const sb = d.env.subtitle_band; gl.uniform1i(this.u.subs, sb ? 1 : 0); gl.uniform2f(this.u.band, sb ? sb[0] : 0, sb ? sb[1] : 0);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    this.frames++; if (this.onFirst) { this.onFirst(performance.now()); this.onFirst = null; }
  }
  charFrame() { return Math.floor(this.char.currentTime * (this.def?.fps || 30)); }
  // Leave at the loop frame where Lucia best matches the next clip's first frame, waiting at most maxWait ms.
  async bestExit(edgeId, maxWait = 90) {     // responsiveness first: a 90 ms look-ahead at most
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
    // fade the living-world layer out over the new clip (which is already playing underneath)
    this.canvas.style.transition = hideAfterMs ? `opacity ${hideAfterMs}ms linear` : 'none'; this.canvas.style.opacity = 0;
    setTimeout(() => { this.canvas.style.transition = 'none'; this.canvas.style.zIndex = 0; this.env.pause(); this.char.pause(); }, hideAfterMs + 20);
  }
  bless() {                          // see VideoStage.bless: lift iOS's per-element gesture rule inside a tap
    for (const v of [this.env, this.char]) { try { const p = v.play(); if (p) p.then(() => { if (!this.active) v.pause(); }, () => {}); } catch { /* fine */ } }
  }
  unmute() { if (this.audioNode) this.env.muted = false; }
  pause() { if (this.active) { this.env.pause(); this.char.pause(); } }
  resume() { if (this.active) { for (const v of [this.env, this.char]) v.play().catch(() => { v.muted = true; v.play().catch(() => {}); }); } }
  times() { return { env: this.env.currentTime, char: this.char.currentTime, envFrame: this.envFrame, frames: this.frames }; }
}
