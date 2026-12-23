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
    this.base = base; this.inflight = new Map(); this.urls = new Map(); this.queue = []; this.active = 0; this.max = 3; this.pinning = new Set();
    try { this.index = JSON.parse(localStorage.getItem(IDX) || '{}'); } catch { this.index = {}; }
    this.totals = { bytes: 0, done: 0, started: performance.now() };
  }
  saveIndex() { try { localStorage.setItem(IDX, JSON.stringify(this.index)); } catch { /* ignore */ } }
  async cache() { try { return await caches.open(CACHE); } catch { return null; } }

  // Returns a blob: URL for a variant (cached or downloaded). Priority loads jump the queue.
  // store: download + verify + cache only, without a blob: URL. Bulk installs use it so a phone never holds
  // hundreds of MB of video in memory (a blob: URL keeps its bytes alive until revoked).
  get(variant, { priority = false, onProgress, store = false } = {}) {
    const key = (store ? 'store:' : '') + variant.sha256;
    if (this.urls.has(variant.sha256)) return Promise.resolve(store ? true : this.urls.get(variant.sha256));
    if (this.inflight.has(key)) return this.inflight.get(key);
    const p = new Promise((resolve, reject) => {
      const job = { variant, resolve, reject, onProgress, store };
      priority ? this.queue.unshift(job) : this.queue.push(job);
      this.pump();
    }).finally(() => this.inflight.delete(key));
    this.inflight.set(key, p);
    return p;
  }
  pump() {
    while (this.active < this.max && this.queue.length) {
      const job = this.queue.shift(); this.active++;
      this.load(job.variant, job.onProgress, job.store).then(job.resolve, job.reject).finally(() => { this.active--; this.pump(); });
    }
  }
  async load(v, onProgress, store = false) {
    const c = await this.cache(); const url = this.base + v.url;
    if (c) {
      const hit = await c.match(url + '?sha=' + v.sha256);
      if (hit && store) { this.touch(v); return true; }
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
        if (store) return true;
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
    // the content hash in the query makes every file version its own URL, and no-store keeps the browser's
    // HTTP cache out of it: a file replaced in a new library version can never come back stale
    const res = await fetch(url + (v.sha256 ? '?v=' + v.sha256.slice(0, 16) : ''), { cache: 'no-store' });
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
  touch(v, add) { const e = this.index[v.sha256] || { url: v.url, bytes: v.bytes }; e.used = Date.now(); if (add) e.pinned = e.pinned || this.pinning.has(v.sha256); this.index[v.sha256] = e; this.saveIndex(); }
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
  async purgeStale(manifest, extra = []) {   // version-aware: drop cached bytes no longer referenced by the manifest
    const live = new Set(); for (const a of Object.values(manifest.assets)) for (const v of Object.values(a.variants || {})) live.add(v.sha256);
    for (const x of extra) live.add(x);
    const c = await this.cache(); if (!c) return 0; let n = 0;
    for (const [sha, e] of Object.entries(this.index)) if (!live.has(sha)) { await c.delete(this.base + e.url + '?sha=' + sha); delete this.index[sha]; n++; }
    this.saveIndex(); return n;
  }
  // Fresh install for a new library version: every cached video, the app-shell cache and the index go.
  async reset() {
    for (const u of this.urls.values()) URL.revokeObjectURL(u);
    this.urls.clear(); this.index = {}; this.saveIndex();
    try { for (const k of await caches.keys()) if (k.startsWith('playback-')) await caches.delete(k); } catch { /* no Cache Storage */ }
  }
  cachedBytes() { return Object.values(this.index).reduce((s, e) => s + (e.bytes || 0), 0); }
  isCached(v) { return !!this.index[v?.sha256]; }
  async estimate() { try { return await navigator.storage.estimate(); } catch { return null; } }

  // Scene / full-library download with honest totals.
  async downloadSet(variants, onProgress) {
    const todo = variants.filter(v => !this.isCached(v)); for (const v of variants) this.pinning.add(v.sha256);   // pinned from the moment they land: eviction never touches them
    const total = todo.reduce((s, v) => s + v.bytes, 0); let done = 0; const per = new Map();
    try { await navigator.storage?.persist?.(); } catch { /* optional */ }
    const t0 = performance.now();
    await Promise.all(todo.map(v => this.get(v, { store: true, onProgress: (g) => {
      done += g - (per.get(v.sha256) || 0); per.set(v.sha256, g);
      onProgress?.({ done, total, files: todo.length, speed: done / ((performance.now() - t0) / 1000) });
    } }).then(() => { const e = this.index[v.sha256]; if (e) { e.pinned = true; this.saveIndex(); } })));
    return { files: todo.length, bytes: total };
  }
}
