// The cell's sound: every sound comes from its own place in the room, heard from where the camera is.
let ctx = null, out, buf, room, S, voice = null, armed = false; const D2R = Math.PI / 180;
export const heard = [];                                        // what was started and when, for the tests
export const PLACE = { window: [21.5, -5, 15], toilet: [-8.2, -8, 57.5] };   // the bunk the voice comes from, and the steel toilet
export let muted = false; try { muted = localStorage.getItem('cellMuted') === '1'; } catch { /* private window */ }
export function prepare(sound, a, b) { S = sound; armed = [a, b]; }
export async function unlock() {                                // inside a tap: phones allow sound only then
  if (ctx) { if (ctx.state !== 'running') ctx.resume(); return; } const AC = window.AudioContext || window.webkitAudioContext; if (!AC || !armed) return;
  ctx = new AC(); out = ctx.createGain(); out.gain.value = muted ? 0 : 1; const lim = ctx.createDynamicsCompressor(); lim.threshold.value = -8; lim.ratio.value = 6; out.connect(lim); lim.connect(ctx.destination); ctx.resume();
  const dec = (a) => new Promise((y, n) => { const p = ctx.decodeAudioData(a.slice(0), y, n); if (p && p.catch) p.catch(n); });
  [buf, room] = await Promise.all(armed.map(dec)); const s = ctx.createBufferSource(), g = ctx.createGain(); s.buffer = room; s.loop = true; [s.loopStart, s.loopEnd] = S.loop; g.gain.value = 0; g.gain.setTargetAtTime(.55, ctx.currentTime, .8); s.connect(g); g.connect(out); s.start(0, S.loop[0]);
  document.addEventListener('visibilitychange', () => (document.hidden ? ctx.suspend() : ctx.resume()));
}
export const ready = () => !!room;
export function setMuted(m) { muted = m; try { localStorage.setItem('cellMuted', m ? '1' : '0'); } catch { /* private window */ } if (out) out.gain.setTargetAtTime(m ? 0 : 1, ctx.currentTime, .05); }
const aim = (o, k, p) => { if (o[k + 'X']) { o[k + 'X'].value = p[0]; o[k + 'Y'].value = p[1]; o[k + 'Z'].value = p[2]; } };
function play(name, at, gain, rate = 1) {
  heard.push([name, performance.now()]); if (!room) return null; const [t, d] = S.at[name], s = ctx.createBufferSource(), g = ctx.createGain(), p = ctx.createPanner(); s.buffer = buf; s.playbackRate.value = rate; g.gain.setValueAtTime(0, ctx.currentTime); g.gain.linearRampToValueAtTime(gain, ctx.currentTime + .012);
  p.panningModel = 'equalpower'; p.distanceModel = 'inverse'; p.refDistance = 16; p.rolloffFactor = .55; if (p.positionX) aim(p, 'position', at); else p.setPosition(...at); s.connect(g); g.connect(p); p.connect(out); s.start(0, t, d); return s;
}
export function listen(c, yaw, pitch) { if (!ctx) return; const l = ctx.listener, f = [Math.sin(yaw * D2R) * Math.cos(pitch * D2R), Math.sin(pitch * D2R), -Math.cos(yaw * D2R) * Math.cos(pitch * D2R)]; if (l.positionX) { aim(l, 'position', c); aim(l, 'forward', f); l.upX.value = 0; l.upY.value = 1; l.upZ.value = 0; } else { l.setPosition(...c); l.setOrientation(...f, 0, 1, 0); } }
let lastStep = -1;
export function step(at, speed) { let k = Math.floor(Math.random() * 8); if (k === lastStep) k = (k + 3) % 8; lastStep = k; play('step' + k, at, .30 + .5 * Math.min(1, speed), .95 + Math.random() * .1); }
// a recorded exchange with its lines on the screen
let said = null; export function talk(name) { if (voice) try { voice.stop(); } catch { /* already over */ } voice = play(name, PLACE[name], name === 'window' ? 1.15 : 1.35); said = { name, t: performance.now() }; }
export function hush() { if (voice) try { voice.stop(); } catch { /* already over */ } voice = null; said = null; }
export function line() { if (!said) return ''; const t = (performance.now() - said.t) / 1000, L = S.say[said.name], q = L.find(([a, b]) => t >= a && t < b); if (t > L[L.length - 1][1] + .2) said = null; return q ? q[2] : ''; }
