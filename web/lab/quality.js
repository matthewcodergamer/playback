// How much of the picture is worked out: four levels, and Auto, which starts from what the device looks like and moves until the picture runs smoothly. The scene is the same on every level;
// what changes is how sharp it is, how many hairs are drawn, how fine her shadows and her skin are, and how much the room mirrors.
//   wide   the picture is drawn at most this many dots across       ms      samples a dot, for clean edges
//   hair   how much of her hair; full: all of them from any distance, four times over, finer and with rounder curls
//   shade  dots across each of her shadow pictures                  taps    looks into them for one soft edge; more than 12: sharp where things touch, softer further off
//   skin   0 colour, light and shadow · 1 and sweat, light through ears and nostrils · 2 and pores · 3 and beads of sweat, all from further away
//   pile   layers of the towels' fuzz · rich  1: floor, steel and paint mirror the room · shafts   steps through the sunlit air
export const LEVELS = {
  low: { name: 'Low', about: 'Runs lightest', wide: 860, ms: 0, hair: .45, shade: 512, taps: 4, skin: 0, pile: 0, rich: 0, shafts: 2 },
  medium: { name: 'Medium', about: 'iPhone 11 and similar', wide: 1240, ms: 2, hair: .75, shade: 1024, taps: 7, skin: 1, pile: 3, rich: 1, shafts: 3 },
  high: { name: 'High', about: 'Newer phones, computers', wide: 1560, ms: 4, hair: 1, shade: 1024, taps: 12, skin: 2, pile: 7, rich: 1, shafts: 5 },
  ultra: { name: 'Ultra', about: 'Everything at full detail', wide: 3840, ms: 4, hair: 1, full: true, shade: 2048, taps: 20, skin: 3, pile: 7, rich: 1, shafts: 9 },
};
export const ORDER = ['low', 'medium', 'high', 'ultra'];
const KEY = 'cell-quality', phone = () => matchMedia('(pointer: coarse)').matches && Math.min(screen.width, screen.height) < 500;

// apply(level): the page takes over a level; it is called at once and whenever the level changes
export function makeQuality({ apply, forced }) {
  let choice = 'auto'; try { const s = localStorage.getItem(KEY); if (s === 'auto' || LEVELS[s]) choice = s; } catch {} if (forced === 'auto' || LEVELS[forced]) choice = forced;
  let level = '', scale = 1, slow = 0, quick = 0, top = 2; const use = (n) => { if (n === level) return; level = n; apply(LEVELS[n], n); };
  const start = () => { scale = 1; slow = quick = 0; top = 2; use(choice === 'auto' ? (phone() ? 'medium' : 'high') : choice); };
  const q = {
    get choice() { return choice; }, get level() { return level; }, get now() { return LEVELS[level]; }, get scale() { return scale; }, start,
    choose(n) { choice = n; try { localStorage.setItem(KEY, n); } catch {} start(); },
    // once a second, with the pictures shown in that second. Auto first makes the picture a little smaller, then goes a level down; it goes up again only once, and only when there is plenty of room
    pace(fps) {
      if (choice !== 'auto') return; const i = ORDER.indexOf(level);
      if (fps < 42) { quick = 0; if (++slow < 2) return; slow = 0; if (scale > .72) scale = Math.max(.7, scale * .88); else if (i > 0) { top = i - 1; scale = .9; use(ORDER[i - 1]); } else if (scale > .5) scale = Math.max(.5, scale * .9); }
      else if (fps > 57) { slow = 0; if (scale < 1) scale = Math.min(1, scale * 1.04); else if (++quick > 8 && i < top) { quick = 0; use(ORDER[i + 1]); scale = .85; } } else slow = quick = 0;
    },
  };
  return q;
}

// the gear and its panel
export function settingsPanel(q, $) {
  const panel = $('#settings'), gear = $('#gear'), open = (o) => { panel.hidden = !o; gear.setAttribute('aria-expanded', o); if (o) show(); };
  const list = panel.querySelector('[role=radiogroup]'); for (const n of ['auto', ...ORDER]) { const b = document.createElement('button'), l = LEVELS[n]; b.type = 'button'; b.setAttribute('role', 'radio'); b.dataset.q = n; b.innerHTML = `<b>${l ? l.name : 'Auto'}</b><span>${l ? l.about : 'Picks what runs smoothly here'}</span>`; b.onclick = () => { q.choose(n); show(); }; list.append(b); }
  function show(fps) { for (const b of list.children) { const on = b.dataset.q === q.choice; b.setAttribute('aria-checked', on); b.tabIndex = on ? 0 : -1; } panel.querySelector('output').textContent = (q.choice === 'auto' ? `Now on ${q.now.name}` : `${q.now.name}`) + (fps ? `, ${Math.round(fps)} fps` : ''); }
  list.addEventListener('keydown', (e) => { const a = [...list.children], i = a.findIndex((b) => b.dataset.q === q.choice), d = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.code]; if (!d) return; e.preventDefault(); e.stopPropagation(); const b = a[(i + d + a.length) % a.length]; b.click(); b.focus(); });
  gear.onclick = () => open(panel.hidden); panel.querySelector('.close').onclick = () => { open(false); gear.focus(); }; addEventListener('keydown', (e) => { if (e.code === 'Escape' && !panel.hidden) { open(false); gear.focus(); } }); return { open, show: (f) => { if (!panel.hidden) show(f); } };
}
