// Diagnostics: every number shown in the debug HUD / asset browser comes from here and is measured.
import { bus } from './bus.js';

const KEY = 'playback.metrics.sessions';
class Metrics {
  constructor() {
    this.session = { started: Date.now(), ua: navigator.userAgent, latency: [], startup: [], transitions: [],
      buffering: [], decoderErrors: [], dropped: [], unsupported: [], seams: [], fps: [] };
    this.pendingInput = null;
  }
  markInput(action) { this.pendingInput = { action, t: performance.now() }; }
  // called from the first presented frame of a clip started by input
  inputVisible(assetId, frameTime) {
    if (!this.pendingInput) return;
    const ms = (frameTime ?? performance.now()) - this.pendingInput.t;
    this.push('latency', { action: this.pendingInput.action, asset: assetId, ms: Math.round(ms) });
    this.pendingInput = null;
  }
  push(kind, rec) {
    rec.at = Math.round(performance.now());
    const arr = this.session[kind]; arr.push(rec); if (arr.length > 500) arr.shift();
    bus.emit('metric', { kind, rec });
  }
  stat(kind, field = 'ms') {
    const xs = this.session[kind].map(r => r[field]).filter(Number.isFinite).sort((a, b) => a - b);
    if (!xs.length) return null;
    const q = p => xs[Math.min(xs.length - 1, Math.floor(p * xs.length))];
    return { n: xs.length, p50: q(0.5), p95: q(0.95), max: xs[xs.length - 1] };
  }
  persist() {
    try {
      const all = JSON.parse(localStorage.getItem(KEY) || '[]');
      all.push({ ...this.session, ended: Date.now() });
      localStorage.setItem(KEY, JSON.stringify(all.slice(-10)));
    } catch { /* ignore */ }
  }
  static load() { try { return JSON.parse(localStorage.getItem(KEY) || '[]'); } catch { return []; } }
}
export const metrics = new Metrics();
globalThis.addEventListener?.('pagehide', () => metrics.persist());
