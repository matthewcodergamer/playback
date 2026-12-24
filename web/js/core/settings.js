import { bus } from './bus.js';

export const DEFAULTS = {
  controllerLayout: 'auto',     // auto | xbox | ps5
  touchVisible: 'auto',         // auto (touch devices) | on | off
  touchOpacity: 0.85, touchScale: 1.0, touchPositions: {},
  deadzoneL: 0.18, deadzoneR: 0.18, sensitivityR: 1.0, invertY: false, vibration: true,
  quality: 'auto',              // auto | v1080 | v2160
  adaptiveQuality: true,
  frameInterpolation: 'off',    // off | experimental (see PERFORMANCE.md)
  driveGraphics: 'auto',        // Drive mode: auto | low | medium | high | max
  brightness: 15,               // 0..30, 15 = neutral
  transitionStyle: 'measured',
  directControl: true, autoRecenter: false, lockIdleCamera: true,         // the stick drives the camera/walk frame by frame, recentre after release
  ultraUntil: 0,                // time until which the rewarded 4K unlock lasts
  freeCamera: true,             // free camera at the window + unbroken walk (media/lookfield.js); off = separate moves
  compositeIdle: true,          // living-world idle (pre-rendered composite, see docs/COMPOSITING.md); off = recorded idle clips only
  allowSynthetic: true,         // reversed camera moves (labelled synthetic, see FREELOOK.md)  // measured (use analysed method) | cuts (never blend)
  masterVolume: 0.8, footageVolume: 1, uiVolume: 0.7, dialogueVolume: 1, ambienceVolume: 0.8, musicVolume: 0.7, effectsVolume: 0.9,
  muteAll: false,
  textScale: 1, highContrast: false, reduceMotion: false, holdToConfirm: false,
  downloadMode: 'stream',       // stream | scene | full
  cacheLimitMB: 400,
  showDiagnostics: false, devUnsupportedToasts: false,   // players never see 'no footage' messages; tests switch it on
  introSeen: false, calibrated: false,
};

const KEY = 'playback.settings.v1';

class Settings {
  constructor() {
    let saved = {};
    try { saved = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch { saved = {}; }
    this.v = { ...DEFAULTS, ...saved };
  }
  get(k) { return this.v[k]; }
  set(k, val) {
    if (this.v[k] === val) return;
    this.v[k] = val; this.save(); bus.emit('settings', { key: k, value: val });
  }
  reset(k) { this.set(k, structuredClone(DEFAULTS[k])); }
  save() { try { localStorage.setItem(KEY, JSON.stringify(this.v)); } catch { /* storage full / private mode */ } }
}
export const settings = new Settings();
