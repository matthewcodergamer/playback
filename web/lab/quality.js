// How much of the picture is worked out: four levels, and Auto, which starts from what the device looks like and moves until the picture runs smoothly. The scene is the same on every level;
// what changes is how sharp it is, how many hairs are drawn, how fine her shadows and her skin are, and how much the room mirrors.
//   dots   the picture is drawn with at most this many million dots, and enlarged to the screen    ms      samples a dot, for clean edges
//   hair   how much of her hair; full: all of them from any distance, four times over, finer and with rounder curls
//   shade  dots across each of her shadow pictures                  taps    looks into them for one soft edge; more than 12: sharp where things touch, softer further off
//   skin   1 colour, light, shadow, sweat, light through ears and nostrils · 2 and pores · 3 and beads of sweat, all from further away
//   pile   layers of the towels' fuzz · rich  1: floor, steel and paint mirror the room · shafts   steps through the sunlit air
export const LEVELS = {
  low: { name: 'Low', about: 'Runs lightest', dots: .62, ms: 2, hair: .6, shade: 512, taps: 5, skin: 1, pile: 0, rich: 0, shafts: 2 },
  medium: { name: 'Medium', about: 'iPhone 11 and similar', dots: 1.0, ms: 4, hair: .85, shade: 1024, taps: 7, skin: 2, pile: 3, rich: 1, shafts: 3 },
  high: { name: 'High', about: 'Newer phones, computers', dots: 2.1, ms: 4, hair: 1, shade: 1024, taps: 12, skin: 2, pile: 7, rich: 1, shafts: 5 },
  ultra: { name: 'Ultra', about: 'Everything at full detail', dots: 8.3, ms: 4, hair: 1, full: true, shade: 2048, taps: 20, skin: 3, pile: 7, rich: 1, shafts: 9 },
};
export const ORDER = ['low', 'medium', 'high', 'ultra'];
const KEY = 'cell-quality', phone = () => matchMedia('(pointer: coarse)').matches && Math.min(screen.width, screen.height) < 500;

// apply(level): the page takes over a level; it is called at once and whenever the level changes
export function makeQuality({ apply, forced }) {
  let choice = 'auto'; try { const s = localStorage.getItem(KEY); if (s === 'auto' || LEVELS[s]) choice = s; } catch {} if (forced === 'auto' || LEVELS[forced]) choice = forced;
  const SMALL = .85, LEAST = phone() ? 26 : 40;     // never drawn smaller than this share of its level: a blurred picture is no better than a slow one. A phone may run at 30, as the game itself does on its consoles
  let level = '', scale = 1, slow = 0, quick = 0, wait = 3, tried = null, risen = '', top = 2; const use = (n) => { if (n === level) return; level = n; wait = 2; apply(LEVELS[n], n); };
  const start = () => { scale = 1; slow = quick = 0; wait = 3; tried = null; risen = ''; top = 2; use(choice === 'auto' ? (phone() ? 'medium' : 'high') : choice); };
  const q = {
    get choice() { return choice; }, get level() { return level; }, get now() { return LEVELS[level]; }, get scale() { return scale; }, start,
    choose(n) { choice = n; try { localStorage.setItem(KEY, n); } catch {} start(); },
    // once a second, with the pictures shown in that second. Auto makes the picture a little smaller, then goes a level down. A step down that does not make it run faster is taken back: a phone that
    // saves its battery shows 30 a second whatever is drawn, and one busy with something else is not helped by a blurred picture either. It goes up again only once, and only when there is plenty of room
    pace(fps) {
      if (choice !== 'auto' || --wait > 0) return; const i = ORDER.indexOf(level);
      if (tried) { const { was, at, size } = tried; tried = null; if (fps < was * 1.07) { scale = size; use(at); slow = 0; wait = 40; return; } }
      if (risen) { const at = risen; risen = ''; if (fps < 50) { top = ORDER.indexOf(at); quick = 0; use(at); return; } }             // the step up cost its smoothness: back for good
      if (fps < LEAST) { quick = 0; if (++slow < 3) return; slow = 0; const step = { was: fps, at: level, size: scale }; if (scale > SMALL) scale = SMALL; else if (i > 0) { top = i - 1; scale = 1; use(ORDER[i - 1]); } else return; tried = step; wait = 3; }
      else if (fps > 57) { slow = 0; if (scale < 1) { if (++quick > 4) { quick = 0; scale = 1; wait = 3; } } else if (++quick > 12 && i < top) { quick = 0; risen = level; use(ORDER[i + 1]); wait = 4; } } else slow = quick = 0;
    },
  };
  return q;
}

// the gear and its panel
export function settingsPanel(q, $) {
  const panel = $('#settings'), gear = $('#gear'), open = (o) => { panel.hidden = !o; gear.setAttribute('aria-expanded', o); if (o) show(); };
  const list = panel.querySelector('[role=radiogroup]'); for (const n of ['auto', ...ORDER]) { const b = document.createElement('button'), l = LEVELS[n]; b.type = 'button'; b.setAttribute('role', 'radio'); b.dataset.q = n; b.innerHTML = `<b>${l ? l.name : 'Auto'}</b><span>${l ? l.about : 'Picks what runs smoothly here'}</span>`; b.onclick = () => { q.choose(n); show(); }; list.append(b); }
  function show(fps, size) { for (const b of list.children) { const on = b.dataset.q === q.choice; b.setAttribute('aria-checked', on); b.tabIndex = on ? 0 : -1; } panel.querySelector('output').textContent = (q.choice === 'auto' ? `Now on ${q.now.name}` : `${q.now.name}`) + (fps ? `, ${Math.round(fps)} fps, ${size}` : ''); }
  list.addEventListener('keydown', (e) => { const a = [...list.children], i = a.findIndex((b) => b.dataset.q === q.choice), d = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.code]; if (!d) return; e.preventDefault(); e.stopPropagation(); const b = a[(i + d + a.length) % a.length]; b.click(); b.focus(); });
  gear.onclick = () => open(panel.hidden); panel.querySelector('.close').onclick = () => { open(false); gear.focus(); }; addEventListener('keydown', (e) => { if (e.code === 'Escape' && !panel.hidden) { open(false); gear.focus(); } }); return { open, show: (f, size) => { if (!panel.hidden) show(f, size); } };
}
