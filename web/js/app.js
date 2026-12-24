// Playback bootstrap: wires input, media, engine and interface together.
import { bus } from './core/bus.js';
import { settings } from './core/settings.js';
import { metrics } from './core/metrics.js';
import { input } from './input/input.js';
import { BTN } from './input/glyphs.js';
import { TouchController } from './input/touch.js';
import { VideoStage } from './media/player.js';
import { AssetLoader } from './media/loader.js';
import { Quality } from './media/quality.js';
import { Engine } from './engine/engine.js';
import { Compositor } from './media/compositor.js';
import { LookField } from './media/lookfield.js';
import { ads } from './ads/ads.js';
import { mixer } from './audio/mixer.js';
import { sfx } from './audio/ui-audio.js';
import { Hud } from './ui/hud.js';
import { nav } from './ui/nav.js';
import { $, fmtBytes, StartGate, Calibration, LayoutChooser, MainMenu, SettingsScreen, PauseMenu, LoadingScreen, Downloads } from './ui/screens.js';

const SAVE = 'playback.save.v1';
const app = { mode: 'boot' };
window.__playback = app;   // test & diagnostics hook

async function fetchJSON(url, onProgress) {
  const res = await fetch(url, { cache: 'no-cache' }); if (!res.ok) throw new Error(`${url}: HTTP ${res.status}`);
  const total = +res.headers.get('Content-Length') || 0; const reader = res.body.getReader(); const chunks = []; let got = 0;
  for (;;) { const { done, value } = await reader.read(); if (done) break; chunks.push(value); got += value.length; onProgress?.(got, total); }
  return JSON.parse(new TextDecoder().decode(await new Blob(chunks).arrayBuffer()));
}

function applyVisualSettings() {
  const b = settings.get('brightness');
  document.documentElement.style.setProperty('--brightness', (0.7 + b * 0.02).toFixed(3));
  document.documentElement.style.setProperty('--text-scale', settings.get('textScale'));
  document.body.classList.toggle('hc', settings.get('highContrast'));
  document.body.classList.toggle('rm', settings.get('reduceMotion'));
}

// iPhone Safari has no fullscreen for web pages (requestFullscreen does not exist there; iPad has it).
// The real fullscreen on iPhone is the home-screen app (app.webmanifest display: fullscreen), so the button
// explains that instead of silently doing nothing. Auto-fullscreen on start stays silent.
const IS_STANDALONE = matchMedia('(display-mode: fullscreen), (display-mode: standalone)').matches || navigator.standalone === true;
async function fullscreen(explicit = true) {
  const el = document.documentElement, req = el.requestFullscreen || el.webkitRequestFullscreen;
  const cur = document.fullscreenElement || document.webkitFullscreenElement;
  if (!req) { if (explicit && !IS_STANDALONE) fullscreenHelp(); return; }
  try {
    if (!cur) { await req.call(el, { navigationUI: 'hide' }); await screen.orientation?.lock?.('landscape').catch(() => {}); }
    else await (document.exitFullscreen || document.webkitExitFullscreen).call(document);
  } catch { if (explicit) fullscreenHelp(); }
}
function fullscreenHelp() {
  let d = $('#fs-help');
  if (!d) {
    d = document.createElement('div'); d.id = 'fs-help'; d.setAttribute('role', 'dialog');
    d.innerHTML = `<div class="box"><h3>Fullscreen on iPhone</h3>
      <p>Safari on iPhone doesn't let web pages go fullscreen. Two ways to get the whole screen:</p>
      <ol><li><b>Install it:</b> tap <b>Share</b> <svg viewBox="0 0 24 24" width="16" height="16"><path d="M12 3v12M7 8l5-5 5 5M5 12v8h14v-8" fill="none" stroke="currentColor" stroke-width="2"/></svg> → <b>Add to Home Screen</b>, then open <b>Playback</b> from your home screen. It runs fullscreen with no Safari bars.</li>
      <li><b>Right now:</b> tap <b>aA</b> (or ☰) in the address bar → <b>Hide Toolbar</b>.</li></ol>
      <button type="button">Got it</button></div>`;
    document.body.appendChild(d);
    const close = e => { e.stopPropagation(); d.hidden = true; };
    d.querySelector('button').addEventListener('click', close); d.addEventListener('click', e => { if (e.target === d) close(e); });
  }
  d.hidden = false;
}

function sceneSets(m, quality) {
  const sets = [];
  for (const sc of m.scenes) {
    const ids = new Set(sc.edges.flatMap(e => e.assets || []));
    const vs = [...ids].map(id => m.assets[id] && quality.variantFor(m.assets[id])).filter(Boolean);
    sets.push({ id: sc.id, label: `Scene: ${sc.title}`, variants: dedupe(vs) });
  }
  const all = Object.values(m.assets).filter(a => a.kind !== 'recording').map(a => quality.variantFor(a)).filter(Boolean);
  sets.push({ id: '_all', label: 'Full Library (all clips at current quality)', variants: dedupe(all) });
  return sets;
}
const dedupe = vs => [...new Map(vs.map(v => [v.sha256, v])).values()];

// New library version (or first visit): start from fresh and install everything. Every cached video and the
// app shell are wiped once per version, then the whole library at this device's quality is downloaded,
// verified and pinned, so every move works and nothing from an older version lingers. The player may start
// before it finishes ("Play now"): the install keeps going and a badge shows progress.
const LS = { get: k => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch { /* private mode */ } } };
// The free camera replaces the separate window looks and walk pieces; they are only fetched if it cannot run here.
function replacedByLook(manifest, def) {
  const old = e => (e.from === def.beat && (e.kind === 'camera' || e.kind === 'idle' || e.kind === 'move')) || ['turned', 'walk_gap', 'curtain', 'lockers', 'table_area', 'bunks', 'zoey', 'zoey_talk', 'after_zoey', 'yolanda', 'leave_table'].includes(e.from);
  const out = new Set(), keep = new Set([manifest.scenes[0].edges.find(e => e.action === 'IDLE')?.assets?.[0]]);
  for (const sc of manifest.scenes) for (const e of sc.edges) for (const a of [...(e.assets || []), ...(e.assets_all || [])]) (old(e) ? out : keep).add(a);
  for (const a of keep) out.delete(a); return out;
}
async function installLibrary(manifest, quality, loader, lookDef) {
  const stamp = `v${manifest.library_version}:${manifest.generated}${lookDef ? ':' + Object.values(lookDef.files).map(f => f.sha256.slice(0, 6)).join('') : ''}`;
  if (LS.get('playback.library.installed') === stamp) return;
  if (LS.get('playback.library.installing') !== stamp) {              // once per version: wipe, then reinstall
    await loader.reset();
    try { for (const r of await navigator.serviceWorker?.getRegistrations?.() || []) r.update(); } catch { /* no SW */ }
    LS.set('playback.library.installing', stamp);
  }
  let vs = sceneSets(manifest, quality).find(s => s.id === '_all').variants.slice();
  if (lookDef) {
    const gone = new Set([...replacedByLook(manifest, lookDef)].map(id => manifest.assets[id] && quality.variantFor(manifest.assets[id])?.sha256));
    vs = [...Object.values(lookDef.files), ...vs.filter(v => !gone.has(v.sha256))];
  } else try {
    const comps = await (await fetch('data/composites.json', { cache: 'no-cache' })).json();
    for (const d of Object.values(comps)) if (d.quality?.auto_ok) vs.push({ url: d.env.url, sha256: d.env.sha256, bytes: d.env.bytes }, { url: d.char.url, sha256: d.char.sha256, bytes: d.char.bytes });
  } catch { /* no composites */ }
  const all = dedupe(vs); app.required = all.map(v => v.sha256); const totalMB = Math.ceil(all.reduce((a, v) => a + v.bytes, 0) / 1048576);
  if (settings.get('cacheLimitMB') < totalMB + 150) settings.set('cacheLimitMB', Math.min(4000, totalMB + 150));
  const boot = $('#boot'), pct = boot.querySelector('.pct'), msg = boot.querySelector('.msg');
  const wrap = document.createElement('div'); wrap.className = 'boot-install';
  wrap.innerHTML = `<div class="bar"><i></i></div><div class="sub"></div><button type="button">Play now — keep installing in the background</button>`;
  boot.appendChild(wrap);
  const badge = document.createElement('div'); badge.className = 'install-badge'; badge.hidden = true; document.body.appendChild(badge);
  const fmt = b => b > 1073741824 ? (b / 1073741824).toFixed(2) + ' GB' : (b / 1048576).toFixed(0) + ' MB';
  msg.textContent = `Downloading game data — ${fmt(totalMB * 1048576)}`;
  const show = ({ done, total, speed }) => {
    const already = all.length - (total ? all.filter(v => !loader.isCached(v)).length : 0);
    const f = total ? done / total : 1;
    pct.textContent = `${Math.floor(f * 100)}%`; wrap.querySelector('i').style.width = `${f * 100}%`;
    wrap.querySelector('.sub').textContent = `${f < 1 ? 'Downloading game data' : 'Unpacking textures'} · ${fmt(done)} of ${fmt(total)}${speed ? ` · ${fmt(speed)}/s` : ''}`;
    msg.textContent = f < 1 ? `Downloading game data — ${fmt(total)}` : 'Unpacking textures…';
    badge.textContent = `Installing game data · ${Math.floor(f * 100)}%`;
  };
  show({ done: 0, total: 1 });
  const job = loader.downloadSet(all, show).then(() => {
    LS.set('playback.library.installed', stamp); badge.textContent = 'Game data installed';
    setTimeout(() => badge.remove(), 2500); bus.emit('library-installed', { version: manifest.library_version });
  }, e => { badge.textContent = 'Install paused — will resume next launch'; msg.textContent = 'Install failed: ' + e.message; });
  const early = new Promise(res => wrap.querySelector('button').addEventListener('click', res, { once: true }));
  await Promise.race([job, early]);
  wrap.remove(); badge.hidden = !!LS.get('playback.library.installed') && LS.get('playback.library.installed') === stamp;
  if (badge.hidden) badge.remove();
}

async function boot() {
  applyVisualSettings(); bus.on('settings', applyVisualSettings);
  const ui = $('#ui');
  const bootEl = $('#boot');
  let manifest;
  try {
    manifest = await fetchJSON('data/manifest.json', (g, t) => { $('#boot .pct').textContent = t ? `${Math.floor(g / t * 100)}%` : fmtBytes(g); });
  } catch (e) { $('#boot .msg').textContent = 'Could not load the asset manifest: ' + e.message; return; }
  const quality = new Quality(); await quality.probe();
  const loader = new AssetLoader();
  let lookDef = null;
  try { if (settings.get('freeCamera') !== false && typeof DecompressionStream === 'function') lookDef = await (await fetch('data/lookfield.json', { cache: 'no-cache' })).json(); } catch { /* older data: recorded looks only */ }
  let look = lookDef && new LookField($('#stage'), lookDef); if (look && !look.supported) { look.canvas.remove(); look.video.remove(); look = lookDef = null; }
  loader.purgeStale(manifest, lookDef ? Object.values(lookDef.files).map(f => f.sha256) : []).catch(() => {});
  await installLibrary(manifest, quality, loader, lookDef);
  const stage = new VideoStage($('#stage'), 4);
  const hud = new Hud($('#hud'));
  const touch = new TouchController($('#touch'));
  const scene = manifest.scenes[0];
  let composites = {};
  try { composites = await (await fetch('data/composites.json', { cache: 'no-cache' })).json(); } catch { /* no composites: plain idles */ }
  const compositor = Object.keys(composites).length ? new Compositor($('#stage')) : null;
  const engine = new Engine({ manifest, scene, stage, loader, quality, hud, compositor, composites, look });
  const prepareLook = async () => { if (!look || look.ready) return; const u = {}; await Promise.all(Object.entries(lookDef.files).map(async ([k, v]) => { u[k] = await loader.get(v, { priority: true }); })); app.lookSound = u.sound; await look.prepare(u); };
  if (look) look.onFail = () => engine.idle();
  Object.assign(app, { manifest, quality, loader, stage, hud, touch, engine, scene, metrics, input, settings, bus, compositor, mixer, look });
  bootEl.remove();

  const still = id => manifest.assets[id]?.stills?.first;
  const hubIdle = scene.edges.find(e => e.action === 'IDLE')?.assets?.[0];
  const bgStill = still(hubIdle) || '';

  const save = () => { const S = engine.state; if (scene.beats.find(b => b.id === S.scene.beat)?.type === 'interactive') localStorage.setItem(SAVE, JSON.stringify({ scene: scene.id, beat: S.scene.beat, cam: S.camera.pos, at: Date.now() })); };
  bus.on('edge', ({ edge }) => {
    hud.skipHint(!!edge.skippable);
    // chapter break: the opening cinematic hands over to play (spaced by GAMEPLAY_GAP_MS)
    if (app.lastKind === 'cutscene' && edge.kind !== 'cutscene') ads.interstitial('next', 'chapter');
    app.lastKind = edge.kind;
    if (edge.kind === 'cutscene' && edge.from === scene.start) settings.set('introSeen', true);
  });
  bus.on('state', () => { save(); });
  const endCard = () => { $('#endcard').hidden = false; app.ended = true; ads.display($('#endcard')); ads.interstitial('next', 'end_of_build'); };
  bus.on('scene-ending', () => $('#game').classList.add('ending')); bus.on('scene-end', endCard); bus.on('edge', () => $('#game').classList.remove('ending'));
  bus.on('clip-ended', () => {   // reaching the end of supplied footage: say so instead of freezing silently
    const b = scene.beats.find(x => x.id === (engine.currentEdge?.to || engine.state.scene.beat));
    if (b?.type === 'end' && !engine.edgesFrom(b.id).length) endCard();
  });

  // --- screens ---
  const downloads = new Downloads(ui, { loader, sets: () => sceneSets(manifest, quality), onClose: () => { downloads.hide(); back(); } });
  const settingsScr = new SettingsScreen(ui, {
    onClose: () => { settingsScr.hide(); back(); },
    onAction: async key => {
      if (key === '_fullscreen') fullscreen();
      else if (key === '_calibrate') { settingsScr.hide(); calib.onDone = () => { calib.hide(); settingsScr.show(); }; calib.show(); }
      else if (key === '_downloads') { settingsScr.hide(); returnTo = () => settingsScr.show(); downloads.show(); }
      else if (key === '_browser') window.open('browser.html', '_blank');
      else if (key === '_resetLayout') touch.resetLayout();
      else if (key === '_editLayout') {
        settingsScr.hide(); touch.setEditing(true); hud.toast('Drag controls to reposition. Press Back / Esc to finish.');
        const done = { root: document.createElement('div'), onBack: () => { nav.pop(done); touch.setEditing(false); settingsScr.show(); } }; nav.push(done);
      }
    } });
  let returnTo = null;
  const back = () => { const f = returnTo; returnTo = null; if (f) return f(); if (app.mode === 'paused') pause.show(); else main.show(); };
  const calib = new Calibration(ui, { onDone: () => { calib.hide(); chooser.show(); } });
  const chooser = new LayoutChooser(ui, { onDone: () => { chooser.hide(); if (app.mode === 'paused') pause.show(); else main.show(); } });

  const hasSave = () => { try { return JSON.parse(localStorage.getItem(SAVE)); } catch { return null; } };
  const firstIdleVariant = () => { const a = manifest.assets[hubIdle]; return a && quality.variantFor(a); };
  const main = new MainMenu(ui, {
    background: async () => { const v = firstIdleVariant(); return v ? loader.get(v) : ''; }, poster: bgStill,
    items: [['continue', 'Continue', 'Resume at your last position'], ['start', 'Start Prologue', 'Opening cinematic, then Lucia at the window'],
            ['window', 'Skip to Gameplay', 'Begin at the prison window'], ['room3d', 'Explore the Cell', 'Beta: walk through the room with a free camera'], ['drive', 'Drive', 'Take a car around town: crash it, scratch it, wash it, repair it'], ['downloads', 'Downloads', 'Offline scenes & storage'],
            ['ultra', 'Unlock 4K Ultra', 'Watch a short ad: 4K picture for 30 minutes'], ['settings', 'Settings'], ['layout', 'Controller Layout']],
    onSelect: id => {
      // full-screen ad breaks on menu choices (Google shows one at most every 30 s; otherwise this returns at once)
      if (['start', 'window', 'continue'].includes(id)) ads.interstitial('next', 'menu_' + id);
      if (id === 'start') startScene(scene.start);
      else if (id === 'window') startScene(scene.hub || 'window', scene.hub_cam);
      else if (id === 'continue') { const s = hasSave(); startScene(s?.beat || scene.hub || 'window', s?.cam); }
      else if (id === 'settings') { main.hide(); ads.interstitial('browse', 'menu_settings').then(() => { settingsScr.show(); ads.display(settingsScr.root); }); }
      else if (id === 'downloads') { main.hide(); ads.interstitial('browse', 'menu_downloads').then(() => { downloads.show().then(() => ads.display(downloads.root)); }); }
      else if (id === 'layout') { main.hide(); ads.interstitial('browse', 'menu_layout').then(() => chooser.show()); }
      else if (id === 'room3d') location.href = 'lab/window3d.html';
      else if (id === 'drive') location.href = 'drive/index.html';
      else if (id === 'ultra') unlockUltra();
    } });
  // Rewarded ad: 4K picture for 30 minutes (real: the 2160p copies are only streamed while unlocked).
  async function unlockUltra() {
    const r = await ads.reward('unlock_4k');
    if (r.ok) { settings.set('ultraUntil', Date.now() + 30 * 60000); hud.toast('4K Ultra unlocked for 30 minutes'); }
    else hud.toast(r.why === 'dismissed' ? 'Watch the whole ad to unlock 4K Ultra' : 'No ad available right now — try again in a minute', 'warn');
    ultraLabel();
  }
  const ultraLabel = () => { const left = Math.max(0, (settings.get('ultraUntil') || 0) - Date.now()), el = main.root.querySelector('[data-id="ultra"] small');
    if (el) el.textContent = left ? `Unlocked — ${Math.ceil(left / 60000)} min left` : 'Watch a short ad: 4K picture for 30 minutes'; };
  setInterval(ultraLabel, 30000); ultraLabel();
  if (quality.phone()) main.root.querySelector('[data-id="ultra"]').hidden = true;   // phones stay on 1080p
  const cov = manifest.coverage_summary;
  main.setInfo(`<div class="mi-k">Build v${manifest.library_version}</div><div>${Object.values(manifest.assets).length} game assets installed</div>` +
    `<div class="mi-build" id="buildStamp"></div><div class="ad-box" data-ad="menu"></div><div class="ad-box" data-ad="menu2"></div>`);
  ads.display(main.root);
  fetch('data/build.json', { cache: 'no-cache' }).then(r => r.ok ? r.json() : null).then(b => {   // written by the Pages deploy
    const el = $('#buildStamp'); if (el && b) el.textContent = `Live build ${b.short} · ${b.deployed}`;
  }).catch(() => {});
  main.root.querySelector('[data-id="continue"]').hidden = !hasSave();

  const pause = new PauseMenu(ui, {
    onBack: () => resumeGame(),
    onSelect: id => {
      if (id === 'resume') resumeGame();
      else if (id === 'settings') { pause.hide(); ads.interstitial('browse', 'pause_settings').then(() => { settingsScr.show(); ads.display(settingsScr.root); }); }
      else if (id === 'controls') { pause.hide(); ads.interstitial('browse', 'pause_controls').then(() => chooser.show()); }
      else if (id === 'restart') { ads.interstitial('next', 'restart'); pause.hide(); $('#endcard').hidden = true; app.mode = 'game'; engine.resume(); engine.state.camera.pos = scene.hub_cam || engine.state.camera.pos; engine.start(scene.hub || 'window'); }
      else if (id === 'quit') { pause.hide(); stopGame(); main.root.querySelector('[data-id="continue"]').hidden = !hasSave(); ads.interstitial('browse', 'quit_to_menu').then(() => main.show()); }
    } });

  const loading = new LoadingScreen(ui, { onStart: () => beginPlay(), onRetry: () => startScene(app.pendingBeat, app.pendingCam), onFullscreen: fullscreen });

  // --- game flow ---
  async function startScene(beat, cam) {
    main.hide(); app.pendingBeat = beat; app.pendingCam = cam; app.mode = 'loading'; sfx('load');
    loading.setBackground(still(hubIdle)); loading.show(); ads.display(loading.root);
    // required set: the clips needed to start from this beat plus every clip reachable in one step
    const edges = scene.edges.filter(e => e.from === beat || (scene.edges.some(x => x.from === beat && x.action === 'AUTO' && x.to === e.from)));
    const useLook = look?.supported, gone = useLook ? replacedByLook(manifest, lookDef) : new Set(), direct = useLook && [lookDef.beat, lookDef.to].includes(beat);
    const picks = []; for (const e of edges.filter(e => !(e.assets || []).length || !e.assets.every(a => gone.has(a)))) { const p = engine.sel.pick(e, null); if (p) picks.push(p); }
    const vs = dedupe(picks.map(p => p.variant)); if (direct) vs.unshift(...Object.values(lookDef.files));
    if (settings.get('downloadMode') !== 'stream') {
      const set = sceneSets(manifest, quality).find(s => s.id === (settings.get('downloadMode') === 'full' ? '_all' : scene.id));
      if (set) vs.push(...set.variants.filter(v => !vs.includes(v)));
    }
    const total = vs.reduce((a, v) => a + v.bytes, 0); const per = new Map(); const t0 = performance.now(); let done = 0;
    loading.progress({ done: 0, total, label: `Preparing ${scene.title}`, files: vs.length });
    try {
      await Promise.all(vs.map(v => loader.get(v, { onProgress: (g) => {
        done += g - (per.get(v.sha256) || 0); per.set(v.sha256, g);
        loading.progress({ done, total, label: 'Downloading game data', speed: done / ((performance.now() - t0) / 1000), files: vs.length });
      } }).then(() => { if (!per.has(v.sha256)) { done += v.bytes; per.set(v.sha256, v.bytes); } })));
      loading.progress({ done: total, total, label: 'Unpacking textures…', files: vs.length });
      if (direct) await prepareLook().catch(() => {}); else if (useLook) prepareLook().catch(() => {});   // ready long before the opening ends
      const first = direct && look.ready ? null : edges.find(e => e.from === beat && e.action === 'AUTO') || edges.find(e => e.from === beat && e.action === 'IDLE');
      if (first) { const p = engine.sel.pick(first, null); if (p) await stage.prepare(p.id, await loader.get(p.variant)); }
      loading.progress({ done: total, total, label: 'Preparing scene…', files: vs.length });
      metrics.push('startup', { kind: 'scene', ms: Math.round(performance.now() - t0), bytes: total });
      loading.progress({ done: total, total, ready: true, label: `${scene.title} ready`, files: vs.length });
    } catch (e) { loading.error('Download failed: ' + e.message + ' — check your connection and retry.'); }
  }
  let beds = {}; fetch('data/audio.json', { cache: 'no-cache' }).then(r => r.ok ? r.json() : {}).then(j => { beds = j.beds || {}; }).catch(() => {});
  async function beginPlay() {                        // called from the Start press: the ad request is in that gesture
    const bed = Object.values(beds)[0]; if (bed) mixer.setBed(bed.url);   // continuous room tone under all play
    await ads.interstitial('start', 'scene_start');
    if (look && mixer.ctx) prepareLook().then(async () => { if (!look.au) look.setAudio(mixer.ctx, mixer.gains.footage, await mixer.ctx.decodeAudioData(await (await fetch(app.lookSound)).arrayBuffer())); }).catch(() => {});
    $('#endcard').hidden = true; app.ended = false; ads.inGame = true;
    loading.hide(); app.mode = 'game'; $('#game').classList.add('on'); sfx('confirm');
    engine.state.camera.pos = app.pendingCam || scene.hub_cam || engine.state.camera.pos;
    engine.start(app.pendingBeat);
  }
  function stopGame() { look?.stop(0); ads.inGame = false; app.mode = 'menu'; engine.pause(); engine.paused = false; input.enabled.gameplay = false; $('#game').classList.remove('on'); }
  function pauseGame() { if (app.mode !== 'game') return; app.mode = 'paused'; engine.pause(); sfx('open'); pause.setSub(`${scene.title} · ${engine.state.scene.beat} · ${engine.stage.time().toFixed(2)}s`); pause.show(); ads.display(pause.root); }
  async function resumeGame() {                       // break between pause and play (spaced: at most every 4 min in play)
    pause.hide(); await ads.interstitial('pause', 'resume'); app.mode = 'game'; sfx('close'); engine.resume();
  }
  bus.on('ad', ({ showing }) => { if (!mixer.ctx) return; showing ? mixer.ctx.suspend?.() : mixer.ctx.resume?.(); });
  // Keyboard Esc is handled once here (game) or by the menu Nav (paused); pads/touch use the Menu button event.
  bus.on('ui-pause', ({ keyboard } = {}) => { if (keyboard) return; if (app.mode === 'game') pauseGame(); else if (app.mode === 'paused' && nav.top() === pause) resumeGame(); });
  addEventListener('keydown', e => { if (e.code === 'Escape' && !e.repeat && !e.defaultPrevented && app.mode === 'game' && !nav.top()) { e.preventDefault(); pauseGame(); } });
  bus.on('button', ({ kind, button }) => {   // skip a skippable cutscene with confirm / tap
    if (kind === 'press' && app.mode === 'game' && button === BTN.SOUTH && engine.currentEdge?.skippable) { if (engine.skipCutscene()) hud.skipHint(false); }
  });
  // Skipping requires the explicit Skip control (or confirm button): a touch that misses a controller button
  // used to land on the stage and skip the cinematic by accident.
  hud.onSkip = () => { if (app.mode === 'game' && engine.currentEdge?.skippable && engine.skipCutscene()) { hud.skipHint(false); ads.interstitial('next', 'skip_cinematic'); } };
  // Portrait on phones: pause gameplay and show the rotate guidance.
  const mq = matchMedia('(orientation: portrait) and (pointer: coarse)');
  const orient = () => { $('#rotate').hidden = !mq.matches; if (mq.matches && app.mode === 'game') pauseGame(); };
  mq.addEventListener('change', orient); orient();
  document.addEventListener('visibilitychange', () => { if (document.hidden && app.mode === 'game') pauseGame(); });
  bus.on('pad', ({ connected, id }) => { hud.toast(`${connected ? 'Controller connected' : 'Controller disconnected'}: ${id.slice(0, 40)}`); sfx('controller'); if (!connected && app.mode === 'game') pauseGame(); });
  bus.on('quality-change', ({ reason }) => hud.toast('Switched to 1080p: ' + reason, 'warn'));
  // Every tap re-arms sound: resumes an interrupted/suspended audio context (iOS after a call, lock screen or
  // app switch) and, if a clip had to start muted, blesses the videos and unmutes them. The picture never waits.
  bus.on('audio-blocked', () => { if (!app.soundHint) { app.soundHint = true; hud.toast('Tap anywhere for sound'); } });
  const rearm = () => {
    if (!mixer.ctx) return;
    if (mixer.ctx.state !== 'running') mixer.ctx.resume?.().catch(() => {});
    if (stage.audioBlocked || app.soundHint) { stage.bless(); compositor?.bless(); look?.bless(); stage.unmuteAll(); compositor?.unmute(); app.soundHint = false; }
  };
  for (const ev of ['touchend', 'pointerup', 'keydown']) document.addEventListener(ev, rearm, { capture: true, passive: true });
  setInterval(() => { hud.renderDiag(engine, stage, loader, quality); const q = stage.quality(); if (q && q.total > 120) quality.report(q.dropped / q.total); }, 250);

  const gate = new StartGate(ui, { background: bgStill, onStart: () => {
    const ctx = mixer.unlock(); stage.attachAudio(ctx, mixer.gains.footage); compositor?.attachAudio(ctx, mixer.gains.footage);
    stage.bless(); compositor?.bless(); look?.bless(); sfx('open'); gate.hide();
    if (matchMedia('(pointer: coarse)').matches) fullscreen(false);
    if (!settings.get('calibrated')) calib.show(); else main.show();
  } });
  gate.root.querySelector('.ver').textContent = `library v${manifest.library_version}`;
  gate.show(); ads.display(gate.root);
  if ('serviceWorker' in navigator && location.protocol !== 'file:') navigator.serviceWorker.register('sw.js').catch(() => {});
  app.mode = 'menu'; app.ready = true; bus.emit('app-ready');
}
boot();
