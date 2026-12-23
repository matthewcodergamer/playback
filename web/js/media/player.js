// VideoStage: a small pool of <video> elements. The next clip is loaded from a blob URL and decoded to
// its first frame *before* it is needed; switching only changes which element is visible, after the
// new element has actually presented a frame (requestVideoFrameCallback), so there is no black flash.
import { bus } from '../core/bus.js';
import { metrics } from '../core/metrics.js';

const HAS_RVFC = 'requestVideoFrameCallback' in HTMLVideoElement.prototype;

export class VideoStage {
  constructor(root, size = 4) {
    this.root = root; this.slots = [];
    for (let i = 0; i < size; i++) {
      const v = document.createElement('video');
      v.muted = true; v.playsInline = true; v.preload = 'auto'; v.disablePictureInPicture = true;
      v.setAttribute('playsinline', ''); v.setAttribute('webkit-playsinline', '');
      v.className = 'clip'; v.dataset.slot = i;
      root.appendChild(v);
      const s = { v, key: null, ready: null, used: 0 };
      v.addEventListener('waiting', () => { if (s === this.cur) { this.bufferStart = performance.now(); bus.emit('buffering', true); } });
      v.addEventListener('playing', () => { if (s === this.cur && this.bufferStart) { metrics.push('buffering', { ms: Math.round(performance.now() - this.bufferStart), asset: s.key }); this.bufferStart = 0; bus.emit('buffering', false); } });
      v.addEventListener('error', () => metrics.push('decoderErrors', { kind: 'media', asset: s.key, code: v.error?.code, msg: v.error?.message }));
      v.addEventListener('ended', () => { if (s === this.cur) bus.emit('clip-ended', { key: s.key }); });
      this.slots.push(s);
    }
    this.cur = null; this.frames = { presented: 0, lastT: 0 };
  }
  // Prepare a clip: returns when its first frame is decoded and it can start instantly.
  prepare(key, url) {
    let s = this.slots.find(x => x.key === key && x !== this.cur);
    if (s) return s.ready;
    s = this.slots.filter(x => x !== this.cur && !x.locked).sort((a, b) => a.used - b.used)[0];
    s.key = key; s.used = performance.now(); s.url = url;
    const v = s.v; v.pause(); const token = s.token = {};          // a later prepare/show of this slot cancels our nudge
    const idle = () => s.token === token && !s.locked && s !== this.cur;
    s.ready = new Promise((resolve, reject) => {
      const ok = () => { cleanup(); resolve(s); };
      const bad = () => { cleanup(); reject(new Error(`decode failed: ${key}`)); };
      const cleanup = () => { clearTimeout(kick); clearTimeout(limit); v.removeEventListener('loadeddata', ok); v.removeEventListener('canplay', ok); v.removeEventListener('error', bad); };
      v.addEventListener('loadeddata', ok, { once: true }); v.addEventListener('canplay', ok, { once: true }); v.addEventListener('error', bad, { once: true });
      v.src = url; v.currentTime = 0; v.load();
      // iOS Safari ignores preload and may never decode a frame until play() is called: nudge it with a muted
      // play/pause so 'loadeddata' arrives; and never let a stalled decode hang the engine
      const kick = setTimeout(() => {
        if (v.readyState >= 2 || !idle()) return; const m = v.muted; v.muted = true;
        v.play().then(() => { if (idle()) { v.pause(); v.currentTime = 0; } v.muted = m; }, () => { v.muted = m; });
      }, 250);
      const limit = setTimeout(() => (v.readyState >= 1 ? ok() : bad()), 10000);
    });
    return s.ready;
  }
  // Called after the audio context is unlocked by a user gesture. Video elements stay muted until then.
  attachAudio(ctx, dest) {
    if (this.audio || !ctx) return;
    this.audio = { ctx };
    for (const s of this.slots) {
      try { const src = ctx.createMediaElementSource(s.v); s.gain = ctx.createGain(); s.gain.gain.value = 0; src.connect(s.gain); s.gain.connect(dest); s.v.muted = false; }
      catch { s.gain = null; }
    }
  }
  ramp(s, to, ms = 12) {
    if (!s?.gain || !this.audio) return; const t = this.audio.ctx.currentTime;
    s.gain.gain.cancelScheduledValues(t); s.gain.gain.setValueAtTime(s.gain.gain.value, t); s.gain.gain.linearRampToValueAtTime(to, t + ms / 1000);
  }
  // iOS Safari lets an element play with sound only if that element was started inside a user gesture once.
  // Call from a tap/click handler: every pooled element is started+paused there, which lifts the restriction.
  bless() {
    for (const s of this.slots) {
      const v = s.v;
      if (s.locked || s === this.cur) continue;                    // never touch the clip on screen or one being shown
      try { const p = v.play(); if (p) p.then(() => { if (!s.locked && s !== this.cur) v.pause(); }, () => {}); } catch { /* no source yet: still counts */ }
    }
    this.blessed = true;
  }
  // Start a video so the picture always appears: if the browser refuses sound (autoplay rules, an
  // interrupted audio session), play muted at once and report it; sound returns on the next tap.
  async start(v, key) {
    try { await v.play(); return true; }
    catch (e) {
      if (e?.name !== 'NotAllowedError') throw e;
      v.muted = true; this.audioBlocked = true; bus.emit('audio-blocked', { key });
      await v.play(); return false;
    }
  }
  unmuteAll() {                         // after a tap: give the footage its sound back
    if (!this.audio) return; this.audioBlocked = false;
    for (const s of this.slots) if (s.gain) s.v.muted = false;
  }
  isPrepared(key) { return this.slots.some(x => x.key === key); }
  // Show a prepared clip. method: 'cut' | 'short_crossfade' ...; resolves on first presented frame.
  async show(key, { method = 'cut', crossfadeMs = 160, loop = false, startAt = 0, audio = false } = {}) {
    const s = this.slots.find(x => x.key === key); if (!s) throw new Error('not prepared ' + key);
    await s.ready;
    const prev = this.cur; const v = s.v; s.locked = true;
    // let the browser draw the next clip under the current one before the switch: a fully covered video has no
    // painted frame yet and flashed black for one frame when it was uncovered
    if (prev && prev !== s) { v.style.transition = prev.v.style.transition = 'none'; v.style.opacity = 1; v.style.zIndex = 2; prev.v.style.zIndex = 3; prev.v.style.opacity = 0.996; }
    v.loop = loop; v.playbackRate = 1; if (startAt) v.currentTime = startAt; else if (v.currentTime > 0.05 && v !== prev?.v) v.currentTime = 0;
    const t0 = performance.now();
    const firstFrame = new Promise(res => {
      if (HAS_RVFC) v.requestVideoFrameCallback((now) => res(now)); else v.addEventListener('playing', () => res(performance.now()), { once: true });
    });
    try { await this.start(v, key); } catch (e) { metrics.push('decoderErrors', { kind: 'play', asset: key, msg: String(e) }); throw e; }
    const shownAt = await firstFrame;
    const fade = method === 'short_crossfade' && prev ? crossfadeMs : 0;
    // Every clip element stays opaque and already composited; switching only changes the stacking order.
    // (Showing an element that was transparent made the browser build its layer at that moment, which
    // showed as a black frame between clips in recordings of real play.)
    if (prev && prev !== s) {
      if (fade) {                                    // new clip directly underneath, the old one fades out on top
        v.style.transition = 'none'; v.style.zIndex = 2; prev.v.style.zIndex = 3;
        prev.v.style.transition = `opacity ${fade}ms linear`; prev.v.style.opacity = 0;
      } else { v.style.zIndex = 3; prev.v.style.zIndex = 1; }
      this.ramp(s, audio ? 1 : 0); this.ramp(prev, 0);   // micro-ramps only: no audible fade
      setTimeout(() => {
        if (this.cur === s) v.style.zIndex = 3;              // a newer switch may already have happened
        prev.v.style.transition = 'none'; prev.v.style.opacity = 1;
        if (prev !== this.cur) { prev.v.style.zIndex = 1; prev.v.pause(); prev.locked = false; }
      }, fade + 34);
    } else { v.style.zIndex = 3; this.ramp(s, audio ? 1 : 0); }
    for (const o of this.slots) if (o !== s && o !== prev && o.v.style.zIndex !== '1') { o.v.style.transition = 'none'; o.v.style.opacity = 1; o.v.style.zIndex = 1; }
    this.cur = s; s.used = performance.now();
    metrics.push('transitions', { to: key, from: prev?.key || null, method, ms: Math.round(shownAt - t0) });
    this.trackFrames(s);
    return shownAt;
  }
  trackFrames(s) {
    if (!HAS_RVFC) return;
    const v = s.v; let last = null, count = 0, t0 = performance.now();
    const cb = (now, meta) => {
      if (this.cur !== s) return;
      if (last && meta.presentedFrames - last > 1) metrics.push('seams', { kind: 'skipped_presented_frames', n: meta.presentedFrames - last - 1, asset: s.key });
      last = meta.presentedFrames; count++;
      if (now - t0 > 1000) { this.fps = Math.round(count * 1000 / (now - t0)); metrics.push('fps', { fps: this.fps, ms: this.fps, asset: s.key }); count = 0; t0 = now; }
      v.requestVideoFrameCallback(cb);
    };
    v.requestVideoFrameCallback(cb);
  }
  quality() { const q = this.cur?.v.getVideoPlaybackQuality?.(); return q ? { dropped: q.droppedVideoFrames, total: q.totalVideoFrames } : null; }
  pause() { if (!this.cur) return; this.pausedAt = this.cur.v.currentTime; this.cur.v.pause(); }
  hasAudioOut() { return !!(this.cur?.gain && this.cur.gain.gain.value > 0); }
  resume() { if (!this.cur) return; const v = this.cur.v; if (Math.abs(v.currentTime - this.pausedAt) > 0.02) v.currentTime = this.pausedAt; if (!v.ended) this.start(v, this.cur.key).catch(() => {}); }
  hold() { this.cur?.v.pause(); }      // freeze on the current (last) frame: safest fallback
  time() { return this.cur?.v.currentTime || 0; }
  duration() { return this.cur?.v.duration || 0; }
  currentKey() { return this.cur?.key; }
  frameCanvas(w = 64, h = 36) {        // used by the in-browser seam test
    const c = document.createElement('canvas'); c.width = w; c.height = h;
    const ctx = c.getContext('2d', { willReadFrequently: true }); if (this.cur) ctx.drawImage(this.cur.v, 0, 0, w, h);
    return ctx.getImageData(0, 0, w, h);
  }
}
