// Direct control: the sticks drive the clip on screen, frame by frame, the way a game camera follows a thumb.
//   camera pieces  push along the move -> it plays, faster the further you push (0.6x-1.3x)
//                  let go              -> it eases to a stop on the frame you are on
//                  push the other way  -> it turns back from that exact frame (the reversed copy of the same
//                                         footage, entered at the mirrored time: no jump)
//                  push sideways       -> the piece finishes quickly and the new direction follows
//                  leave it ~1.4 s away from a living pose -> the camera recentres behind Lucia (as in GTA) and
//                                         lands on the living window idle
//   walking        plays only while the stick is held; let go and she stops; leave it and she settles into her
//                  next standing spot instead of freezing mid-stride
// Scripted moments (cinematics, AUTO steps, interactions) still play as recorded.
import { bus } from '../core/bus.js';
import { input } from '../input/input.js';
import { metrics } from '../core/metrics.js';
import { settings } from '../core/settings.js';

const S2 = Math.SQRT1_2;
const DIR = { UP: [0, -1], UP_RIGHT: [S2, -S2], RIGHT: [1, 0], DOWN_RIGHT: [S2, S2], DOWN: [0, 1], DOWN_LEFT: [-S2, S2], LEFT: [-1, 0], UP_LEFT: [-S2, -S2],
  FORWARD: [0, -1], FORWARD_RIGHT: [S2, -S2], BACKWARD: [0, 1], BACKWARD_LEFT: [-S2, S2], FORWARD_LEFT: [-S2, -S2], BACKWARD_RIGHT: [S2, S2] };
const dirOf = a => DIR[String(a || '').replace(/^CAM_LOOK_|^MOVE_/, '')] || null;

export class DirectControl {
  constructor(engine, { hubBeat, hubCam }) {
    Object.assign(this, { e: engine, hubBeat, hubCam });
    this.rate = 1; this.stoppedAt = 0; this.recentering = false; this.settling = false; this.lastTouch = performance.now();
    bus.on('input-frame', st => this.frame(st));
    bus.on('edge', ({ reason }) => { this.rate = reason === 'recenter' ? 1.35 : 1; this.stoppedAt = 0; this.settling = false; if (reason !== 'recenter') this.recentering = false; });
  }
  kind(edge) {
    if (!edge || edge.action === 'AUTO' || edge.action === 'IDLE' || edge.kind === 'cutscene' || edge.kind === 'interact') return null;
    if (edge.kind === 'camera') return 'cam';
    if (edge.kind === 'move' && String(edge.action).startsWith('MOVE_')) return 'walk';
    return null;
  }
  controllable() { if (settings.get('directControl') === false) return null; const k = this.kind(this.e.currentEdge); const v = this.e.stage.cur?.v; return k && v && !v.ended && !this.e.compositor?.active && !this.e.look?.active ? k : null; }
  // engine asks: should this new input wait for the current piece instead of cutting into it mid-move?
  shouldBuffer(action) {
    const k = this.controllable(); if (!k) return false;
    const cur = dirOf(this.e.currentEdge.action), d = dirOf(action);
    if (k === 'cam' && cur && d && String(action).startsWith('CAM_')) { const dot = cur[0] * d[0] + cur[1] * d[1]; if (dot > 0.6 || dot < -0.6) return 'handled'; }
    if (k === 'walk' && String(action).startsWith('MOVE_') && cur && d && cur[0] * d[0] + cur[1] * d[1] > 0.6) return 'handled';
    return true;
  }
  frame(st) {
    const e = this.e; if (e.paused || e.busy) return;
    const stickAny = Math.max(st.rs.m || 0, st.ls.m || 0);
    if (stickAny > 0.3) { this.lastTouch = performance.now(); if (this.recentering) { this.recentering = false; metrics.push('transitions', { kind: 'recenter_cancel', ms: 0 }); } }
    const k = this.controllable(), v = e.stage.cur?.v;
    if (!k) { this.maybeRecenter(); return; }
    const edge = e.currentEdge, d = dirOf(edge.action) || dirOf(edge.accepts?.[0]); if (!d) return;
    const s = k === 'cam' ? st.rs : st.ls, along = s.x * d[0] + s.y * d[1], side = Math.max(0, (s.m || 0) - Math.abs(along));
    if (k === 'cam' && along < -0.45 && !this.recentering) { this.reverse(); return; }
    let target;
    if (this.recentering) target = 1.35;
    else if (this.settling || e.buffered) target = 1.8;                     // finish this step, then the next input
    else if (along > 0.3) target = 0.6 + 0.7 * Math.min(1, along);
    else if (side > 0.5) target = 1.8;
    else target = 0;
    this.rate += (target - this.rate) * (target < this.rate ? 0.45 : 0.3);
    if (this.rate < 0.15) { if (!v.paused) { v.pause(); this.stoppedAt = performance.now(); } }
    else {
      const r = Math.max(0.5, Math.min(2, this.rate)); if (Math.abs(v.playbackRate - r) > 0.02) v.playbackRate = r;
      if (v.paused) { v.play().catch(() => {}); this.stoppedAt = 0; }
    }
    // nothing moves without the player: auto-recentre and walk-settle exist only as opt-in settings
    if (v.paused && this.stoppedAt && performance.now() - this.lastTouch > 1500 && settings.get('autoRecenter')) {
      if (k === 'walk') this.settling = true; else this.recenter();
    }
  }
  // Same footage played backwards, entered at the mirrored time: the picture does not change, the motion does.
  async reverse() {
    const e = this.e, edge = e.currentEdge, v = e.stage.cur?.v; if (!edge || !v || this.reversing) return false;
    const mid = /^flr_/.test(edge.id) ? edge.id.replace(/^flr_/, 'fl_') : /^fl_/.test(edge.id) ? edge.id.replace(/^fl_/, 'flr_') : null;
    const mirror = mid && e.scene.edges.find(x => x.id === mid); if (!mirror) { this.rate = 0; return false; }
    const pick = e.sel.pick(mirror, null); if (!pick) return false;
    this.reversing = true;
    try {
      const at = Math.max(0, (v.duration || 0) - v.currentTime - 0.034);
      await e.playAt(mirror, pick, at, this.recentering ? 'recenter' : 'reverse');
    } finally { this.reversing = false; }
    return true;
  }
  // Recentre: back to the hub framing at the hub beat, by the shortest chain of camera moves.
  recenter() {
    const e = this.e, S = e.state;
    if (this.recentering || S.scene.beat !== this.hubBeat || !this.hubCam) return;
    if (S.camera.pos === this.hubCam && !this.controllable()) return;
    this.recentering = true; metrics.push('transitions', { kind: 'recenter', from: S.camera.pos, ms: 0 });
    if (this.controllable() && this.e.stage.cur.v.paused) {
      // stopped mid-move: carry on if this move already heads home, otherwise turn it back on the same frame
      const cur = e.currentEdge, cost = p => p === this.hubCam ? 0 : (this.route(p, this.hubCam) || []).reduce((a, x) => a + (this.e.m.assets[x.assets[0]]?.actual?.duration || 1.2), 0) || Infinity;
      const ahead = cost(cur.cam_to), back = cost(Array.isArray(cur.cam_from) ? cur.cam_from[0] : cur.cam_from);
      if (Math.min(ahead, back) > 2.2) return this.blendHome();
      if (ahead <= back) { this.rate = 1.35; this.e.stage.cur.v.play().catch(() => {}); return; }
      this.reverse().then(ok => { if (!ok) { this.rate = 1.35; this.e.stage.cur.v.play().catch(() => {}); } }); return;
    }
    this.step();
  }
  maybeRecenter() {
    const e = this.e, S = e.state; if (settings.get('directControl') === false) return;
    if (this.recentering || e.compositor?.active || e.look?.active || S.scene.beat !== this.hubBeat || S.camera.pos === this.hubCam) return;
    if (!settings.get('autoRecenter')) return;
    if (!S.playback.holding && e.currentEdge?.action === 'IDLE') return;   // a living idle here: stay, like a real camera
    if (performance.now() - this.lastTouch > 1500 && !e.busy) this.recenter();
  }
  // called by the engine when a clip ends while recentring; returns true if it played the next step
  step() {
    const e = this.e, S = e.state; if (!this.recentering) return false;
    if (S.camera.pos === this.hubCam) { this.recentering = false; return false; }
    const path = this.route(S.camera.pos, this.hubCam);
    const cost = (path || []).reduce((a, x) => a + (e.m.assets[x.assets[0]]?.actual?.duration || 1.2), 0);
    // a long detour through other angles would look like a tour, not a recentre: blend straight home instead
    if (!path?.length || cost > 2.2) return this.blendHome();
    e.play(path[0], { reason: 'recenter' }); return true;
  }
  blendHome() {
    const e = this.e; this.recentering = false;
    metrics.push('transitions', { kind: 'recenter_blend', from: e.state.camera.pos, ms: 0 });
    e.state.camera.pos = this.hubCam; e.idle({ blend: true }); return true;
  }
  route(from, to) {
    const edges = this.e.edgesFrom(this.hubBeat).filter(x => x.kind === 'camera' && (!x.to || x.to === this.hubBeat) && x.cam_to && this.e.sel.pick(x, null));
    const dist = new Map([[from, 0]]), prev = new Map(), todo = [from];
    while (todo.length) {
      todo.sort((a, b) => dist.get(a) - dist.get(b)); const p = todo.shift(); if (p === to) break;
      for (const x of edges) {
        const cf = Array.isArray(x.cam_from) ? x.cam_from : [x.cam_from]; if (!cf.includes(p)) continue;
        const a = this.e.m.assets[x.assets[0]], w = (a?.actual?.duration || 1.2) + (x.synthetic ? 0.3 : 0);
        const nd = dist.get(p) + w;
        if (!dist.has(x.cam_to) || nd < dist.get(x.cam_to)) { dist.set(x.cam_to, nd); prev.set(x.cam_to, [x, p]); todo.push(x.cam_to); }
      }
    }
    if (!prev.has(to)) return null;
    const out = []; let c = to; while (c !== from) { const [x, p] = prev.get(c); out.unshift(x); c = p; if (out.length > 40) break; }
    return out;
  }
}
