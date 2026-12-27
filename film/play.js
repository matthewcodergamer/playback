// The game being played, with sticks and button as on a phone. Each clip: where she starts, then what the player does.
// to: walk there · run: the same, running · act: press the button when it says this · pick: answer · wait · look: hold the right stick [x, y] for s seconds
(() => {
  const L = window.__lab, K = ['cell', 'yard', 'sun', 'detail', 'figure', 'life'], PI = Math.PI, $ = (s) => document.querySelector(s); let plan = [], t = 0, n = 0, a, seen = 0, most = 0, log = null, stuck = 0;
  const CLIPS = {
    start:   { at: [21, 50, PI * .1], do: [['wait', .6], ['to', 21, 33], ['look', .55, 0, 1.3], ['to', 9, 31], ['look', -.6, .12, 1.5], ['wait', .4]] },
    tap: { at: [-5, 43, PI * 1.05], do: [['wait', .3], ['to', -6.4, 54.2], ['act', 'Run the tap'], ['wait', 2.6], ['act', 'Turn off the tap'], ['wait', .7]] },
    flush: { at: [-1, 46, PI], do: [['wait', .3], ['to', -1.4, 58.6], ['wait', .5], ['act', 'Flush'], ['wait', 3.4]] },
    curtain: { at: [8, 40, PI * 1.5], az: -20, do: [['wait', .1], ['to', -2.2, 42.6], ['act', 'Draw the curtain'], ['wait', 2.3]] },
    lockers: { at: [1.5, 35, 0], do: [['wait', .2], ['to', -4.6, 24], ['act', 'Try the lockers'], ['wait', 2.8]] },
    zoey: { at: [20.5, 34, .2], do: [['wait', .2], ['to', 22.6, 28], ['to', 23, 22.6], ['act', 'Talk to Zoey'], ['wait', 12.2]] },
    rosa: { at: [18, 32, PI * .42], az: 30, do: [['wait', .2], ['to', 31, 30.6], ['act', 'Talk to Rosa'], ['wait', 6.6]] },
    cross: { at: [33, 30, PI * .55], az: 20, do: [['wait', .2], ['to', 45, 29], ['to', 46.4, 32.6], ['act', 'Talk to Yolanda'], ['pick', 2], ['wait', 6.2], ['pick', 0], ['wait', 7.4]] },
    knock:   { at: [21, 48, PI], do: [['wait', .3], ['to', 21, 59], ['act', 'Knock on the door'], ['wait', 3.6]] },
    knock2:  { at: [21, 56, PI], do: [['act', 'Knock on the door'], ['wait', 1.4], ['act', 'Knock on the door'], ['wait', 7.5]] },
    runs: { at: [6.5, 57.6, PI / 2], do: [['run', 58, 57.6], ['wait', .5], ['run', 60.5, 40], ['wait', .4]] },
    hall:    { at: [21, 56, PI], most: 3000, do: [['act', 'Knock on the door'], ['wait', 1.4], ['act', 'Knock on the door'], ['wait', 13], ['to', 21, 66], ['to', 22, 74.6], ['wait', 3], ['to', 36, 74.6], ['wait', 7], ['roll'], ['run', 100, 74.6]] },
  };
  const lab = () => $('#act').hidden ? '' : $('#act').textContent.trim(), next = () => { plan.shift(); t = 0; stuck = 0; };
  const nub = (id, x, y) => { const e = $('#' + id); e.classList.toggle('on', !!(x || y)); e.querySelector('i').style.transform = `translate(${x * 79}%,${y * 79}%)`; };
  const steer = (x, z) => { const d = [x - L.her.x, z - L.her.z], w = Math.atan2(d[0], -d[1]) - L.view.yaw * PI / 180; a = a === undefined ? w : a + Math.atan2(Math.sin(w - a), Math.cos(w - a)) * .25; return Math.hypot(...d); };
  const P = window.PLAY = {
    names: Object.keys(CLIPS), get log() { return log; }, get n() { return n; }, at: () => [L.her.x, L.her.z, lab(), $('#say').hidden ? '' : $('#say').textContent, plan[0]?.join(' ')],
    ready(name) {
      if (!P.tapped) { P.tapped = true; const s = L.sound, p = s.play, st = s.step; s.play = (q, o) => { log && log.heard.push([n / 30, q, o || {}]); p(q, o); }; s.step = (dt, o) => { log && log.state.push([o.ear.map((v) => +v.toFixed(2)), o.ahead.map((v) => +v.toFixed(3)), o.water, +o.curtain.toFixed(2), +o.v.toFixed(2), o.tired, o.phase, !!s.door]); st(dt, o); }; }
      const c = CLIPS[name]; log = null; P.rolling = !c.do.some((q) => q[0] === 'roll'); for (const k of K) L.on[k] = true; L.her.reset(); L.life.reset(false); L.her.away = true; Object.assign(L.her, { x: c.at[0], z: c.at[1], h: c.at[2] }); L.view.free = false; L.view.film = null; L.want.az = L.view.az = -c.at[2] * 180 / PI + (c.az ?? 14); L.want.el = L.view.el = 4; L.st.move = [0, 0]; L.st.look = [0, 0]; L.click.n = 0; for (let i = 0; i < 20; i++) L.tick(1 / 30);
      plan = c.do.map((q) => [...q]); t = n = seen = 0; a = undefined; most = c.most || 30 * 26; log = { heard: [], state: [], say: [] }; return true;
    },
    move() {
      const q = plan[0]; if (!q || n > most) return false; let sx = 0, sy = 0, lx = 0, ly = 0; t += 1 / 30;
      if (q[0] === 'roll') { log = { heard: [], state: [], say: [] }; n = 0; P.rolling = true; next(); return true; }
      if (q[0] === 'to' || q[0] === 'run') { const l = steer(q[1], q[2]); L.click.n = q[0] === 'run' ? 1 : 0; if (l < 1.5 || t > (q[3] || 6)) next(); else { const k = Math.min(1, .55 + l / 14); sx = Math.sin(a) * k; sy = Math.cos(a) * k; } }
      else if (q[0] === 'wait') { if (t > q[1]) next(); }
      else if (q[0] === 'look') { const e = Math.min(1, t / .25, (q[3] - t) / .25); lx = q[1] * Math.max(0, e); ly = q[2] * Math.max(0, e); if (t > q[3]) next(); }
      else if (q[0] === 'act') { if (lab() === q[1]) { if (++seen > 12) { L.life.use(); seen = 0; log.say.push([n / 30, 'press ' + q[1]]); next(); } } else if (t > 4) { log.say.push([n / 30, 'NOT FOUND ' + q[1] + ' but ' + lab()]); next(); } }
      else if (q[0] === 'pick') { const b = document.querySelectorAll('#pick button'); if (b.length) { if (++seen > 24) { seen = 0; b[q[1]].click(); next(); } } else if (t > 12) next(); }
      L.st.move = [sx, -sy]; L.st.look = [lx, ly]; nub('move', sx, -sy); nub('look', lx, ly); return true;
    },
    async step(draw = true) { if (!P.move()) return false; if (!P.rolling) draw = false; if (draw) await window.FILM.yard(L.time); await new Promise((r) => requestAnimationFrame(() => { L.tick(1 / 30); if (draw) L.shoot(1); r(); })); L.st.move = [0, 0]; L.st.look = [0, 0]; if (draw) await new Promise(requestAnimationFrame); const s = P.at()[3], w = log.said || ''; if (s !== w) { log.said = s; log.say.push([n / 30, s]); } n++; return true; },
  };
})();
