// Transition coordinator. Separate state dimensions (scene / character / camera / interaction / playback)
// are updated from the *end states* declared on scene edges; input is turned into semantic actions,
// resolved against the current beat and camera position, and only footage that exists is played.
import { bus } from '../core/bus.js';
import { settings } from '../core/settings.js';
import { metrics } from '../core/metrics.js';
import { input } from '../input/input.js';
import { Selector } from './selector.js';
import { DirectControl } from './control.js';

const CAM_ALIAS = { CAM_LOOK_UP_RIGHT: ['CAM_LOOK_UP_RIGHT', 'CAM_LOOK_RIGHT', 'CAM_LOOK_UP'], CAM_LOOK_UP_LEFT: ['CAM_LOOK_UP_LEFT', 'CAM_LOOK_LEFT', 'CAM_LOOK_UP'],
  CAM_LOOK_DOWN_RIGHT: ['CAM_LOOK_DOWN_RIGHT', 'CAM_LOOK_DOWN', 'CAM_LOOK_RIGHT'], CAM_LOOK_DOWN_LEFT: ['CAM_LOOK_DOWN_LEFT', 'CAM_LOOK_DOWN', 'CAM_LOOK_LEFT'] };
const MOVE_ALIAS = { MOVE_FORWARD_LEFT: ['MOVE_FORWARD_LEFT', 'MOVE_FORWARD'], MOVE_FORWARD_RIGHT: ['MOVE_FORWARD_RIGHT', 'MOVE_FORWARD'] };
const MISSING_KEY = 'playback.unsupported';

export class Engine {
  constructor({ manifest, scene, stage, loader, quality, hud, compositor = null, composites = {}, look = null }) {
    Object.assign(this, { m: manifest, scene, stage, loader, quality, hud, compositor, composites, look });
    this.sel = new Selector(manifest, quality);
    // An idle must not move the camera on its own: keep only idle takes analysed as a held camera with no
    // real pan (some pieces cut from free-look recordings drift, pull out or twitch). Where none is left the
    // engine holds the frame instead.
    const still = id => { const c = manifest.assets[id]?.camera; return !c || (c.label === 'CAM_HOLD' && Math.abs(c.total_yaw || 0) < 0.03 && Math.abs(c.total_pitch || 0) < 0.03); };
    for (const e of scene.edges) if (e.action === 'IDLE') { const k = e.assets.filter(still); e.assets_all = e.assets; e.assets = k; }
    scene.edges = scene.edges.filter(e => e.action !== 'IDLE' || e.assets.length);
    this.beats = Object.fromEntries(scene.beats.map(b => [b.id, b]));
    this.state = {
      scene: { id: scene.id, beat: null, history: [] },
      character: { state: 'unknown' },
      camera: { pos: 'center', moving: false },
      interaction: { available: null, active: false },
      playback: { asset: null, edge: null, next: [], buffering: false, holding: false },
    };
    this.buffered = null; this.busy = false; this.paused = false;
    this.control = new DirectControl(this, { hubBeat: scene.hub || 'window', hubCam: scene.hub_cam });
    this.unsub = [bus.on('action', a => this.onAction(a)), bus.on('clip-ended', () => this.onEnded()),
      bus.on('look-walk', () => this.onLookGo()), bus.on('look-go', () => this.onLookGo()), bus.on('look-stand', p => this.onLookStand(p)), bus.on('look-end', () => this.onLookEnd()),
      bus.on('buffering', b => { this.state.playback.buffering = b; this.emitState(); })];
  }
  dispose() { this.unsub.forEach(u => u()); }
  edgesFrom(beat) { return this.scene.edges.filter(e => e.from === beat); }
  camOk(e, pos = this.state.camera.pos) { const c = e.cam_from; return !c || c === 'any' || (Array.isArray(c) ? c.includes(pos) : c === pos); }
  emitState() { bus.emit('state', this.state); }

  async start(fromBeat = this.scene.start) {
    this.state.scene.beat = fromBeat;
    if (this.look?.active) this.look.stop(0);
    const auto = this.edgesFrom(fromBeat).find(e => e.action === 'AUTO' && this.camOk(e));
    if (auto) return this.play(auto, { reason: 'start' });
    if (this.lookAt(fromBeat)) return this.enterLook({ at: this.lookPlace(fromBeat) });
    return this.idle();
  }
  async play(edge, { reason = 'auto', action = null, blend = false } = {}) {
    const choice = this.sel.pick(edge, this.state.playback.asset);
    if (!choice) { this.unsupported(action || edge.action, `edge ${edge.id} has no usable footage`); return this.idle(); }
    this.busy = true;
    const fromLook = !!this.look?.active, fromComposite = !!this.compositor?.active || fromLook;
    const prevKey = this.stage.currentKey();
    const before = prevKey && !fromComposite ? this.stage.frameCanvas() : null;
    try {
      const url = await this.loader.get(choice.variant, { priority: true });
      // decode the next clip and wait for Lucia's best exit frame at the same time, not one after the other
      await Promise.all([this.stage.prepare(choice.id, url), fromComposite && !fromLook ? this.compositor.bestExit(edge.id) : null]);
      let method = settings.get('transitionStyle') === 'cuts' ? 'cut' : (edge.method || choice.transition?.method || 'cut');
      // a camera turn that does not join frame-exactly gets a 110 ms blend, so the view swings instead of jumping
      // (an exact continuation stays a hard cut: blending identical frames only softens the picture)
      const exact = choice.transition?.class === 'exact_continuation';
      if (method === 'cut' && settings.get('transitionStyle') !== 'cuts' && !exact && (String(edge.action).startsWith('CAM_') || fromComposite || blend)) method = 'short_crossfade';
      // recorded sound only where it belongs to a scripted moment; moves and idles sit on the continuous room bed,
      // so the sound never cuts when the picture changes
      const keepAudio = !!choice.asset.actual?.audio && (edge.kind === 'cutscene' || edge.kind === 'interact');
      const shown = await this.stage.show(choice.id, { method: method === 'short_crossfade' ? 'short_crossfade' : 'cut', crossfadeMs: blend ? 300 : 110, loop: false, audio: keepAudio });
      if (fromLook) this.look.stop(160, 90);
      else if (fromComposite) this.compositor.stop(110);
      if (action) metrics.inputVisible(choice.id, shown);
      if (before) this.recordSeam(edge, prevKey, choice, before);
    } catch (e) {
      metrics.push('decoderErrors', { kind: 'engine', edge: edge.id, msg: String(e) });
      if (fromComposite) { this.busy = false; return; }               // the composite keeps running: never a black frame
      this.hud?.toast('Clip failed to load — holding current frame', 'warn');
      this.busy = false; this.stage.hold(); this.state.playback.holding = true; this.emitState(); return;
    }
    this.sel.played(choice.id);
    const S = this.state;
    S.playback = { ...S.playback, asset: choice.id, edge: edge.id, holding: false, variant: choice.variant.url, composite: null };
    S.scene.history.push({ edge: edge.id, asset: choice.id, reason, t: Math.round(performance.now()) }); if (S.scene.history.length > 200) S.scene.history.shift();
    if (edge.char_state) S.character.state = edge.char_state;
    S.camera.moving = edge.kind === 'camera';
    input.enabled.gameplay = !edge.lock_input;
    this.hud?.prompt(null); this.hud?.hint?.(null);
    this.currentEdge = edge; this.busy = false;
    bus.emit('edge', { edge, asset: choice.id, reason });
    this.emitState();
    this.preload();
  }
  // Switch to `edge` entering its clip at `startAt` seconds (used to reverse a camera move mid-way on the same frame)
  async playAt(edge, choice, startAt, reason) {
    this.busy = true;
    try {
      const url = await this.loader.get(choice.variant, { priority: true });
      await this.stage.prepare(choice.id, url);
      await this.stage.show(choice.id, { method: 'cut', startAt: Math.max(0.001, startAt), loop: false, audio: false });
    } catch (e) { metrics.push('decoderErrors', { kind: 'engine', edge: edge.id, msg: String(e) }); this.busy = false; return; }
    const S = this.state; this.sel.played(choice.id);
    S.playback = { ...S.playback, asset: choice.id, edge: edge.id, holding: false, variant: choice.variant.url, composite: null };
    S.scene.history.push({ edge: edge.id, asset: choice.id, reason, at: Math.round(startAt * 1000), t: Math.round(performance.now()) });
    S.camera.moving = true; this.currentEdge = edge; this.busy = false;
    bus.emit('edge', { edge, asset: choice.id, reason }); this.emitState(); this.preload();
  }
  recordSeam(edge, fromKey, choice, before) {
    const after = this.stage.frameCanvas();
    let diff = 0; for (let i = 0; i < after.data.length; i += 4) diff += Math.abs(after.data[i] - before.data[i]) + Math.abs(after.data[i + 1] - before.data[i + 1]) + Math.abs(after.data[i + 2] - before.data[i + 2]);
    const mad = diff / (after.data.length / 4) / 3;
    metrics.push('seams', { kind: 'cut_diff', edge: edge.id, from: fromKey, to: choice.id, mad: Math.round(mad * 10) / 10,
      predicted: choice.transition?.score ?? null, klass: choice.transition?.class ?? null });
  }
  onEnded() {
    const e = this.currentEdge; if (!e || this.compositor?.active || this.look?.active) return;
    // commit the end state of the clip that just finished
    if (e.to) this.state.scene.beat = e.to;
    if (e.cam_to) this.state.camera.pos = e.cam_to;
    if (e.char_to) this.state.character.state = e.char_to;
    this.state.camera.moving = false;
    input.enabled.gameplay = true;
    const beat = this.state.scene.beat;
    const auto = this.edgesFrom(beat).find(x => x.action === 'AUTO' && this.camOk(x));
    if (auto) return this.play(auto, { reason: 'auto' });
    if (this.control.step()) return;                    // recentring the camera: next move back toward Lucia
    // An input pressed during a non-interruptible clip is honoured when the clip ends (up to 2.5 s later),
    // or reported as unsupported — it is never silently dropped.
    const b = this.buffered; this.buffered = null;
    if (b && (performance.now() - b.t < 2500 || this.stillHeld(b.action))) {
      if (this.tryAction(b.action, b)) return;
      this.unsupported(b.action);
    }
    // keep holding a stick? continue the matching action (e.g. keep looking / keep walking)
    const held = input.lastCam || input.lastMove;
    if (held && this.tryAction(held, { held: true })) return;
    this.idle();
  }
  stillHeld(action) { return input.lastCam === action || input.lastMove === action; }
  idle({ blend = false } = {}) {
    const beat = this.state.scene.beat;
    let idles = this.edgesFrom(beat).filter(e => e.action === 'IDLE' && this.camOk(e));
    if (!idles.length && !this.stage.currentKey()) {
      // nothing on screen yet (e.g. started at a hub with a stale camera position): never show black —
      // adopt the camera position of the beat's idle footage instead
      const any = this.edgesFrom(beat).filter(e => e.action === 'IDLE');
      if (any.length) { const c = any[0].cam_from; this.state.camera.pos = Array.isArray(c) ? c[0] : (c || this.state.camera.pos); idles = any.filter(e => this.camOk(e)); }
    }
    this.updatePrompt();
    if (this.lookAt(beat)) return this.enterLook({ from: this.currentEdge?.kind === 'cutscene' ? 'cinematic' : 'cut', at: this.lookPlace(beat) });
    if (idles.length) {
      const pool = idles.filter(x => !this.sel.recent.includes(x.assets[0])); const e = this.bestEdge(pool.length ? pool : idles);
      const comp = this.compositeFor(idles);
      if (comp) return this.playComposite(comp.edge, comp.def);
      return this.play(e, { reason: 'idle', blend });
    }
    // No idle footage for this state: freeze on the last presented frame instead of going black.
    this.stage.hold(); this.state.playback.holding = true; this.state.character.state = 'idle';
    // a brief hint the first time at each spot (or after 15 s without input), never a permanent caption
    const spot = `${this.state.scene.beat}|${this.state.camera.pos}`, quiet = performance.now() - (this.lastInputAt || 0) > 15000;
    this.hinted ||= new Set();
    const hint = (!this.hinted.has(spot) || quiet) && this.availableHint();
    if (hint) { this.hinted.add(spot); this.hud?.hint?.(hint); clearTimeout(this.hintT); this.hintT = setTimeout(() => this.hud?.hint?.(null), 4000); }
    else this.hud?.hint?.(null);
    this.emitState(); this.preload();
  }
  // Free camera at the window and the walkable cell (see media/lookfield.js). While it is active it reads the sticks
  // itself; the scene state here follows it. A place in the cell is saved as the camera position.
  lookAt(beat) { const L = this.look; return !!(L?.ready && L.supported && settings.get('freeCamera') !== false && (beat === L.def.beat || beat === L.def.to)); }
  lookPlace(beat) { const N = this.look.def.cell.nodes, c = this.state.camera.pos; return N[c] ? c : beat === this.look.def.to ? 'zoey' : 'window'; }
  enterLook(opts) {
    const there = opts.at !== 'window', S = this.state; this.compositor?.stop(0); this.stage.hold(); this.buffered = null; this.busy = false;
    S.scene.beat = this.look.def.beat; if (!there) S.camera.pos = this.scene.hub_cam || S.camera.pos; S.character.state = 'idle';
    this.currentEdge = { id: 'free_camera', from: S.scene.beat, to: null, action: 'IDLE', kind: 'idle', assets: [] };
    S.playback = { ...S.playback, asset: 'free_camera', edge: 'free_camera', holding: false, composite: null, next: [] }; S.scene.history.push({ edge: 'free_camera', asset: 'free_camera', reason: 'idle', t: Math.round(performance.now()) });
    input.enabled.gameplay = true; bus.emit('edge', { edge: this.currentEdge, asset: 'free_camera', reason: 'idle' }); this.hud?.prompt(null);
    if (!this.look.start(opts)) return; this.emitState(); if (!there) this.lookHint(this.keys() ? 'Arrow keys: look around · W A S D: move' : 'LOOK: turn the camera · MOVE: walk');
  }
  keys() { return input.device === 'keyboard' && !matchMedia('(pointer: coarse)').matches; }
  lookHint(text) { clearTimeout(this.hintT); this.hud?.hint?.(text || null); if (text) this.hintT = setTimeout(() => this.hud?.hint?.(null), 6000); }
  onLookGo() { this.state.character.state = 'walking'; this.lookHint(null); this.hud?.prompt(null); }
  onLookStand({ id, prompt, hint }) {
    this.state.camera.pos = id; this.state.character.state = 'idle'; this.hud?.prompt(prompt ? { text: prompt, sem: 'INTERACT' } : null); this.lookHint(hint); this.emitState();
  }
  onLookEnd() { bus.emit('scene-ending', {}); this.stage.hold(); this.state.scene.beat = this.scene.beats.find(b => b.type === 'end')?.id || this.state.scene.beat; this.state.camera.pos = this.scene.hub_cam; this.currentEdge = null; setTimeout(() => { this.look.stop(0); bus.emit('scene-end', {}); }, 1100); }
  // Living-world idle (see media/compositor.js): used when a pre-rendered composite exists for one of this
  // idle's recorded takes, passed its offline quality gate, the setting is on and WebGL2 works.
  compositeFor(idles) {
    if (!this.compositor?.supported || settings.get('compositeIdle') === false || this.compositeBroken) return null;
    for (const def of Object.values(this.composites || {})) {
      if (def.method !== 'zone' || !def.quality?.auto_ok || def.pose !== this.state.camera.pos) continue;
      const edge = idles.find(e => (def.edges || []).includes(e.id) || e.assets.includes(def.source));
      if (edge && this.sel.usable(def.source)) return { edge, def };
    }
    return null;
  }
  async playComposite(edge, def) {
    if (this.compositor.active?.id === def.id) return;
    this.busy = true;
    try {
      const v = x => ({ url: x.url, sha256: x.sha256, bytes: x.bytes });
      const [env, char] = await Promise.all([this.loader.get(v(def.env), { priority: true }), this.loader.get(v(def.char), { priority: true })]);
      this.compositor.lock = settings.get('lockIdleCamera') !== false;   // idle camera perfectly still
      await this.compositor.prepare(def, { env, char }); this.stage.hold(); await this.compositor.start(def);
    }
    catch (err) {
      metrics.push('decoderErrors', { kind: 'composite', id: def.id, msg: String(err) });
      this.compositeBroken = true; this.compositor.stop(0); this.busy = false;
      return this.play(edge, { reason: 'idle' });                     // ordinary full-video fallback
    }
    const S = this.state;
    S.playback = { ...S.playback, asset: def.source, edge: edge.id, holding: false, composite: def.id };
    S.scene.history.push({ edge: edge.id, asset: def.source, composite: def.id, reason: 'idle', t: Math.round(performance.now()) });
    if (edge.char_state) S.character.state = edge.char_state;
    S.camera.moving = false; input.enabled.gameplay = true;
    this.currentEdge = edge; this.busy = false;
    bus.emit('edge', { edge, asset: def.source, reason: 'idle', composite: def.id });
    this.emitState(); this.preload();
  }
  updatePrompt() {
    const beat = this.state.scene.beat;
    const it = this.edgesFrom(beat).find(e => e.action === 'INTERACT' && this.camOk(e));
    this.state.interaction.available = it ? it.prompt || 'Interact' : null;
    this.hud?.prompt(it ? { text: it.prompt || 'Interact', sem: 'INTERACT' } : null);
  }
  candidates(action) {
    const list = CAM_ALIAS[action] || MOVE_ALIAS[action] || [action];
    const edges = this.edgesFrom(this.state.scene.beat);
    for (const a of list) {
      const hit = edges.filter(e => (e.action === a || e.accepts?.includes(a)) && this.camOk(e));
      if (hit.length) return hit;
    }
    return this.measuredJoins(edges, list);
  }
  // Motion-matching fallback: no edge starts at this exact pose, but another clip with the requested action
  // may start on (nearly) the frame now on screen. Allowed only when the offline score says the join is
  // exact or strong — never to hide a bad join.
  measuredJoins(edges, actions) {
    const cur = this.state.playback.asset; if (!cur) return [];
    // during the living-world idle the picture stands in for the whole idle edge (any of its recorded takes,
    // all the same pose), so joins measured from any of those takes apply
    // during the living-world idle the picture stands in for every recorded idle take at this spot (all the same
    // pose, and the exit blends anyway), so a join measured from any of them applies
    const curs = this.compositor?.active
      ? [...new Set(this.edgesFrom(this.state.scene.beat).filter(e => e.action === 'IDLE' && this.camOk(e)).flatMap(e => e.assets).concat(this.currentEdge?.assets || [cur]))]
      : [cur];
    const ok = new Set(['exact_continuation', 'strong']);   // 'acceptable' joins measured up to MAD 33 in Chrome: too visible for a fallback
    const out = [];
    for (const e of edges) {
      if (!actions.some(a => e.action === a || e.accepts?.includes(a)) || e.kind === 'idle' || e.action === 'AUTO') continue;
      const hit = e.assets.some(id => curs.some(c => { const t = this.sel.score(c, this.sel.resolve(id)); return t && typeof t === 'object' && ok.has(t.class); }));
      if (hit) out.push(e);
    }
    return out;
  }
  // Several recorded moves may answer the same input from this pose (different takes): take the one whose
  // footage joins best with what is on screen (offline transition score), so seams stay as clean as possible.
  bestEdge(edges) {
    if (edges.length < 2) return edges[0];
    const cur = this.state.playback.asset; let best = edges[0], bs = -1;
    for (const e of edges) { const p = this.sel.pick(e, cur); const sc = p ? (p.transition?.score ?? 0.5) : -1; if (sc > bs) { bs = sc; best = e; } }
    return best;
  }
  // A real game camera turns whichever way you push. Footage exists for some of the 8 directions at each
  // spot, so a push that has none snaps to the neighbouring direction (45° either side) nearest the stick's
  // actual angle, instead of refusing. Never further: pushing down never plays a look up.
  snapCandidates(action, x = 0, y = 0) {
    const c = this.candidates(action); if (c.length) return { action, c };
    const m = /^(CAM_LOOK|MOVE)_(.+)$/.exec(action); if (!m) return { action, c };
    const ring = m[1] === 'CAM_LOOK' ? ['UP', 'UP_RIGHT', 'RIGHT', 'DOWN_RIGHT', 'DOWN', 'DOWN_LEFT', 'LEFT', 'UP_LEFT']
      : ['FORWARD', 'FORWARD_RIGHT', 'RIGHT', 'BACKWARD_RIGHT', 'BACKWARD', 'BACKWARD_LEFT', 'LEFT', 'FORWARD_LEFT'];
    const i = ring.indexOf(m[2]); if (i < 0) return { action, c };
    const ang = Math.hypot(x, y) > 0.2 ? Math.atan2(x, -y) : null;          // stick angle, 0 = up/forward, clockwise
    const sector = k => k * Math.PI / 4, d = a => Math.abs(Math.atan2(Math.sin(a), Math.cos(a)));
    const order = [(i + 1) % 8, (i + 7) % 8].sort((a, b) => ang === null ? 0 : d(sector(a) - ang) - d(sector(b) - ang));
    for (const k of order) {
      // only footage that really is that neighbouring direction (aliases would widen a 45° snap to 90°)
      const alt = `${m[1]}_${ring[k]}`, cc = this.candidates(alt).filter(e => e.action === alt || (e.accepts || []).includes(alt));
      if (cc.length) return { action: alt, c: cc, snapped: true };
    }
    return { action, c };
  }
  tryAction(action, detail) {
    const st = action.startsWith('MOVE_') ? input.state?.ls : input.state?.rs;
    const c = this.snapCandidates(action, st?.x, st?.y).c;
    if (!c.length) return false;
    this.play(this.bestEdge(c), { reason: detail?.held ? 'held' : 'input', action });
    return true;
  }
  onAction(a) {
    if (this.paused || !this.state.scene.beat) return;
    const { action } = a;
    if (action.endsWith('_RELEASE')) return;          // recorded clips play to completion
    if (action === 'CANCEL') return;
    if (this.look?.active && action === 'INTERACT') { this.look.interact(); return; }
    if (this.look?.active && /^(CAM|MOVE)_/.test(action)) { this.lastInputAt = performance.now(); return; }   // the free camera reads the sticks directly
    if (action.startsWith('BUTTON_')) return this.unsupported(action, 'button has no gameplay action in this scene');
    metrics.markInput(action); this.lastInputAt = performance.now();
    const cur = this.currentEdge;
    const interruptible = !cur || this.state.playback.holding || cur.interruptible !== false;
    const c = this.snapCandidates(action, a.x, a.y).c;
    if (!c.length) { metrics.pendingInput = null; return this.unsupported(action); }
    // the stick is driving the clip on screen: along/against it is handled by direct control; anything else
    // waits for this move to finish (sped up) instead of cutting into it mid-way
    const ctl = this.control.shouldBuffer(action);
    if (ctl === 'handled') return;
    if (ctl) { this.buffered = { action, t: performance.now() }; return; }
    if (this.busy || !interruptible) { this.buffered = { action, t: performance.now() }; return; }
    this.play(this.bestEdge(c), { reason: 'input', action });
  }
  unsupported(action, why) {
    const rec = { action, beat: this.state.scene.beat, cam: this.state.camera.pos, why: why || 'no footage for this action in this state' };
    metrics.push('unsupported', rec);
    try { const all = JSON.parse(localStorage.getItem(MISSING_KEY) || '{}'); const k = `${rec.beat}|${rec.cam}|${action}`; all[k] = (all[k] || 0) + 1; localStorage.setItem(MISSING_KEY, JSON.stringify(all)); } catch { /* ignore */ }
    if (settings.get('devUnsupportedToasts')) this.hud?.toast(action.startsWith('BUTTON_') ? `${action.slice(7)} has no action here. ${this.availableHint()}`
      : `No footage yet: ${action.replace('CAM_LOOK_', 'look ').replace('MOVE_', 'walk ').replace(/_/g, ' ').toLowerCase()} here. ${this.availableHint()}`, 'info');
  }
  // What the player CAN do from here, so a missing clip never feels like being stuck.
  available() {
    const out = new Set(); const edges = this.edgesFrom(this.state.scene.beat);
    for (const e of edges) if (e.action !== 'IDLE' && e.action !== 'AUTO' && this.camOk(e)) out.add(e.action);
    for (const e of this.measuredJoins(edges, [...new Set(edges.map(x => x.action))])) out.add(e.action);
    return [...out];
  }
  availableHint() {
    const NAMES = { CAM_LOOK_LEFT: 'look left', CAM_LOOK_RIGHT: 'look right', CAM_LOOK_UP: 'look up', CAM_LOOK_DOWN: 'look down', CAM_LOOK_UP_RIGHT: 'look up-right',
      CAM_LOOK_DOWN_LEFT: 'look down-left', MOVE_FORWARD: 'walk forward', MOVE_BACKWARD: 'turn around / walk back', MOVE_FORWARD_LEFT: 'walk forward-left',
      MOVE_LEFT: 'walk left', MOVE_RIGHT: 'walk right', INTERACT: 'interact', CAM_LOOK_DOWN_RIGHT: 'look down-right', CAM_LOOK_UP_LEFT: 'look up-left' };
    const a = this.available(); return a.length ? 'Available: ' + a.map(x => NAMES[x] || x.toLowerCase().replace(/_/g, ' ')).join(', ') + '.' : '';
  }
  // Preload likely next clips: auto-chain first, then actions possible from the next state, ordered by
  // what the player is currently holding.
  preload() {
    const e = this.currentEdge; const S = this.state;
    const beatAfter = e?.to || S.scene.beat; const camAfter = e?.cam_to || S.camera.pos;
    const next = this.scene.edges.filter(x => x.from === beatAfter && this.camOk(x, camAfter));
    const heldDir = input.lastCam || input.lastMove;
    // what a thumb is most likely to do next gets the decoded slots: a forced continuation, the direction being
    // held, then the main look/walk moves; idles last while the living-world idle is covering the wait
    const first = ['CAM_LOOK_RIGHT', 'CAM_LOOK_LEFT', 'MOVE_BACKWARD', 'MOVE_FORWARD', 'CAM_LOOK_UP_LEFT', 'CAM_LOOK_DOWN_RIGHT'];
    for (const j of this.measuredJoins(next, first)) if (!next.includes(j)) next.push(j);
    // the reversed twin of the camera piece on screen, so pushing back the other way is instant
    const mid = e && (/^flr_/.test(e.id) ? e.id.replace(/^flr_/, 'fl_') : /^fl_/.test(e.id) ? e.id.replace(/^fl_/, 'flr_') : null);
    const mirror = mid && this.scene.edges.find(x => x.id === mid); if (mirror) next.unshift(mirror);
    const rank = x => x === mirror ? 0.5 : x.action === 'AUTO' ? 0 : x.action === heldDir ? 1 : first.includes(x.action) ? 2 + first.indexOf(x.action) / 10 : x.action === 'IDLE' ? (this.compositor?.active ? 9 : 3) : 5;
    next.sort((a, b) => rank(a) - rank(b));
    const seen = new Set(), picks = next.map(x => this.sel.pick(x, S.playback.asset)).filter(p => p && !seen.has(p.id) && seen.add(p.id));
    S.playback.next = picks.map(p => p.id);
    picks.forEach((p, i) => this.loader.get(p.variant, { priority: i < 2 }).then(url => { if (i < this.stage.slots.length - 1) return this.stage.prepare(p.id, url); }).catch(() => {}));
  }
  pause() { this.paused = true; this.look?.pause(); this.stage.pause(); this.compositor?.pause(); input.enabled.gameplay = false; }
  resume() { this.paused = false; this.look?.resume(); this.stage.resume(); this.compositor?.resume(); input.enabled.gameplay = !this.currentEdge?.lock_input; }
  skipCutscene() {
    const e = this.currentEdge; if (!e || !e.skippable) return false;
    metrics.push('transitions', { kind: 'skip', from: e.id, ms: 0 });
    if (e.skip_to) {            // skip the whole cinematic chain, not just the current part
      this.state.scene.beat = e.skip_to; if (e.skip_cam) this.state.camera.pos = e.skip_cam;
      this.currentEdge = null; input.enabled.gameplay = true; return this.idle() ?? true;
    }
    this.onEnded(); return true;
  }
}
