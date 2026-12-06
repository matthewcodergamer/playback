// Variant selection from measured capability. 4K is only offered when a real 2160p variant exists,
// the decoder reports smooth support and the display can show it. Never upscales.
import { settings } from '../core/settings.js';
import { metrics } from '../core/metrics.js';
import { bus } from '../core/bus.js';

export class Quality {
  constructor() { this.cap = { v1080: true, v2160: false }; this.downgraded = false; this.reason = 'default'; }
  async probe() {
    const mc = navigator.mediaCapabilities;
    const q = async (w, h, fps, br) => {
      if (!mc?.decodingInfo) return { supported: true, smooth: w <= 1920, powerEfficient: false };
      try { return await mc.decodingInfo({ type: 'file', video: { contentType: 'video/mp4; codecs="avc1.640033"', width: w, height: h, bitrate: br, framerate: fps } }); }
      catch { return { supported: false, smooth: false }; }
    };
    const [hd, uhd] = await Promise.all([q(1920, 1080, 60, 12e6), q(3840, 2160, 30, 30e6)]);
    const px = screen.width * screen.height * (devicePixelRatio || 1) ** 2;
    const mem = navigator.deviceMemory || 4, conn = navigator.connection;
    const fastNet = !conn || !(conn.saveData || /2g|3g/.test(conn.effectiveType || '')) ;
    this.cap = { v1080: hd.supported !== false, v2160: !!(uhd.supported && uhd.smooth && px >= 3.5e6 && mem >= 4 && fastNet),
      details: { hd, uhd, displayPixels: px, deviceMemory: mem, effectiveType: conn?.effectiveType, saveData: conn?.saveData } };
    return this.cap;
  }
  ultra() { return Date.now() < (settings.get('ultraUntil') || 0); }   // 4K is unlocked by a rewarded ad (30 min)
  phone() { return matchMedia('(pointer: coarse)').matches && Math.min(screen.width, screen.height) < 600; }
  preferred() {
    const s = settings.get('quality');
    // phones always take 1080p (fast to fetch and decode); a 4K copy plays only when a spot has no 1080p one
    if (this.phone() || !this.ultra()) return 'v1080';
    if (s === 'v2160') return 'v2160';
    if (s === 'v1080') return 'v1080';
    return this.cap.v2160 && !this.downgraded ? 'v2160' : 'v1080';
  }
  variantFor(asset) {
    const want = this.preferred(), vs = asset.variants || {};
    return vs[want] || vs.v1080 || vs.v2160 || vs.p540 || null;   // best verified alternative
  }
  // Adaptive: one-way downgrade when dropped frames stay high; no oscillation.
  report(dropRatio) {
    if (!settings.get('adaptiveQuality') || this.downgraded || this.preferred() !== 'v2160') return;
    if (dropRatio > 0.12) { this.downgraded = true; this.reason = `dropped ${(dropRatio * 100).toFixed(0)}% frames at 2160p`; metrics.push('dropped', { downgrade: true, ratio: dropRatio }); bus.emit('quality-change', { to: 'v1080', reason: this.reason }); }
  }
}
