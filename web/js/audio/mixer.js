// Audio layers with independent gain. 'footage' carries the recorded game audio that travels inside clips
// (one mixed track per source: dialogue, ambience and effects cannot be separated without stems). The other
// layers are for separately ingested audio assets; the UI layer is synthesised locally.
import { settings } from '../core/settings.js';
import { bus } from '../core/bus.js';

export const LAYERS = ['footage', 'dialogue', 'movement', 'ambience', 'music', 'interactions', 'ui'];
const VOL = { footage: 'footageVolume', dialogue: 'dialogueVolume', movement: 'effectsVolume', ambience: 'ambienceVolume', music: 'musicVolume', interactions: 'effectsVolume', ui: 'uiVolume' };

class Mixer {
  constructor() { this.ctx = null; this.gains = {}; this.persistent = {}; }
  unlock() {                       // must run inside a user gesture (autoplay policy)
    if (this.ctx) { this.ctx.resume?.(); return this.ctx; }
    const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return null;
    this.ctx = new AC(); this.master = this.ctx.createGain(); this.master.connect(this.ctx.destination);
    for (const l of LAYERS) { const g = this.ctx.createGain(); g.connect(this.master); this.gains[l] = g; }
    this.applyVolumes(); bus.on('settings', () => this.applyVolumes());
    document.addEventListener('visibilitychange', () => document.hidden ? this.ctx.suspend() : this.ctx.resume());
    return this.ctx;
  }
  applyVolumes() {
    if (!this.ctx) return; const t = this.ctx.currentTime;
    this.master.gain.setTargetAtTime(settings.get('muteAll') ? 0 : settings.get('masterVolume'), t, 0.03);
    for (const l of LAYERS) this.gains[l].gain.setTargetAtTime(settings.get(VOL[l]), t, 0.03);
  }
  // Continuous layer (e.g. ambience): keeps playing across video changes; crossfades only when the source changes.
  async setPersistent(layer, url) {
    if (!this.ctx) return; const cur = this.persistent[layer];
    if (cur?.url === url) return;
    const el = new Audio(url); el.loop = true; el.crossOrigin = 'anonymous';
    const src = this.ctx.createMediaElementSource(el), g = this.ctx.createGain(); g.gain.value = 0; src.connect(g); g.connect(this.gains[layer]);
    await el.play().catch(() => {}); const t = this.ctx.currentTime;
    g.gain.setTargetAtTime(1, t, 0.25);
    if (cur) { cur.g.gain.setTargetAtTime(0, t, 0.25); setTimeout(() => cur.el.pause(), 1500); }
    this.persistent[layer] = { url, el, g };
  }
  // Continuous room-tone bed under all gameplay (WebAudio buffer loop: no media element, so no iOS gesture rules
  // and no gap at the loop point). Clip audio is muted for moves, so the sound never cuts with the picture.
  async setBed(url) {
    if (!this.ctx || this.bedUrl === url) return; this.bedUrl = url;
    try {
      const buf = await this.ctx.decodeAudioData(await (await fetch(url)).arrayBuffer());
      const src = this.ctx.createBufferSource(), g = this.ctx.createGain(); src.buffer = buf; src.loop = true;
      g.gain.value = 0; src.connect(g); g.connect(this.gains.ambience); src.start();
      g.gain.setTargetAtTime(1, this.ctx.currentTime, 0.4);
      if (this.bed) { const old = this.bed; old.g.gain.setTargetAtTime(0, this.ctx.currentTime, 0.4); setTimeout(() => old.src.stop(), 2500); }
      this.bed = { src, g, url };
    } catch { this.bedUrl = null; }
  }
  duck(on) { if (this.bed) this.bed.g.gain.setTargetAtTime(on ? 0.35 : 1, this.ctx.currentTime, 0.25); }
  hasFootageAudio(manifest) { return Object.values(manifest.assets).some(a => a.actual?.audio); }
}
export const mixer = new Mixer();
