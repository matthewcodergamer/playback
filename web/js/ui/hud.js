// In-game HUD: context prompts (correct glyphs for the active controller), toasts, skip hint and the
// diagnostics overlay. Nothing here is baked into the footage.
import { bus } from '../core/bus.js';
import { settings } from '../core/settings.js';
import { metrics } from '../core/metrics.js';
import { input } from '../input/input.js';
import { glyph, keyGlyph } from '../input/glyphs.js';
import { sfx } from '../audio/ui-audio.js';

export function semGlyph(sem) {
  if (input.device === 'keyboard') return keyGlyph({ INTERACT: 'E', CONFIRM: 'Enter', CANCEL: 'Esc', PAUSE: 'Esc', SECONDARY: 'R', SKIP: 'Space' }[sem] || sem);
  return glyph(input.layoutKey(), input.binding(sem === 'SKIP' ? 'CONFIRM' : sem));
}

export class Hud {
  constructor(root) {
    this.root = root;
    root.innerHTML = `<div class="hud-prompt" hidden></div><div class="hud-toasts"></div><button class="hud-skip" hidden></button><div class="hud-hint" hidden></div><div class="hud-ask" hidden></div>
      <div class="hud-buffer" hidden><i></i>Buffering</div><pre class="hud-diag" hidden></pre>`;
    this.p = root.querySelector('.hud-prompt'); this.t = root.querySelector('.hud-toasts');
    this.diag = root.querySelector('.hud-diag'); this.skip = root.querySelector('.hud-skip'); this.buf = root.querySelector('.hud-buffer');
    this.cur = null; this.onSkip = null;
    this.skip.addEventListener('pointerdown', e => { e.preventDefault(); e.stopPropagation(); this.onSkip?.(); });
    this.askEl = root.querySelector('.hud-ask'); root.parentNode.appendChild(this.askEl);   // above the touch pads, or taps would land on the invisible LOOK pad
     bus.on('look-ask', a => this.ask(a)); bus.on('device', () => { this.prompt(this.cur, true); this.ask(this.asked); });
    addEventListener('keydown', e => { const n = +e.key; if (this.asked && n >= 1 && n <= this.asked.length) bus.emit('look-answer', this.asked[n - 1].id); });
    this.askEl.addEventListener('pointerdown', e => { const b = e.target.closest('button'); if (!b) return; e.preventDefault(); e.stopPropagation(); bus.emit('look-answer', b.dataset.id); });
    bus.on('settings', ({ key }) => { if (key === 'controllerLayout') this.prompt(this.cur, true); if (key === 'showDiagnostics') this.diag.hidden = !settings.get('showDiagnostics'); });
    bus.on('ui-diag', () => settings.set('showDiagnostics', !settings.get('showDiagnostics')));
    bus.on('buffering', b => { this.buf.hidden = !b; });
    this.diag.hidden = !settings.get('showDiagnostics');
  }
  prompt(p, refresh) {
    if (!refresh && JSON.stringify(p) !== JSON.stringify(this.cur) && p) sfx('notify');
    this.cur = p;
    if (!p) { this.p.hidden = true; return; }
    this.p.innerHTML = `<span>${p.text}</span>${semGlyph(p.sem)}`; this.p.hidden = false;
  }
  // answers in a talk: tap one, press its button, or its number on a keyboard
  ask(items) {
    if (items && items !== this.asked) sfx('notify'); this.asked = items || null; this.askEl.hidden = !items; if (!items) return;
    this.askEl.innerHTML = items.map((a, i) => `<button type="button" data-id="${a.id}"><span>${a.text}</span>${input.device === 'keyboard' ? keyGlyph(i + 1) : glyph(input.layoutKey(), a.btn)}</button>`).join('');
  }
  hint(text) { const el = this.root.querySelector('.hud-hint'); el.hidden = !text; if (text) el.textContent = text; }
  skipHint(on) { this.skip.hidden = !on; if (on) this.skip.innerHTML = `<span>Skip</span>${semGlyph('SKIP')}`; }
  toast(msg, kind = 'info') {
    const el = document.createElement('div'); el.className = `toast ${kind}`; el.textContent = msg; this.t.appendChild(el);
    while (this.t.children.length > 1) this.t.firstChild.remove();   // one notice at a time: stacked toasts covered the picture
    setTimeout(() => el.classList.add('out'), 2600); setTimeout(() => el.remove(), 3100);
  }
  renderDiag(engine, stage, loader, quality) {
    if (this.diag.hidden) return;
    const S = engine.state, lat = metrics.stat('latency'), tr = metrics.stat('transitions'), q = stage.quality();
    const lastSeam = metrics.session.seams.filter(s => s.kind === 'cut_diff').slice(-1)[0];
    this.diag.textContent = [
      `scene   ${S.scene.id} / beat ${S.scene.beat}`,
      `char    ${S.character.state}    camera ${S.camera.pos}${S.camera.moving ? ' (moving)' : ''}`,
      `clip    ${S.playback.asset || '-'}  t=${stage.time().toFixed(2)}/${stage.duration().toFixed(2)}${S.playback.holding ? '  HOLD (no idle footage)' : ''}`,
      `edge    ${S.playback.edge || '-'}`,
      `next    ${(S.playback.next || []).join(', ') || '-'}`,
      `variant ${S.playback.variant || '-'}  (pref ${quality.preferred()}${quality.downgraded ? ', downgraded: ' + quality.reason : ''})`,
      `frames  presented ${stage.fps ?? '-'} fps   dropped ${q ? q.dropped + '/' + q.total : 'n/a'}`,
      `latency input->frame ${lat ? `p50 ${lat.p50}ms p95 ${lat.p95}ms (n=${lat.n})` : 'no samples'}`,
      `switch  ${tr ? `p50 ${tr.p50}ms p95 ${tr.p95}ms` : '-'}   last seam MAD ${lastSeam ? lastSeam.mad : '-'}`,
      `input   ${input.device} / ${input.layoutKey()}  LS ${input.state.ls.x.toFixed(2)},${input.state.ls.y.toFixed(2)}  RS ${input.state.rs.x.toFixed(2)},${input.state.rs.y.toFixed(2)}`,
      `cache   ${(loader.cachedBytes() / 1048576).toFixed(1)} MB   unsupported ${metrics.session.unsupported.length}   buffering ${metrics.session.buffering.length}`,
    ].join('\n');
  }
}
