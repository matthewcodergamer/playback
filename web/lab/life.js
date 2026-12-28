// What happens in the cell. Everyone has something to do and something to say; whatever can be used shows its name on one button (or E, or the X / square of a controller).
//   morning   look about, talk to Zoey, Dee and Rosa, draw the curtain, run the tap, try the lockers, look out of the window
//   crossword Yolanda is stuck on a word: three answers to choose from. With it solved (or a knock on the door, or after a few minutes) the officer comes
//   the walk  keys, the bolt, the door swings out; along the corridor beside him to the gate, which buzzes and slides open
//   beyond    the scene ends there, with a way back to the beginning or into the cell
const FLOOR = -16.4, RISEN = 4.5, clamp = (v, a, b) => Math.min(b, Math.max(a, v)), wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a)), ease = (dt, k) => 1 - Math.exp(-dt * k);
export function makeLife({ her, people, place, sound, $, home }) {
  const P = people.list, all = Object.values(P), say = $('#say'), act = $('#act'), pick = $('#pick'), goal = $('#goal'), end = $('#end');
  let queue = [], line = null, left = 0, target = null, busy = null, t = 0, away = 0, stage = 'morning', wait = {}, talk = {}, walk = null, faded = false, steps = [{}, {}], took = { page: 7, pencil: 3, drip: 4, snore: 9 }, dee = { at: 0, rest: 6 }, lead = false, rush = 0;
  // ---------------------------------------------------------------- words on the screen
  const speak = (...l) => { queue.push(...l.map(([who, text, then]) => ({ who, text, then }))); }, hush = () => { queue = []; line = null; left = 0; say.hidden = true; choose(null); };
  const NAMES = { me: 'Lucia' }; const name = (w) => NAMES[w] || P[w].name;
  const talkOn = (dt) => { if (line && (left -= dt) > 0) return; if (line) { const f = line.then; line = null; say.hidden = true; f?.(); } if (queue.length && !pick.childElementCount) { line = queue.shift(); left = 1.1 + line.text.length * .052; say.innerHTML = ''; const b = document.createElement('b'); b.textContent = name(line.who); say.append(b, line.text); say.hidden = false; } };
  const choose = (list) => { pick.innerHTML = ''; if (!list) { pick.hidden = true; return; } for (const [text, f] of list) { const b = document.createElement('button'); b.textContent = text; b.onclick = () => { sound.play('pick'); choose(null); f(); }; pick.append(b); } pick.hidden = false; };
  const aim = (text) => { goal.textContent = text || ''; goal.hidden = !text; };
  const beside = (p) => Math.hypot(her.x - p.fig.x, her.z - p.fig.z);
  // ---------------------------------------------------------------- what they say
  const CLUE = () => { choose([['Mars', () => { speak(['me', 'Mars.'], ['yolanda', 'M, A, R, S. Look at that, it fits.'], ['yolanda', 'One down, nineteen to go. You sit with me tomorrow.', () => { talk.solved = true; wait.guard ??= t + 5; }]); }], ['Venus', () => speak(['me', 'Venus?'], ['yolanda', 'That is five letters, and nobody calls it red. Think again.', CLUE])], ['Pluto', () => speak(['me', 'Pluto.'], ['yolanda', 'They fired Pluto. And it is five letters. Come on.', CLUE])]]); };
  const LINES = {
    zoey: [() => speak(['zoey', 'Chapter nine. If anything happens to that dog, I am writing to the author.'], ['me', 'Want me to check the last page for you?'], ['zoey', 'Touch this book and we are not friends.']), () => speak(['zoey', 'Still reading. The dog is still fine.'])],
    yolanda: [() => speak(['yolanda', 'You are good with useless facts. Red planet, four letters.', CLUE]), () => talk.solved ? speak(['yolanda', 'Next one is a river in Egypt. I have got that one, thank you.']) : speak(['yolanda', 'Red planet, four letters. Take your time, I am not going anywhere.', CLUE])],
    dee: [() => speak(['dee', 'Cold breakfast, broken television, and they are late with everything.'], ['me', 'So a good day.'], ['dee', 'Best one this week.']), () => speak(['dee', 'Listen. When the keys stop at our door, that is for somebody.']), () => speak(['dee', 'Go talk to Yolanda. She is losing a fight with that crossword.'])],
    rosa: [() => speak(['rosa', 'Shh. I am on a beach.'], ['me', 'How is the water?'], ['rosa', 'Warm. Go away.']), () => speak(['rosa', 'Still on the beach.'])],
    kim: [() => speak(['kim', 'Mm. Five more minutes.'])],
    guard: [() => speak(['guard', 'Stay with me. Down to the gate, right-hand side.'])],
  };
  const chat = (id) => { const p = P[id], n = talk[id] = (talk[id] || 0) + 1, l = LINES[id]; busy = { who: p, t: 0 }; l[Math.min(n, l.length) - 1](); };
  // ---------------------------------------------------------------- what can be used: place, how near, what the button says, what it does
  const THINGS = [
    { at: [-9, 42.8], r: 7.5, name: () => place.curtainTo ? 'Open the curtain' : 'Draw the curtain', use: () => { place.curtainTo = place.curtainTo ? 0 : 1; } },
    { at: [-7.2, 57], r: 5, name: () => place.waterTo ? 'Turn off the tap' : 'Run the tap', use: () => { place.waterTo = place.waterTo ? 0 : 1; sound.play('pick'); } },
    { at: [-3.4, 60.6], r: 3.6, name: () => 'Flush', use: () => sound.play('flush', { at: [-7, -10, 60] }) },
    { at: [-9.8, 22], r: 6.5, name: () => 'Try the lockers', use: () => { sound.play('rattle', { at: [-10, -9, her.z] }); if (!talk.lockers) { talk.lockers = 1; speak(['me', 'Locked. Of course.']); } } },
    { at: [21, 62], r: 7, name: () => 'Knock on the door', when: () => !place.doorTo, use: () => { sound.play('knock', { at: [21, -4, 64] }); talk.knock = (talk.knock || 0) + 1; if (talk.knock === 1) speak(['guard', 'I heard you the first time. Sit tight.']); else wait.guard ??= t + 2.5; } },
    { at: [0, 4.6], r: 4.6, name: () => 'Look out of the window', when: () => her.away, use: () => { walk = { to: home, face: 0, then: () => { her.away = false; } }; } },
    ...['yolanda', 'zoey', 'dee', 'rosa', 'kim', 'guard'].map((id) => ({ who: id, r: { rosa: 11.5, kim: 11.5 }[id] || 7, name: () => `Talk to ${P[id].name}`, when: () => P[id].here && (id !== 'guard' || place.open), use: () => chat(id) })),
  ];
  const spotOf = (o) => o.who ? { rosa: [34.7, 25], kim: [51, 14] }[o.who] || [P[o.who].fig.x, P[o.who].fig.z] : o.at;
  const far = (p) => { const [id] = Object.entries(P).find(([, q]) => q === p), s = spotOf({ who: id }); return Math.hypot(her.x - s[0], her.z - s[1]) > 16; };      // from where one talks to them: who lies on a top bunk is reached from its foot
  const find = () => { let best = null, score = 1; for (const o of THINGS) { if (o.when && !o.when()) continue; const s = spotOf(o), d = Math.hypot(her.x - s[0], her.z - s[1]); if (d > o.r) continue; const a = Math.abs(wrap(Math.atan2(s[0] - her.x, -(s[1] - her.z)) - her.h)), k = d / o.r * .6 + a / 3.1416 * .55; if (k < score) { score = k; best = o; } } return best; };
  const use = () => { if (pick.childElementCount || busy || walk || !target) return false; sound.start(); if (!her.away) her.away = true; target.use(); return true; }; act.addEventListener('click', use);
  // ---------------------------------------------------------------- walking the others about
  const goTo = (p, dt, to, pace = .62) => { const f = p.fig, d = [to[0] - f.x, to[1] - f.z], l = Math.hypot(...d); if (l < 1.1) { f.step(dt, 0, 0, 0); return true; } f.step(dt, 0, clamp(l / 5, .3, pace), Math.atan2(d[0], -d[1]) * 180 / Math.PI); return false; };
  const face = (f, dt, x, z) => { const d = wrap(Math.atan2(x - f.x, -(z - f.z)) - f.h); f.h = wrap(f.h + d * ease(dt, 3.5)); f.step(dt, 0, 0, 0); };
  const DEE = [[11.5, 47], [8.8, 34.5], [23, 56.5], [23, 34.5]];
  const deeOn = (dt) => { const p = P.dee, near = beside(p) < 8; if (busy?.who === p || near && line?.who === 'dee' || stage !== 'morning' && beside(p) < 14) { face(p.fig, dt, her.x, her.z); return; } if (beside(p) < 3.6) { p.fig.step(dt, 0, 0, 0); return; } if (dee.rest > 0) { dee.rest -= dt; p.fig.step(dt, 0, 0, 0); if (dee.rest <= 0) dee.at = (dee.at + 1) % DEE.length; } else if (goTo(p, dt, DEE[dee.at])) dee.rest = 7 + 9 * Math.random(); };
  const guardOn = (dt) => { const p = P.guard, f = p.fig; p.here = stage !== 'morning'; if (!p.here) return;
    if (stage === 'coming') { if (goTo(p, dt, [21.2, 69], .95)) { stage = 'unlock'; wait.open = t + 1.5; sound.play('lock', { at: [27, -6, 65] }); } }
    else if (stage === 'unlock') { face(f, dt, 21, 40); if (t > wait.open) { place.doorTo = 1; sound.play('creak', { at: [16, -4, 66] }); stage = 'open'; wait.say = t + 1.5; } }
    else if (stage === 'open') { if (wait.say && t > wait.say) { wait.say = 0; speak(['guard', 'Lucia. You have an appointment. On your feet.'], ['dee', 'Bring us back something nice.'], ['me', 'Do they do take-out?']); aim('Go with the officer'); } if (her.z > 52) goTo(p, dt, [33, 78]) && face(f, dt, 21, 62); else face(f, dt, her.x, her.z); if (her.z > 67.6) { stage = 'walk'; aim('Walk to the gate'); speak(['guard', 'Right-hand side. No running.'], ['me', 'Long way for a short talk.'], ['guard', 'Then it is good exercise.']); } }
    else if (stage === 'walk') { const x = clamp(her.x + 7.5, 33, 114), gap = x - f.x; if (gap > 3 || Math.abs(78 - f.z) > 1.6) lead = true; else if (gap < .9) lead = false; if (lead) goTo(p, dt, [Math.max(x, f.x + .5), 78], .32 + clamp(gap / 8, 0, .68)); else if (gap < -5) face(f, dt, her.x, her.z); else face(f, dt, 140, 76); /* he goes in front, and waits when she stays behind */
      rush = her.v > 30 ? rush + dt : 0; if (rush > .8 && !talk.rush && !line) { talk.rush = 1; speak(['guard', 'I said walk.']); } if (her.x > 107) { stage = 'gate'; speak(['guard', 'Hold it there. Gate on the south side.', () => { sound.play('buzz', { at: [122, 2, 72] }); wait.gate = t + 1.1; }]); aim('Wait for the gate'); } }
    else if (stage === 'gate') { goTo(p, dt, [113, 79.5]) && face(f, dt, 122, 74); if (wait.gate && t > wait.gate) { wait.gate = 0; place.gateTo = 1; sound.play('roll', { at: [122, -6, 74] }); wait.go = t + 3; } if (wait.go && t > wait.go) { wait.go = 0; sound.play('slam', { at: [122, -6, 80], soft: .7 }); speak(['guard', 'Go ahead. Somebody will meet you on the other side.']); aim('Go through the gate'); stage = 'through'; } }
    else if (stage === 'through') { face(f, dt, her.x, her.z); if (her.x > 131 && !faded) { faded = true; aim(''); hush(); end.hidden = false; requestAnimationFrame(() => end.classList.add('on')); } } };
  // steps: hers and theirs, each when the shoe comes down
  const feet = (f, id, boots, tall = 11) => f.feet.forEach((q, i) => { const s = steps[i][id] ||= { down: true, at: 0 }; if (q.down && !s.down && t - s.at > .16) { s.at = t; sound.play('step', { at: [q.ball[0] * tall, FLOOR, q.ball[1] * tall], hard: clamp(f.v / 11 / 4.5, .12, 1), boots }); } s.down = !!q.down; });
  const tread = () => { feet(her, 'her'); if (P.dee.seen !== false || beside(P.dee) < 40) feet(P.dee.fig, 'dee', false, P.dee.tall); if (P.guard.here) feet(P.guard.fig, 'guard', true, P.guard.tall); };
  // ---------------------------------------------------------------- restart
  const reset = (inside) => { hush(); stage = 'morning'; t = away = 0; wait = {}; talk = {}; busy = walk = null; faded = false; place.reset(); aim(''); end.classList.remove('on'); end.hidden = true; people.reset(); dee = { at: 0, rest: 6 }; if (inside) { her.reset(); her.x = 21; her.z = 52; her.away = true; } };
  end.querySelector('[data-again]').onclick = () => { reset(false); home.start(); }; end.querySelector('[data-stay]').onclick = () => { home.start(); reset(true); };
  const me = {
    // whom she is talking to, for the camera: where, and from how high to look
    get partner() { if (!busy) return null; const p = busy.who, s = spotOf({ who: p.id }); return { id: p.id, x: s[0], z: s[1], el: p.pose === 'lie' ? -6 : p.pose === 'sit' ? 10 : RISEN }; },
    get stage() { return stage; }, get target() { return target && target.name(); }, get line() { return line && `${name(line.who)}: ${line.text}`; }, use, reset, talk, tread(dt) { t += dt; tread(); }, call: () => { wait.guard ??= t; },
    // the stick gives way while she goes somewhere by herself; any push takes over again
    steer(mx, my) { if (Math.hypot(mx, my) > .3) { if (walk) walk = null; if (busy && busy.t > .5 && !pick.childElementCount) busy = null; } if (!walk) return null; const d = [walk.to[0] - her.x, walk.to[1] - her.z], l = Math.hypot(...d); if (l < .5) return { stop: true }; return { yaw: Math.atan2(d[0], -d[1]) * 180 / Math.PI, push: clamp(l / 6, .28, .6) }; },
    step(dt, time) {
      t += dt; if (her.away) away += dt; talkOn(dt);
      if (walk) { const l = Math.hypot(walk.to[0] - her.x, walk.to[1] - her.z); if (l < .55 && her.v < 2) { her.x += (walk.to[0] - her.x) * ease(dt, 6); her.z += (walk.to[1] - her.z) * ease(dt, 6); const d = wrap(walk.face - her.h); her.h = wrap(her.h + d * ease(dt, 5)); if (Math.abs(d) < .04) { const f = walk.then; walk = null; f?.(); } } }
      if (busy) { busy.t += dt; const p = busy.who; if (!line && !queue.length && !pick.childElementCount || far(p)) { if (far(p)) hush(); busy = null; } else if (her.v < 1 && p.pose !== 'lie') { const d = wrap(Math.atan2(p.fig.x - her.x, -(p.fig.z - her.z)) - her.h); if (Math.abs(d) > .12) her.h = wrap(her.h + clamp(d * ease(dt, 4), -3 * dt, 3 * dt)); } }
      // small talk by itself
      if (stage === 'morning') { if (her.away) talk.hello = 1; else if (!talk.hello && t > 5 && !line) { talk.hello = 1; speak(['dee', 'Same yard as yesterday, Lucia. It will wait for you.']); } if (!talk.pass && her.away && beside(P.dee) < 5 && her.v > 6 && !line && !busy) { talk.pass = 1; speak(['dee', 'Excuse you. Coming through.']); } if (away > 200) wait.guard ??= t; if (wait.guard !== undefined && t > wait.guard && !busy && !line) { stage = 'coming'; Object.assign(P.guard.fig, { x: 64, z: 74, h: -1.57 }); sound.play('keys', { at: [64, -4, 74] }); if (P.zoey) speak(['zoey', 'Keys. Somebody has a visitor.']); } }
      deeOn(dt); guardOn(dt);
      const see = [her.x, FLOOR + 17.4, her.z]; for (const p of all) { const n = beside(p), looks = busy?.who === p || (p.pose !== 'lie' && n < (p.id === 'dee' ? 13 : 9) && (line?.who === 'me' || line?.who === p.id || p.id === 'dee' || p.id === 'guard')); people.gaze(p, dt, looks ? see : p.id === 'yolanda' && line?.who === 'guard' ? [21, 0, 66] : null); }
      tread();
      for (const k in took) if ((took[k] -= dt) < 0) { const at = { page: [26, -5, 18], pencil: [40, -6, 41], drip: [-7.3, -6, 60.6], snore: [58, 3, 5] }[k]; took[k] = { page: 14, pencil: 5, drip: 3.4, snore: 5.2 }[k] * (.7 + .6 * Math.random()); if (k !== 'drip' || place.water < .1) sound.play(k, { at }); }
      const now = busy || walk || pick.childElementCount || end.classList.contains('on') ? null : find(); if (now !== target || (now && act.firstElementChild.textContent !== now.name())) { target = now; act.hidden = !now; if (now) act.firstElementChild.textContent = now.name(); }
    },
  };
  return me;
}
