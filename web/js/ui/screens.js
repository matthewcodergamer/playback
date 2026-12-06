// Menus and full-screen states: start gate, calibration, layout chooser, main menu, settings, pause,
// scene loading and downloads. All built from DOM, driven by the shared Nav controller.
import { bus } from '../core/bus.js';
import { settings, DEFAULTS } from '../core/settings.js';
import { input } from '../input/input.js';
import { BTN, glyph, keyGlyph } from '../input/glyphs.js';
import { nav } from './nav.js';
import { sfx } from '../audio/ui-audio.js';
import { CATEGORIES } from './settings-def.js';

export const $ = (s, r = document) => r.querySelector(s);
export const h = (html) => { const t = document.createElement('template'); t.innerHTML = html.trim(); return t.content.firstElementChild; };
export const fmtBytes = b => b >= 1073741824 ? (b / 1073741824).toFixed(2) + ' GB' : b >= 1048576 ? (b / 1048576).toFixed(1) + ' MB' : Math.max(0, b / 1024).toFixed(0) + ' KB';

function g(sem) {
  if (input.device === 'keyboard') return keyGlyph({ CONFIRM: 'Enter', CANCEL: 'Esc', ALT: 'R', ADJUST: '← →', TAB: 'Q / E' }[sem]);
  const L = input.layoutKey();
  if (sem === 'ADJUST') return `<svg class="glyph" width="22" height="22" viewBox="0 0 24 24"><path d="M12 3l3 4H9zM12 21l-3-4h6zM3 12l4-3v6zM21 12l-4 3V9z" fill="currentColor"/></svg>`;
  if (sem === 'TAB') return glyph(L, BTN.LB) + glyph(L, BTN.RB);
  return glyph(L, { CONFIRM: BTN.SOUTH, CANCEL: BTN.EAST, ALT: BTN.WEST }[sem]);
}
export function prompts(list) {   // [[label, sem, dim?]]
  return `<div class="prompts">${list.map(([l, s, dim]) => `<div class="pr${dim ? ' dim' : ''}"><span>${l}</span>${g(s)}</div>`).join('')}</div>`;
}

class Screen {
  constructor(root, cls) { this.root = h(`<section class="screen ${cls}" hidden></section>`); root.appendChild(this.root); nav.bindPointer(this); bus.on('device', () => this.reprompt?.()); bus.on('settings', ({ key }) => key === 'controllerLayout' && this.reprompt?.()); }
  show() { this.root.hidden = false; requestAnimationFrame(() => this.root.classList.add('in')); nav.push(this); }
  hide() { this.root.classList.remove('in'); nav.pop(this); setTimeout(() => { if (!this.root.classList.contains('in')) this.root.hidden = true; }, 220); }
}

// ---- Start gate (needed: browsers only allow audio/fullscreen after a user gesture) --------------------
export class StartGate extends Screen {
  constructor(root, { background, onStart }) {
    super(root, 'gate');
    this.root.innerHTML = `<div class="bg" style="background-image:url('${background}')"></div><div class="shade"></div>
      <div class="gate-brand"><div class="wordmark">PLAYBACK</div><div class="sub">Prologue · Prison</div></div>
      <button class="gate-btn" data-nav>Press to Start <span class="gb"></span></button>
      <div class="ad-box gate-ad" data-ad="gate"></div>
      <div class="gate-foot"><span>Unofficial fan project · not affiliated with Rockstar Games</span><span class="ver"></span></div>`;
    this.onSelect = () => onStart();
    this.reprompt();
  }
  reprompt() { $('.gb', this.root).innerHTML = g('CONFIRM'); }
}

// ---- Brightness calibration ----------------------------------------------------------------------------
export class Calibration extends Screen {
  constructor(root, { onDone }) {
    super(root, 'calib');
    this.root.innerHTML = `<div class="calib-panel"><h3>Brightness</h3>
      <div class="row slider focus" data-nav data-adjust data-key="brightness"><div class="lbl">Brightness Level <b></b></div><div class="track"><div class="fill"></div><div class="thumb"></div></div></div>
      <p>Adjust the value until the symbol is barely visible.</p></div>
      <div class="calib-symbol"><svg viewBox="0 0 100 100"><rect x="6" y="6" width="88" height="88" rx="22" fill="#000"/><path d="M38 30 L70 50 L38 70 Z" fill="#000" stroke="var(--sym)" stroke-width="3"/></svg></div>
      <div class="foot"></div>`;
    this.onDone = onDone; this.render(); this.reprompt();
    this.onAdjust = (el, d) => { settings.set('brightness', Math.max(0, Math.min(30, settings.get('brightness') + d))); sfx('adjust'); this.render(); };
    this.onAlt = () => { settings.reset('brightness'); this.render(); };
    this.onSelect = () => { settings.set('calibrated', true); this.onDone(); };
    this.onBack = () => this.onDone();
    this.root.querySelector('.track').addEventListener('pointerdown', e => this.drag(e));
  }
  drag(e) {
    const t = e.currentTarget, set = ev => { const b = t.getBoundingClientRect(); settings.set('brightness', Math.round(Math.max(0, Math.min(1, (ev.clientX - b.left) / b.width)) * 30)); this.render(); };
    set(e); const mv = ev => set(ev), up = () => { removeEventListener('pointermove', mv); removeEventListener('pointerup', up); };
    addEventListener('pointermove', mv); addEventListener('pointerup', up);
  }
  render() {
    const v = settings.get('brightness'); $('b', this.root).textContent = v;
    $('.fill', this.root).style.width = (v / 30 * 100) + '%'; $('.thumb', this.root).style.left = (v / 30 * 100) + '%';
    this.root.style.setProperty('--sym', `rgb(${8 + v * 1.1},${8 + v * 1.1},${8 + v * 1.1})`);
  }
  reprompt() { $('.foot', this.root).innerHTML = prompts([['Adjust', 'ADJUST'], ['Restore Default', 'ALT', settings.get('brightness') === DEFAULTS.brightness], ['Continue', 'CONFIRM'], ['Back', 'CANCEL']]); }
}

// ---- Controller layout chooser (carousel) ----------------------------------------------------------------
export class LayoutChooser extends Screen {
  constructor(root, { onDone }) {
    super(root, 'chooser');
    this.opts = [['auto', 'Automatic', 'Follows whichever controller you use.'], ['xbox', 'Xbox', 'A · B · X · Y, LB/RB, LT/RT. X interacts.'], ['ps5', 'PlayStation 5', 'Cross · Circle · Square · Triangle, L1/R1, L2/R2. Cross interacts.']];
    this.i = Math.max(0, this.opts.findIndex(o => o[0] === settings.get('controllerLayout')));
    this.root.innerHTML = `<div class="chooser-mid"><h1>Controller Layout</h1><div class="car" data-nav data-adjust><button class="arr l">‹</button><span class="val"></span><button class="arr r">›</button></div><div class="dots"></div></div>
      <div class="chooser-preview"></div><p class="chooser-desc"></p><div class="foot"></div>`;
    this.onAdjust = (el, d) => { this.i = (this.i + d + this.opts.length) % this.opts.length; settings.set('controllerLayout', this.opts[this.i][0]); sfx('adjust'); this.render(); };
    this.root.querySelector('.arr.l').onclick = e => { e.stopPropagation(); this.onAdjust(null, -1); };
    this.root.querySelector('.arr.r').onclick = e => { e.stopPropagation(); this.onAdjust(null, 1); };
    this.onSelect = () => onDone(); this.onBack = () => onDone();
    this.render();
  }
  render() {
    const [k, name, desc] = this.opts[this.i];
    $('.val', this.root).textContent = name; $('.chooser-desc', this.root).textContent = desc;
    $('.dots', this.root).innerHTML = this.opts.map((_, j) => `<i class="${j === this.i ? 'on' : ''}"></i>`).join('');
    const L = k === 'auto' ? input.layoutKey() : k;
    $('.chooser-preview', this.root).innerHTML = [BTN.SOUTH, BTN.EAST, BTN.WEST, BTN.NORTH, BTN.LB, BTN.RB, BTN.LT, BTN.RT].map(b => glyph(L, b, { size: 30 })).join('');
    this.reprompt();
  }
  reprompt() { $('.foot', this.root).innerHTML = prompts([['Change', 'ADJUST'], ['Continue', 'CONFIRM']]); }
}

// ---- Main menu ---------------------------------------------------------------------------------------------
export class MainMenu extends Screen {
  constructor(root, { items, onSelect, background, poster }) {
    super(root, 'main');
    this.root.innerHTML = `<video class="bgv" muted playsinline loop></video><div class="shade side"></div>
      <div class="main-left"><div class="wordmark sm">PLAYBACK</div><div class="chapter">Prologue · Prison</div>
      <nav class="menu-list">${items.map(([id, label, sub]) => `<button class="mi" data-nav data-id="${id}"><span>${label}</span>${sub ? `<small>${sub}</small>` : ''}</button>`).join('')}</nav></div>
      <div class="main-info"></div><div class="foot"></div>`;
    this.bgv = $('.bgv', this.root); this.bg = background; if (poster) this.bgv.poster = poster;
    this.onSelect = el => onSelect(el.dataset.id);
    this.reprompt();
  }
  setInfo(html) { $('.main-info', this.root).innerHTML = html; }
  async show() { super.show(); try { if (this.bg && !this.bgv.src) this.bgv.src = await this.bg(); this.bgv.play().catch(() => {}); } catch { /* still poster */ } }
  hide() { super.hide(); this.bgv.pause(); }
  reprompt() { $('.foot', this.root).innerHTML = prompts([['Select', 'CONFIRM']]); }
}

// ---- Settings ------------------------------------------------------------------------------------------------
export class SettingsScreen extends Screen {
  constructor(root, { onAction, onClose }) {
    super(root, 'settings');
    this.onActionCb = onAction; this.onClose = onClose; this.cat = 0;
    this.root.innerHTML = `<div class="set-head"><h1>Settings</h1><div class="tabs"></div></div>
      <div class="set-body"><div class="set-list"></div><aside class="set-desc"><h3></h3><p></p><div class="ad-box set-ad" data-ad="settings"></div></aside></div><div class="foot"></div>`;
    this.onTab = d => { this.cat = (this.cat + d + CATEGORIES.length) % CATEGORIES.length; sfx('move'); this.render(); nav.refresh(); };
    this.onBack = () => this.onClose();
    this.onAdjust = (el, d) => this.adjust(el, d);
    this.onAlt = el => { if (!el?.dataset.key || el.dataset.key.startsWith('_')) return; settings.reset(el.dataset.key); this.renderRow(el); };
    this.onFocus = el => this.describe(el);
    this.onSelect = el => {
      if (el.dataset.tab !== undefined) { this.cat = +el.dataset.tab; this.render(); nav.refresh(); return; }
      const it = this.item(el); if (!it) return;
      if (it.type === 'toggle') { settings.set(it.key, !settings.get(it.key)); this.renderRow(el); }
      else if (it.type === 'choice' || it.type === 'slider') this.adjust(el, 1);
      else if (it.type === 'action') this.onActionCb(it.key);
    };
    bus.on('settings', () => { if (!this.root.hidden) this.root.querySelectorAll('.row[data-key]').forEach(r => this.renderRow(r)); });
    this.render();
  }
  item(el) { return CATEGORIES[this.cat].items.find(i => i.key === el?.dataset.key); }
  render() {
    $('.tabs', this.root).innerHTML = CATEGORIES.map((c, i) => `<button class="tab${i === this.cat ? ' on' : ''}" data-nav data-tab="${i}">${c.label}</button>`).join('');
    const list = $('.set-list', this.root);
    list.innerHTML = CATEGORIES[this.cat].items.map(it => `<div class="row ${it.type}" data-nav data-key="${it.key}" ${it.type === 'slider' || it.type === 'choice' ? 'data-adjust' : ''}>
      <div class="lbl">${it.label}</div><div class="val"></div></div>`).join('');
    list.querySelectorAll('.row').forEach(r => this.renderRow(r));
    list.querySelectorAll('.row.slider').forEach(r => r.addEventListener('pointerdown', e => { if (e.target.closest('.track')) this.drag(e, r); }));
    this.reprompt();
  }
  renderRow(r) {
    const it = this.item(r); if (!it) return; const v = settings.get(it.key); const val = $('.val', r);
    if (it.type === 'slider') { const p = (v - it.min) / (it.max - it.min) * 100; val.innerHTML = `<b>${it.fmt(v)}</b><div class="track"><div class="fill" style="width:${p}%"></div><div class="thumb" style="left:${p}%"></div></div>`; }
    else if (it.type === 'choice') { const i = it.options.findIndex(o => o[0] === v); val.innerHTML = `<span class="arr">‹</span><span class="cv">${it.options[i]?.[1] ?? v}</span><span class="arr">›</span><span class="dots">${it.options.map((_, j) => `<i class="${j === i ? 'on' : ''}"></i>`).join('')}</span>`; }
    else if (it.type === 'toggle') val.innerHTML = `<span class="tog ${v ? 'on' : ''}"><i></i></span><span class="cv">${v ? 'On' : 'Off'}</span>`;
    else val.innerHTML = '<span class="go">›</span>';
  }
  adjust(el, d) {
    const it = this.item(el); if (!it) return;
    if (it.type === 'slider') { const v = Math.round((settings.get(it.key) + d * it.step) / it.step) * it.step; settings.set(it.key, +Math.max(it.min, Math.min(it.max, v)).toFixed(4)); sfx('adjust'); }
    else if (it.type === 'choice') { const i = it.options.findIndex(o => o[0] === settings.get(it.key)); settings.set(it.key, it.options[(i + d + it.options.length) % it.options.length][0]); sfx('adjust'); }
    else if (it.type === 'toggle') { settings.set(it.key, !settings.get(it.key)); sfx('adjust'); }
    this.renderRow(el); this.reprompt();
  }
  drag(e, row) {
    const it = this.item(row), t = $('.track', row);
    const set = ev => { const b = t.getBoundingClientRect(); const p = Math.max(0, Math.min(1, (ev.clientX - b.left) / b.width)); settings.set(it.key, +(Math.round((it.min + p * (it.max - it.min)) / it.step) * it.step).toFixed(4)); this.renderRow(row); };
    set(e); const mv = ev => set(ev), up = () => { removeEventListener('pointermove', mv); removeEventListener('pointerup', up); };
    addEventListener('pointermove', mv); addEventListener('pointerup', up);
  }
  describe(el) { const it = this.item(el); $('.set-desc h3', this.root).textContent = it?.label || CATEGORIES[this.cat].label; $('.set-desc p', this.root).textContent = it?.desc || ''; this.reprompt(); }
  reprompt() {
    const it = this.item(nav.focused?.() || null);
    const def = it && !it.key.startsWith('_') && JSON.stringify(settings.get(it.key)) === JSON.stringify(DEFAULTS[it.key]);
    $('.foot', this.root).innerHTML = prompts([['Category', 'TAB'], ['Adjust', 'ADJUST'], ['Restore Default', 'ALT', !it || def || it.key.startsWith('_')], ['Select', 'CONFIRM'], ['Back', 'CANCEL']]);
  }
}

// ---- Pause --------------------------------------------------------------------------------------------------------
export class PauseMenu extends Screen {
  constructor(root, { onSelect, onBack }) {
    super(root, 'pause');
    this.root.innerHTML = `<div class="pause-panel"><div class="wordmark sm">PAUSED</div><div class="pause-sub"></div>
      <nav class="menu-list">${[['resume', 'Resume'], ['settings', 'Settings'], ['controls', 'Controller Layout'], ['restart', 'Restart Scene'], ['quit', 'Quit to Main Menu']]
        .map(([id, l]) => `<button class="mi" data-nav data-id="${id}"><span>${l}</span></button>`).join('')}</nav></div><div class="ad-box pause-ad" data-ad="pause"></div><div class="ad-box pause-ad2" data-ad="pause2"></div><div class="foot"></div>`;
    this.onSelect = el => onSelect(el.dataset.id); this.onBack = onBack; this.reprompt();
  }
  setSub(t) { $('.pause-sub', this.root).textContent = t; }
  reprompt() { $('.foot', this.root).innerHTML = prompts([['Select', 'CONFIRM'], ['Resume', 'CANCEL']]); }
}

// ---- Loading (real bytes) -------------------------------------------------------------------------------------------
export class LoadingScreen extends Screen {
  constructor(root, { onStart, onRetry, onFullscreen }) {
    super(root, 'loading');
    this.root.innerHTML = `<div class="bg"></div><div class="shade bottom"></div><div class="wordmark sm corner">PLAYBACK</div>
      <button class="fs" title="Fullscreen" aria-label="Fullscreen"><svg viewBox="0 0 24 24"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5" stroke="currentColor" stroke-width="2" fill="none"/></svg></button>
      <div class="ld"><div class="ld-title"><i class="spin"></i><span class="pct">LOADING (0%)</span></div><div class="ld-stage">Preparing…</div><div class="ld-meta"></div></div>
      <button class="ld-start" data-nav hidden>START <span class="gb"></span></button><div class="ld-ready" hidden>READY TO START</div>
      <button class="ld-retry" data-nav hidden>RETRY</button><div class="bar"><i></i></div><div class="ad-box loading-ad" data-ad="loading"></div><div class="ad-box loading-ad2" data-ad="loading2"></div>`;
    this.onSelect = el => el.classList.contains('ld-retry') ? onRetry() : onStart();
    $('.fs', this.root).onclick = onFullscreen;
    this.reprompt();
  }
  setBackground(url) { $('.bg', this.root).style.backgroundImage = `url('${url}')`; }
  progress({ done, total, label, speed, files, ready }) {
    const p = total ? Math.min(100, Math.floor(done / total * 100)) : 0;
    $('.pct', this.root).textContent = ready ? 'LOADED (100%)' : `LOADING (${p}%)`;
    if (label) $('.ld-stage', this.root).textContent = label;
    $('.ld-meta', this.root).textContent = total ? `${fmtBytes(done)} / ${fmtBytes(total)}${speed ? ` · ${fmtBytes(speed)}/s` : ''}${files ? ` · ${files} file${files > 1 ? 's' : ''}` : ''}` : '';
    $('.bar i', this.root).style.width = (ready ? 100 : p) + '%';
    $('.ld-start', this.root).hidden = !ready; $('.ld-ready', this.root).hidden = !ready; $('.spin', this.root).hidden = !!ready;
    if (ready) nav.refresh();
  }
  error(msg) { $('.ld-stage', this.root).textContent = msg; $('.ld-retry', this.root).hidden = false; $('.spin', this.root).hidden = true; nav.refresh(); sfx('error'); }
  reprompt() { $('.gb', this.root).innerHTML = g('CONFIRM'); }
}

// ---- Downloads dialog -------------------------------------------------------------------------------------------------
export class Downloads extends Screen {
  constructor(root, { loader, sets, onClose }) {
    super(root, 'downloads');
    this.loader = loader; this.sets = sets;
    this.root.innerHTML = `<div class="dl-panel"><h1>Downloads &amp; Storage</h1><div class="dl-storage"></div><div class="dl-list"></div><div class="dl-prog"></div><div class="ad-box dl-ad" data-ad="downloads"></div></div><div class="foot"></div>`;
    this.onBack = onClose; this.onSelect = el => this.run(el.dataset.id);
    this.reprompt();
  }
  async show() { super.show(); await this.render(); nav.refresh(); }
  async render() {
    const est = await this.loader.estimate();
    $('.dl-storage', this.root).innerHTML = `<div>Cached by Playback: <b>${fmtBytes(this.loader.cachedBytes())}</b></div>` +
      (est ? `<div>Browser storage used ${fmtBytes(est.usage || 0)} of ${fmtBytes(est.quota || 0)} available to this site</div>` : '<div>Storage estimate unavailable in this browser</div>') +
      '<div class="note">Browser storage can be cleared by the browser under pressure; downloads are requested as persistent where supported.</div>';
    $('.dl-list', this.root).innerHTML = this.sets().map(s => { const left = s.variants.filter(v => !this.loader.isCached(v)); const need = left.reduce((a, v) => a + v.bytes, 0);
      return `<button class="mi dl" data-nav data-id="${s.id}"><span>${s.label}</span><small>${s.variants.length} files · ${fmtBytes(s.variants.reduce((a, v) => a + v.bytes, 0))} total · ${left.length ? fmtBytes(need) + ' to download' : 'downloaded'}</small></button>`; }).join('') +
      `<button class="mi dl" data-nav data-id="_clear"><span>Clear Downloaded Data</span><small>Removes all downloaded game data from this browser</small></button>`;
  }
  async run(id) {
    if (id === '_clear') { await caches.delete('playback-media-v1'); localStorage.removeItem('playback.cache.index'); this.loader.index = {}; this.loader.urls.clear(); return this.render(); }
    const s = this.sets().find(x => x.id === id); if (!s) return;
    const est = await this.loader.estimate(); const need = s.variants.filter(v => !this.loader.isCached(v)).reduce((a, v) => a + v.bytes, 0);
    if (est && est.quota && est.quota - est.usage < need * 1.1) { $('.dl-prog', this.root).textContent = `Not enough storage: need ${fmtBytes(need)}, ${fmtBytes(est.quota - est.usage)} available.`; sfx('error'); return; }
    const p = $('.dl-prog', this.root);
    try {
      await this.loader.downloadSet(s.variants, ({ done, total, speed, files }) => { p.innerHTML = `<div class="bar"><i style="width:${total ? done / total * 100 : 100}%"></i></div>${fmtBytes(done)} / ${fmtBytes(total)} · ${fmtBytes(speed || 0)}/s · ${files} files`; });
      p.textContent = 'Download complete and verified (SHA-256).'; sfx('confirm');
    } catch (e) { p.textContent = 'Download failed: ' + e.message; sfx('error'); }
    this.render();
  }
  reprompt() { $('.foot', this.root).innerHTML = prompts([['Download', 'CONFIRM'], ['Back', 'CANCEL']]); }
}
