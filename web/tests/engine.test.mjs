// Node unit tests for input maths, footage selection and the engine coordinator (stub media layer).
import test from 'node:test';
import assert from 'node:assert/strict';

// minimal browser shims for module side-effects
globalThis.localStorage = { _s: {}, getItem(k) { return this._s[k] ?? null; }, setItem(k, v) { this._s[k] = String(v); }, removeItem(k) { delete this._s[k]; } };
globalThis.addEventListener = () => {}; globalThis.requestAnimationFrame = () => 0;
Object.defineProperty(globalThis, 'navigator', { value: { getGamepads: () => [], userAgent: 'node' }, configurable: true });
globalThis.HTMLVideoElement = class { };

const { radial, dir8 } = await import('../js/input/input.js');
const { Selector } = await import('../js/engine/selector.js');
const { Engine } = await import('../js/engine/engine.js');
const { bus } = await import('../js/core/bus.js');
const { metrics } = await import('../js/core/metrics.js');
const { input } = await import('../js/input/input.js');

test('radial deadzone rescales and clamps', () => {
  assert.deepEqual(radial(0.1, 0.05, 0.2), { x: 0, y: 0, m: 0 });
  const r = radial(1, 0, 0.2); assert.ok(Math.abs(r.x - 1) < 1e-9 && r.m === 1);
  const d = radial(0.6, 0.6, 0.2); assert.ok(d.m > 0.5 && d.m <= 1);
});
test('8-way directions (screen y down = backward)', () => {
  const N = ['F', 'FR', 'R', 'BR', 'B', 'BL', 'L', 'FL'];
  assert.equal(dir8(0, -1, N), 'F'); assert.equal(dir8(1, 0, N), 'R'); assert.equal(dir8(0, 1, N), 'B');
  assert.equal(dir8(-0.7, -0.7, N), 'FL'); assert.equal(dir8(0.7, 0.7, N), 'BR');
});

const v = (id, h = 1080) => ({ url: `media/v1080/${id}.mp4`, sha256: id, bytes: 1, w: 1920, h, fps: 30 });
const manifest = {
  assets: {
    idleA: { id: 'idleA', review: 'auto_pending_review', variants: { v1080: v('idleA') } },
    idleB: { id: 'idleB', review: 'auto_pending_review', variants: { v1080: v('idleB') } },
    lookR: { id: 'lookR', review: 'auto_pending_review', variants: { v1080: v('lookR') } },
    lookR4k: { id: 'lookR4k', review: 'auto_pending_review', variants: { v1080: v('lookR4k'), v2160: v('lookR4k', 2160) } },
    bad: { id: 'bad', review: 'unusable', variants: { v1080: v('bad') } },
    turn: { id: 'turn', review: 'auto_pending_review', variants: { v1080: v('turn') } },
    talk: { id: 'talk', review: 'auto_pending_review', variants: { v1080: v('talk') } },
  },
  transitions: { idleA: [{ to: 'lookR', score: 0.95, class: 'strong', method: 'cut' }, { to: 'idleB', score: 0.8, class: 'strong', method: 'cut' }] },
  groups: [{ id: 'g_lookR', members: ['lookR', 'lookR4k'] }],
};
const quality = { pref: 'v1080', preferred() { return this.pref; }, variantFor(a) { return a.variants[this.pref] || a.variants.v1080; } };

test('selector skips unusable footage and resolves resolution groups', () => {
  const s = new Selector(manifest, quality);
  assert.equal(s.pick({ assets: ['bad'] }, null), null);
  assert.equal(s.pick({ assets: ['bad', 'lookR'] }, 'idleA').id, 'lookR');
  quality.pref = 'v2160'; assert.equal(s.pick({ assets: ['lookR'] }, 'idleA').id, 'lookR4k'); quality.pref = 'v1080';
});
test('selector prefers measured transition score and avoids immediate repeats', () => {
  const s = new Selector(manifest, quality);
  const p1 = s.pick({ assets: ['idleB', 'lookR'] }, 'idleA'); assert.equal(p1.id, 'lookR');
  s.played('idleA'); const p2 = s.pick({ assets: ['idleA', 'idleB'] }, 'idleB'); assert.equal(p2.id, 'idleB');
});

function makeEngine() {
  const scene = { id: 'sc', start: 'window', beats: [{ id: 'window', type: 'interactive' }, { id: 'turned', type: 'interactive' }, { id: 'talk', type: 'end' }],
    edges: [
      { id: 'idle', from: 'window', action: 'IDLE', cam_from: 'center', assets: ['idleA', 'idleB'] },
      { id: 'look', from: 'window', action: 'CAM_LOOK_RIGHT', cam_from: 'center', cam_to: 'right', kind: 'camera', assets: ['lookR'] },
      { id: 'turn', from: 'window', to: 'turned', action: 'MOVE_BACKWARD', accepts: ['MOVE_LEFT'], cam_from: ['center', 'right'], cam_to: 'center', assets: ['turn'], interruptible: false },
      { id: 'talk', from: 'turned', to: 'talk', action: 'INTERACT', prompt: 'Talk', assets: ['talk'], lock_input: true, interruptible: false },
    ] };
  const played = [];
  const stage = { slots: [1, 2, 3, 4], cur: null, prepare: async () => {}, show: async (id) => { played.push(id); stage.cur = id; return 0; },
    currentKey: () => stage.cur, frameCanvas: () => ({ data: new Uint8ClampedArray(16) }), hold() { this.held = true; }, pause() {}, resume() {} };
  const loader = { get: async (vv) => 'blob:' + vv.url };
  const prompts = []; const hud = { prompt: p => prompts.push(p), toast: () => {} };
  globalThis.__lastEngine?.dispose(); const e = new Engine({ manifest, scene, stage, loader, quality, hud }); globalThis.__lastEngine = e;
  return { e, played, prompts, stage };
}
const tick = () => new Promise(r => setTimeout(r, 0));

test('engine: idle at hub, camera input plays matching clip, end state commits camera position', async () => {
  const { e, played } = makeEngine(); input.enabled.gameplay = true;
  await e.start('window'); await tick();
  assert.ok(['idleA', 'idleB'].includes(played[0]));
  bus.emit('action', { action: 'CAM_LOOK_RIGHT' }); await tick(); await tick();
  assert.equal(played.at(-1), 'lookR');
  e.onEnded(); await tick(); await tick();
  assert.equal(e.state.camera.pos, 'right');
});
test('engine: unsupported input is logged and does not change footage', async () => {
  const { e, played } = makeEngine(); input.enabled.gameplay = true;
  await e.start('window'); await tick(); const n = played.length; const before = metrics.session.unsupported.length;
  bus.emit('action', { action: 'CAM_LOOK_DOWN' }); await tick();
  assert.equal(played.length, n); assert.equal(metrics.session.unsupported.length, before + 1);
});
test('engine: non-interruptible clip buffers input; accepts[] aliases; interact locks input', async () => {
  const { e, played, prompts } = makeEngine(); input.enabled.gameplay = true;
  await e.start('window'); await tick();
  bus.emit('action', { action: 'MOVE_LEFT' }); await tick(); await tick();
  assert.equal(played.at(-1), 'turn');
  bus.emit('action', { action: 'INTERACT' }); await tick();           // not valid yet: beat is still 'window' while turning
  assert.equal(played.at(-1), 'turn');
  e.onEnded(); await tick(); await tick();
  assert.equal(e.state.scene.beat, 'turned');
  assert.ok(prompts.some(p => p && p.text === 'Talk'));
  bus.emit('action', { action: 'INTERACT' }); await tick(); await tick();
  assert.equal(played.at(-1), 'talk'); assert.equal(input.enabled.gameplay, false);
});

// the Drive mode's own tests run with these
import './drive.test.mjs';
