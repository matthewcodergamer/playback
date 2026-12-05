// AssetLoader: real byte-level progress, integrity verification (SHA-256 from the manifest), retries,
// bounded Cache Storage, and the three download modes (stream / scene / full library).
import { bus } from '../core/bus.js';
import { settings } from '../core/settings.js';
import { metrics } from '../core/metrics.js';

const CACHE = 'playback-media-v1';
const IDX = 'playback.cache.index';

const hex = buf => [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, '0')).join('');

export class AssetLoader {
  constructor(base = '') {
    this.base = base; this.inflight = new Map(); this.urls = new Map(); this.queue = []; this.active = 0; this.max = 3;
    try { this.index = JSON.parse(localStorage.getItem(IDX) || '{}'); } catch { this.index = {}; }
    this.totals = { bytes: 0, done: 0, started: performance.now() };
  }
  saveIndex() { try { localStorage.setItem(IDX, JSON.stringify(this.index)); } catch { /* ignore */ } }
  async cache() { try { return await caches.open(CACHE); } catch { return null; } }

  // Returns a blob: URL for a variant (cached or downloaded). Priority loads jump the queue.
  get(variant, { priority = false, onProgress } = {}) {
    const key = variant.sha256;
    if (this.urls.has(key)) return Promise.resolve(this.urls.get(key));
    if (this.inflight.has(key)) return this.inflight.get(key);
    const p = new Promise((resolve, reject) => {
      const job = { variant, resolve, reject, onProgress };
      priority ? this.queue.unshift(job) : this.queue.push(job);
      this.pump();
    }).finally(() => this.inflight.delete(key));
    this.inflight.set(key, p);
    return p;
  }
  pump() {
    while (this.active < this.max && this.queue.length) {
      const job = this.queue.shift(); this.active++;
      this.load(job.variant, job.onProgress).then(job.resolve, job.reject).finally(() => { this.active--; this.pump(); });
    }
  }
  async load(v, onProgress) {
    const c = await this.cache(); const url = this.base + v.url;
    if (c) {
      const hit = await c.match(url + '?sha=' + v.sha256);
      if (hit) {
        const blob = await hit.blob(); this.touch(v);
        const u = URL.createObjectURL(blob); this.urls.set(v.sha256, u); return u;
      }
    }
    let lastErr;
    for (let attempt = 0; attempt < 4; attempt++) {
      try {
        const blob = await this.fetchWithProgress(url, v, onProgress);
        const digest = hex(await crypto.subtle.digest('SHA-256', await blob.arrayBuffer()));
        if (v.sha256 && digest !== v.sha256) throw new Error(`integrity mismatch for ${v.url}`);
        if (c) { await c.put(url + '?sha=' + v.sha256, new Response(blob, { headers: { 'Content-Type': 'video/mp4' } })).catch(() => {}); this.touch(v, true); this.evict(); }
        const u = URL.createObjectURL(blob); this.urls.set(v.sha256, u); return u;
      } catch (e) {
        lastErr = e; metrics.push('decoderErrors', { kind: 'download', url: v.url, attempt, msg: String(e) });
        bus.emit('download-retry', { url: v.url, attempt, error: String(e) });
        await new Promise(r => setTimeout(r, 400 * 2 ** attempt));
      }
    }
    throw lastErr;
  }
  async fetchWithProgress(url, v, onProgress) {
    const t0 = performance.now();
    const res = await fetch(url, { cache: 'force-cache' });
    if (!res.ok) throw new Error(`HTTP ${res.status} ${url}`);
    const total = +res.headers.get('Content-Length') || v.bytes || 0;
    if (!res.body?.getReader) { const b = await res.blob(); onProgress?.(b.size, total); return b; }
    const reader = res.body.getReader(); const chunks = []; let got = 0;
    for (;;) {
      const { done, value } = await reader.read(); if (done) break;
      chunks.push(value); got += value.length; this.totals.done += value.length;
      onProgress?.(got, total); bus.emit('bytes', { url, got, total, speed: got / ((performance.now() - t0) / 1000) });
    }
    metrics.push('startup', { kind: 'download', url, ms: Math.round(performance.now() - t0), bytes: got });
    return new Blob(chunks, { type: 'video/mp4' });
  }
  touch(v, add) { const e = this.index[v.sha256] || { url: v.url, bytes: v.bytes }; e.used = Date.now(); if (add) e.pinned = e.pinned || false; this.index[v.sha256] = e; this.saveIndex(); }
  async evict() {
    const limit = settings.get('cacheLimitMB') * 1048576; const c = await this.cache(); if (!c) return;
    const entries = Object.entries(this.index).sort((a, b) => a[1].used - b[1].used);
    let total = entries.reduce((s, [, e]) => s + (e.bytes || 0), 0);
    for (const [sha, e] of entries) {
      if (total <= limit) break; if (e.pinned) continue;
      await c.delete(this.base + e.url + '?sha=' + sha); total -= e.bytes || 0; delete this.index[sha];
      const u = this.urls.get(sha); if (u) { URL.revokeObjectURL(u); this.urls.delete(sha); }
    }
    this.saveIndex();
  }
  async purgeStale(manifest) {   // version-aware: drop cached bytes no longer referenced by the manifest
    const live = new Set(); for (const a of Object.values(manifest.assets)) for (const v of Object.values(a.variants || {})) live.add(v.sha256);
    const c = await this.cache(); if (!c) return 0; let n = 0;
    for (const [sha, e] of Object.entries(this.index)) if (!live.has(sha)) { await c.delete(this.base + e.url + '?sha=' + sha); delete this.index[sha]; n++; }
    this.saveIndex(); return n;
  }
  cachedBytes() { return Object.values(this.index).reduce((s, e) => s + (e.bytes || 0), 0); }
  isCached(v) { return !!this.index[v?.sha256]; }
  async estimate() { try { return await navigator.storage.estimate(); } catch { return null; } }

  // Scene / full-library download with honest totals.
  async downloadSet(variants, onProgress) {
    const todo = variants.filter(v => !this.isCached(v));
    const total = todo.reduce((s, v) => s + v.bytes, 0); let done = 0; const per = new Map();
    try { await navigator.storage?.persist?.(); } catch { /* optional */ }
    const t0 = performance.now();
    await Promise.all(todo.map(v => this.get(v, { onProgress: (g) => {
      done += g - (per.get(v.sha256) || 0); per.set(v.sha256, g);
      onProgress?.({ done, total, files: todo.length, speed: done / ((performance.now() - t0) / 1000) });
    } }).then(() => { const e = this.index[v.sha256]; if (e) { e.pinned = true; this.saveIndex(); } })));
    return { files: todo.length, bytes: total };
  }
}
