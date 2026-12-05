// Asset browser, transition inspector, coverage dashboard and review tool (static, works on GitHub Pages).
// Review decisions are stored in this browser and exported as JSON for `playback_pipeline review import`.
const $ = (s, r = document) => r.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const fmtB = b => b >= 1048576 ? (b / 1048576).toFixed(1) + ' MB' : (b / 1024).toFixed(0) + ' KB';
const RKEY = 'playback.reviews.local';
let M, COV, view = 'library', filters = { q: '', kind: 'clip', review: '', cam: '', flag: '' };
const reviews = () => { let r; try { r = JSON.parse(localStorage.getItem(RKEY) || '{}'); } catch { r = {}; } r.assets ||= {}; r.transitions ||= {}; r.candidates ||= {}; return r; };
const saveReviews = r => localStorage.setItem(RKEY, JSON.stringify(r));
const reviewOf = a => reviews().assets[a.id]?.status || a.review;
const chipFor = s => ({ approved: 'ok', rejected: 'bad', unusable: 'bad', needs_fix: 'warn' }[s] || 'info');

async function load() {
  [M, COV] = await Promise.all([fetch('data/manifest.json', { cache: 'no-cache' }).then(r => r.json()), fetch('data/coverage.json', { cache: 'no-cache' }).then(r => r.json()).catch(() => null)]);
  document.querySelectorAll('#tabs button').forEach(b => b.onclick = () => { view = b.dataset.tab; document.querySelectorAll('#tabs button').forEach(x => x.classList.toggle('on', x === b)); render(); });
  const h = location.hash.slice(1); if (h) { const [t, id] = h.split(':'); if (t) { view = t; document.querySelectorAll('#tabs button').forEach(x => x.classList.toggle('on', x.dataset.tab === t)); } render(); if (id) openAsset(id); } else render();
}
function render() { ({ library, segments, compare, timeline, coverage, missing, versions, diagnostics, reviews: reviewsView, ingest })[view](); }

function flags(a) {
  const f = [];
  if (a.discrepancies?.some(d => d.field === 'resolution')) f.push(['res mislabel', 'warn']);
  if (a.discrepancies?.some(d => d.field === 'fps')) f.push(['fps mislabel', 'warn']);
  if (a.discrepancies?.some(d => d.field === 'audio')) f.push(['no audio', 'info']);
  if (a.claimed?.some(c => c.overlay)) f.push(['3rd-party overlay', 'bad']);
  if (a.scenes?.cuts?.length) f.push([`${a.scenes.cuts.length} cut`, 'warn']);
  if (a.aliases?.length > 1) f.push([`${a.aliases.length} names`, 'info']);
  return f;
}
function library() {
  const cams = [...new Set(Object.values(M.assets).map(a => a.camera?.label).filter(Boolean))].sort();
  $('#view').innerHTML = `<div class="bar">
    <input id="q" placeholder="Search id / filename / label" value="${esc(filters.q)}" size="32">
    <select id="kind"><option value="">All kinds</option>${['clip', 'recording', 'segment'].map(k => `<option ${filters.kind === k ? 'selected' : ''}>${k}</option>`).join('')}</select>
    <select id="review"><option value="">Any review</option>${['auto_pending_review', 'approved', 'needs_fix', 'rejected', 'unusable'].map(k => `<option ${filters.review === k ? 'selected' : ''}>${k}</option>`).join('')}</select>
    <select id="cam"><option value="">Any camera</option>${cams.map(k => `<option ${filters.cam === k ? 'selected' : ''}>${k}</option>`).join('')}</select>
    <select id="flag"><option value="">Any flags</option>${['res mislabel', 'fps mislabel', '3rd-party overlay', 'cut', 'names'].map(k => `<option ${filters.flag === k ? 'selected' : ''}>${k}</option>`).join('')}</select>
    <span class="note" id="count"></span></div><div class="grid" id="grid"></div>`;
  for (const k of ['q', 'kind', 'review', 'cam', 'flag']) $('#' + k).oninput = e => { filters[k] = e.target.value; drawGrid(); };
  drawGrid();
}
function drawGrid() {
  const q = filters.q.toLowerCase();
  const list = Object.values(M.assets).filter(a => (!filters.kind || a.kind === filters.kind) && (!filters.review || reviewOf(a) === filters.review)
    && (!filters.cam || a.camera?.label === filters.cam) && (!filters.flag || flags(a).some(f => f[0].includes(filters.flag)))
    && (!q || [a.id, ...a.aliases, a.camera?.label, a.auto?.character].join(' ').toLowerCase().includes(q)))
    .sort((x, y) => x.original_name.localeCompare(y.original_name));
  $('#count').textContent = `${list.length} assets`;
  $('#grid').innerHTML = list.map(a => {
    const v = a.actual || {}; const r = reviewOf(a);
    return `<div class="card" data-id="${a.id}"><div class="th" style="background-image:url('${a.stills?.first || ''}')" data-mid="${a.stills?.mid || ''}" data-first="${a.stills?.first || ''}">
      <div class="badges">${flags(a).map(([t, c]) => `<span class="chip ${c}">${t}</span>`).join('')}</div></div>
      <div class="meta"><div class="id">${a.id} <span class="chip ${chipFor(r)}">${r.replace('auto_pending_review', 'pending')}</span></div>
      <div class="nm">${esc(a.original_name)}</div>
      <div>${(v.duration || 0).toFixed(2)}s · ${v.width}×${v.height} · ${v.fps}fps · ${esc(a.camera?.label || '—')} · ${esc(a.auto?.character || '')}</div></div></div>`;
  }).join('');
  document.querySelectorAll('.card').forEach(c => {
    c.onclick = () => openAsset(c.dataset.id);
    const th = $('.th', c); c.onmouseenter = () => th.dataset.mid && (th.style.backgroundImage = `url('${th.dataset.mid}')`); c.onmouseleave = () => th.style.backgroundImage = `url('${th.dataset.first}')`;
  });
}

// ---------- detail drawer with tracking overlay ----------
async function openAsset(id) {
  const a = M.assets[id]; if (!a) return; location.hash = `${view}:${id}`;
  const d = $('#drawer'); d.hidden = false;
  const v = a.variants.v1080 || a.variants.p540 || a.variants.v2160;
  const tr = (M.transitions[id] || []);
  const r = reviews().assets[id];
  d.innerHTML = `<button class="close">Close ✕</button><h2>${a.id}</h2><div class="note">${esc(a.original_name)}${a.aliases.length > 1 ? ` · also uploaded as ${a.aliases.slice(1).map(esc).join(', ')}` : ''}</div>
    <div class="player"><video controls muted playsinline src="${v ? v.url : ''}"></video><canvas></canvas></div>
    <label class="note"><input type="checkbox" id="ov" checked> tracking overlay (boxes, joints, body yaw)</label>
    <div class="sec"><h3>Camera motion (measured)</h3><canvas class="spark" id="spark" width="900" height="90"></canvas><div class="note" id="camtxt"></div></div>
    <div class="cols">
      <div class="sec"><h3>Claimed vs measured</h3><table>${claimRows(a)}</table></div>
      <div class="sec"><h3>Source &amp; processing</h3><table>
        <tr><th>source sha256</th><td style="word-break:break-all">${a.source_sha256}</td></tr><tr><th>stored</th><td>${esc(a.source_path)} (${fmtB(a.source_bytes)})</td></tr>
        <tr><th>source</th><td>${a.actual.codec} ${a.actual.width}×${a.actual.height} @ ${a.actual.fps} · ${a.actual.duration}s presented</td></tr>
        ${Object.entries(a.variants).map(([k, x]) => `<tr><th>${k}</th><td>${x.w}×${x.h} ${x.fps}fps ${x.duration}s · ${fmtB(x.bytes)}</td></tr>`).join('')}
        <tr><th>library version</th><td>v${a.library_version}</td></tr><tr><th>history</th><td>${a.history.map(h => h.op).join(' → ')}</td></tr></table></div>
    </div>
    <div class="sec"><h3>Boundary frames</h3><div class="stills"><img src="${a.stills?.first}" title="first"><img src="${a.stills?.mid}" title="mid"><img src="${a.stills?.last}" title="last"></div>
      <div class="note">Loop similarity (last→first SSIM): ${a.loop_ssim ?? '—'}</div></div>
    ${a.sheet ? `<div class="sec"><h3>Contact sheet</h3><img class="sheet" src="${a.sheet}"></div>` : ''}
    <div class="sec"><h3>Analysis notes</h3><div>${(a.auto?.notes || []).map(n => `<div>• ${esc(n)}</div>`).join('') || '<span class="note">none</span>'}</div>
      <div class="note">People tracked: ${(a.people || []).map(p => `${p.role} (${Math.round(p.coverage * 100)}% of frames)`).join(', ') || 'none detected'}</div>
      ${a.alignment ? `<div class="note">Located in recording: ${Object.entries(a.alignment).map(([rid, x]) => `${rid} ${x.status} ${x.start}s–${x.end}s (score ${x.score})`).join('; ')}</div>` : ''}</div>
    <div class="sec"><h3>Best next clips (measured compatibility)</h3><table><tr><th>to</th><th>class</th><th>score</th><th>visual</th><th>camera</th><th>subject</th><th>gap</th><th>tested</th><th></th></tr>
      ${tr.map(t => `<tr><td><a href="#" data-open="${t.to}">${t.to}</a></td><td><span class="chip ${t.class === 'exact_continuation' || t.class === 'strong' ? 'ok' : t.class === 'acceptable' ? 'info' : 'warn'}">${t.class}</span></td><td>${t.score}</td><td>${t.c.visual}</td><td>${t.c.camera}</td><td>${t.c.subject ?? '—'}</td><td>${t.c.gap_s ?? '—'}</td><td>${t.tested}</td><td><button class="btn" data-cmp="${t.to}">compare</button></td></tr>`).join('') || '<tr><td colspan="9" class="note">no compatible transitions scored</td></tr>'}</table></div>
    <div class="sec"><h3>Review</h3><div class="bar">${['approved', 'needs_fix', 'rejected', 'unusable', 'auto_pending_review'].map(s => `<button class="btn ${s === 'approved' ? 'ok' : s === 'rejected' || s === 'unusable' ? 'bad' : ''}" data-review="${s}">${s.replace('auto_pending_review', 'reset to pending')}</button>`).join('')}</div>
      <textarea id="rnote" rows="2" style="width:100%;background:var(--p);border:1px solid var(--line)" placeholder="Correction / note (e.g. camera is actually LOOK_LEFT)">${esc(r?.note || '')}</textarea>
      <div class="note">Current: <b>${reviewOf(a)}</b>. Stored in this browser; export from the Reviews tab.</div></div>`;
  $('.close', d).onclick = () => { d.hidden = true; location.hash = view; };
  d.querySelectorAll('[data-open]').forEach(x => x.onclick = e => { e.preventDefault(); openAsset(x.dataset.open); });
  d.querySelectorAll('[data-cmp]').forEach(x => x.onclick = () => { d.hidden = true; view = 'compare'; cmpA = id; cmpB = x.dataset.cmp; document.querySelectorAll('#tabs button').forEach(b => b.classList.toggle('on', b.dataset.tab === 'compare')); render(); });
  d.querySelectorAll('[data-review]').forEach(x => x.onclick = () => { const rv = reviews(); rv.assets[id] = { status: x.dataset.review, note: $('#rnote').value, ts: Date.now() / 1000, by: 'asset-browser' }; saveReviews(rv); openAsset(id); if (view === 'library') drawGrid(); });
  drawSpark(a);
  let track = null; try { track = await fetch(`data/analysis/${id}.json`).then(r => r.ok ? r.json() : null); } catch { /* none */ }
  overlay($('video', d), $('canvas', d), track);
}
function claimRows(a) {
  const c = a.claimed[0] || {}; const rows = [];
  rows.push(['resolution', c.resolution ? c.resolution + 'p' : '—', a.actual.height + 'p']);
  rows.push(['fps', c.fps ?? '—', a.actual.fps]);
  rows.push(['camera', (c.cam_actions || []).join(', ') || '—', a.camera?.label || '—']);
  rows.push(['character', (c.char_actions || []).join(', ') || '—', a.auto?.character || '—']);
  rows.push(['audio', 'expected', a.actual.audio ? a.actual.audio.codec : 'none']);
  const agree = (a.auto?.claim_check || []).map(x => `${x.claim}→${x.measured}: ${x.agrees ? 'agrees' : 'DISAGREES'}`).join('<br>');
  return rows.map(([k, cl, me]) => `<tr><th>${k}</th><td>${esc(cl)}</td><td><b>${esc(me)}</b></td></tr>`).join('') + (agree ? `<tr><th>check</th><td colspan="2">${agree}</td></tr>` : '');
}
function drawSpark(a) {
  const c = $('#spark'); if (!c || !a.camera) return; const ctx = c.getContext('2d'); ctx.clearRect(0, 0, c.width, c.height);
  fetch(`data/analysis/${a.id}.json`).then(r => r.ok ? r.json() : null).then(t => {
    const cv = t?.camera?.curve; if (!cv) return;
    const all = [...cv.yaw, ...cv.pitch].map(Math.abs); const mx = Math.max(0.05, ...all);
    const plot = (arr, col) => { ctx.strokeStyle = col; ctx.lineWidth = 2; ctx.beginPath(); arr.forEach((y, i) => { const x = i / Math.max(1, arr.length - 1) * c.width, yy = c.height / 2 - y / mx * (c.height / 2 - 6); i ? ctx.lineTo(x, yy) : ctx.moveTo(x, yy); }); ctx.stroke(); };
    ctx.strokeStyle = '#33344a'; ctx.beginPath(); ctx.moveTo(0, c.height / 2); ctx.lineTo(c.width, c.height / 2); ctx.stroke();
    plot(cv.yaw, '#ef8fbc'); plot(cv.pitch, '#8ab4ff');
    $('#camtxt').innerHTML = `<span style="color:#ef8fbc">yaw (right +)</span> total ${a.camera.total_yaw} · <span style="color:#8ab4ff">pitch (up +)</span> total ${a.camera.total_pitch} · zoom ${a.camera.total_zoom} · confidence ${a.camera.confidence} · units: frame-widths of apparent motion`;
  });
}
const BONES = [['l_shoulder', 'r_shoulder'], ['l_shoulder', 'l_elbow'], ['l_elbow', 'l_wrist'], ['r_shoulder', 'r_elbow'], ['r_elbow', 'r_wrist'], ['l_shoulder', 'l_hip'], ['r_shoulder', 'r_hip'], ['l_hip', 'r_hip'], ['l_hip', 'l_knee'], ['l_knee', 'l_ankle'], ['r_hip', 'r_knee'], ['r_knee', 'r_ankle']];
function overlay(video, canvas, track) {
  const ctx = canvas.getContext('2d');
  const draw = () => {
    if (!canvas.isConnected) return;
    canvas.width = canvas.clientWidth; canvas.height = canvas.clientHeight; ctx.clearRect(0, 0, canvas.width, canvas.height);
    if (track && $('#ov')?.checked) {
      // object-fit contain mapping
      const vw = video.videoWidth || 16, vh = video.videoHeight || 9, s = Math.min(canvas.width / vw, canvas.height / vh), ox = (canvas.width - vw * s) / 2, oy = (canvas.height - vh * s) / 2;
      const W = vw * s, H = vh * s, t = video.currentTime;
      track.tracks.forEach((tk, ti) => {
        let best = null; for (const f of tk.frames) if (Math.abs(f.t - t) < 0.11 && (!best || Math.abs(f.t - t) < Math.abs(best.t - t))) best = f;
        if (!best) return; const col = ti === 0 ? '#ef8fbc' : '#8ab4ff';
        const [x1, y1, x2, y2] = best.box; ctx.strokeStyle = col; ctx.lineWidth = 2; ctx.strokeRect(ox + x1 * W, oy + y1 * H, (x2 - x1) * W, (y2 - y1) * H);
        ctx.fillStyle = col; ctx.font = '12px sans-serif'; ctx.fillText(`${tk.role} yaw ${best.body_yaw}°${best.head_yaw != null ? ' head ' + best.head_yaw : ''}`, ox + x1 * W, oy + y1 * H - 4);
        ctx.lineWidth = 2; for (const [a, b] of BONES) { const p = best.j[a], q = best.j[b]; if (!p || !q || p[2] < 0.5 || q[2] < 0.5) continue; ctx.beginPath(); ctx.moveTo(ox + p[0] * W, oy + p[1] * H); ctx.lineTo(ox + q[0] * W, oy + q[1] * H); ctx.stroke(); }
      });
    }
    requestAnimationFrame(draw);
  };
  draw();
}

// ---------- detected segments in long recordings ----------
const ACOL = { IDLE: '#5b5d78', MOVE_FORWARD: '#7fd46b', MOVE_BACKWARD: '#f2b45c', MOVE_LATERAL: '#f2d45c', CUT: '#000', BLACK: '#000' };
const acol = l => ACOL[l] || (l.startsWith('CAM_LOOK') ? (l.includes('LEFT') || l.includes('RIGHT') ? '#ef8fbc' : '#8ab4ff') : '#888');
let segRec = null, segAction = '';
function segments() {
  const recs = Object.values(M.assets).filter(a => a.kind === 'recording' && a.discovered);
  if (!recs.length) { $('#view').innerHTML = '<p class="note">No recordings have been scanned yet (pipeline: <code>discover</code>).</p>'; return; }
  segRec ||= recs[0].id; const a = M.assets[segRec]; const D = a.discovered; const dur = a.actual.duration;
  const tl = a.timeline; const rv = reviews();
  const acts = [...new Set(D.candidates.map(c => c.action))].sort();
  const proxy = a.variants.p540?.url;
  const audioParts = tl ? tl.parts.filter(p => p.real_audio) : [];
  $('#view').innerHTML = `<div class="bar">Recording <select id="sr">${recs.map(r => `<option value="${r.id}" ${r.id === segRec ? 'selected' : ''}>${r.id} — ${esc(r.original_name)}</option>`).join('')}</select>
      Action <select id="sa"><option value="">all</option>${acts.map(x => `<option ${x === segAction ? 'selected' : ''}>${x}</option>`).join('')}</select>
      <span class="note">${D.candidates.length} detected segments · scanned at ${D.fps} fps</span></div>
    <div class="cols"><div><div class="player"><video id="sv" controls muted playsinline src="${proxy || ''}"></video></div>
      <div class="tl" id="stl" title="click to seek"></div><div class="note">Colour = measured action per 0.5 s: <span style="color:#7fd46b">forward</span> · <span style="color:#f2b45c">backward</span> · <span style="color:#f2d45c">lateral</span> · <span style="color:#ef8fbc">look left/right</span> · <span style="color:#8ab4ff">look up/down</span> · grey idle · black cut</div></div>
    <div><table>
      <tr><th>source file</th><td>${esc(a.original_name)}</td></tr><tr><th>actual</th><td>${a.actual.codec} ${a.actual.width}×${a.actual.height} @ <b>${a.actual.fps} fps</b> · ${dur.toFixed(1)} s</td></tr>
      <tr><th>audio</th><td>${a.actual.audio ? (audioParts.length ? 'real audio available via timeline part ' + audioParts.map(p => p.asset).join(', ') : esc(a.actual.audio.codec) + ' track (check: may be silent)') : (audioParts.length ? 'none in this file; real audio from ' + audioParts.map(p => p.asset).join(', ') : 'none')}</td></tr>
      ${tl ? `<tr><th>timeline</th><td>${tl.id}: ${tl.parts.map(p => `${p.asset} ${p.range[0]}–${p.range[1]} s @${p.video_fps}fps${p.real_audio ? ' +audio' : ''}`).join('<br>')}</td></tr>` : ''}
      ${a.overlap ? `<tr><th>relations</th><td>${Object.entries(a.overlap).map(([k, v]) => `${k}: ${v.relation}`).join('<br>')}</td></tr>` : ''}</table></div></div>
    <div class="sec"><h3>Detected segments</h3><table><tr><th>t0</th><th>t1</th><th>len</th><th>measured action</th><th>yaw/s</th><th>pitch/s</th><th>push/s</th><th>parallax</th><th>conf</th><th>review</th><th></th></tr>
    ${D.candidates.filter(c => !segAction || c.action === segAction).map(c => { const st = rv.candidates[c.id]?.status || a.candidate_reviews?.[c.id]?.status || 'pending'; const promoted = a.candidate_reviews?.[c.id]?.promoted;
      return `<tr><td><a href="#" data-play="${c.t0}|${c.t1}">${c.t0}</a></td><td>${c.t1}</td><td>${(c.t1 - c.t0).toFixed(1)}</td><td><span class="chip" style="border-color:${acol(c.action)};color:${acol(c.action)}">${c.action}</span></td>
      <td>${c.yaw}</td><td>${c.pitch}</td><td>${c.zoom}</td><td>${c.parallax}</td><td>${c.conf}</td><td><span class="chip ${chipFor(st)}">${st}</span>${promoted ? ` → <a href="#" data-open="${promoted}">${promoted}</a>` : ''}</td>
      <td><button class="btn ok" data-cr="${c.id}|approved|${c.action}">approve</button> <button class="btn bad" data-cr="${c.id}|rejected|${c.action}">reject</button></td></tr>`; }).join('')}</table>
    <p class="note">Approvals are stored in this browser. Export from Reviews, then <code>review import reviews.json</code> and <code>review promote</code> cut approved segments (frame-exact, audio sync re-verified) into playable clips.</p></div>`;
  $('#sr').onchange = e => { segRec = e.target.value; segments(); }; $('#sa').onchange = e => { segAction = e.target.value; segments(); };
  const v = $('#sv'), bar = $('#stl'); let stopAt = null;
  bar.innerHTML = D.windows.map(w => `<i style="position:absolute;top:0;bottom:0;left:${w.t / dur * 100}%;width:${0.5 / dur * 100 + 0.02}%;background:${acol(w.label)}"></i>`).join('') + '<div class="ph"></div>';
  bar.onclick = e => { const b = bar.getBoundingClientRect(); v.currentTime = (e.clientX - b.left) / b.width * dur; };
  v.ontimeupdate = () => { $('.ph', bar).style.left = (v.currentTime / dur * 100) + '%'; if (stopAt && v.currentTime >= stopAt) { v.pause(); stopAt = null; } };
  document.querySelectorAll('[data-play]').forEach(x => x.onclick = e => { e.preventDefault(); const [t0, t1] = x.dataset.play.split('|').map(Number); v.currentTime = t0; stopAt = t1; v.play(); });
  document.querySelectorAll('[data-open]').forEach(x => x.onclick = e => { e.preventDefault(); openAsset(x.dataset.open); });
  document.querySelectorAll('[data-cr]').forEach(x => x.onclick = () => { const [id, status, action] = x.dataset.cr.split('|'); const r = reviews(); r.candidates[id] = { status, action, ts: Date.now() / 1000, by: 'asset-browser' }; saveReviews(r); segments(); });
}

// ---------- compare ----------
let cmpA = null, cmpB = null;
function compare() {
  const ids = Object.values(M.assets).filter(a => a.kind !== 'recording').map(a => a.id).sort((x, y) => M.assets[x].original_name.localeCompare(M.assets[y].original_name));
  cmpA ||= ids[0]; cmpB ||= (M.transitions[cmpA] || [])[0]?.to || ids[1];
  const opt = sel => ids.map(i => `<option value="${i}" ${i === sel ? 'selected' : ''}>${i} — ${esc(M.assets[i].original_name.slice(0, 60))}</option>`).join('');
  const t = (M.transitions[cmpA] || []).find(x => x.to === cmpB);
  $('#view').innerHTML = `<div class="bar">A (outgoing) <select id="ca">${opt(cmpA)}</select> B (incoming) <select id="cb">${opt(cmpB)}</select> <button class="btn" id="seam">▶ Play A → B seam</button></div>
    <div class="diffwrap"><div><div class="note">A last frame</div><img id="ia" crossorigin="anonymous" src="${M.assets[cmpA].stills?.last}"></div><div><div class="note">B first frame</div><img id="ib" crossorigin="anonymous" src="${M.assets[cmpB].stills?.first}"></div><div><div class="note">absolute difference</div><canvas id="cd"></canvas></div></div>
    <div class="sec"><h3>Score</h3>${t ? `<table>${Object.entries(t.c).map(([k, v]) => `<tr><th>${k}</th><td>${v ?? '—'}</td></tr>`).join('')}<tr><th>class</th><td>${t.class} (${t.score}) · method ${t.method} · ${t.tested}</td></tr></table>` : '<div class="note">This pair scored as incompatible (not in the exported graph).</div>'}</div>
    <div class="player" id="seamplayer"><video muted playsinline></video><video muted playsinline style="opacity:0"></video></div>`;
  $('#ca').onchange = e => { cmpA = e.target.value; compare(); }; $('#cb').onchange = e => { cmpB = e.target.value; compare(); };
  const diff = () => { const a = $('#ia'), b = $('#ib'); if (!a.complete || !b.complete) return; const c = $('#cd'); c.width = 320; c.height = 180; const x = c.getContext('2d');
    x.drawImage(a, 0, 0, 320, 180); const A = x.getImageData(0, 0, 320, 180); x.drawImage(b, 0, 0, 320, 180); const B = x.getImageData(0, 0, 320, 180); let s = 0;
    for (let i = 0; i < A.data.length; i += 4) { for (let k = 0; k < 3; k++) { const d = Math.abs(A.data[i + k] - B.data[i + k]); A.data[i + k] = d * 2; s += d; } } x.putImageData(A, 0, 0);
    x.fillStyle = '#fff'; x.font = '12px sans-serif'; x.fillText(`mean abs diff ${(s / (320 * 180 * 3)).toFixed(1)}`, 6, 14); };
  $('#ia').onload = diff; $('#ib').onload = diff; diff();
  $('#seam').onclick = async () => {
    const [va, vb] = document.querySelectorAll('#seamplayer video');
    va.src = M.assets[cmpA].variants.v1080.url; vb.src = M.assets[cmpB].variants.v1080.url; vb.load(); va.style.opacity = 1; vb.style.opacity = 0;
    await va.play(); va.onended = () => { vb.play().then(() => { vb.style.opacity = 1; va.style.opacity = 0; }); };
  };
}

// ---------- timeline ----------
function timeline() {
  const sc = M.scenes[0]; const rec = Object.values(M.assets).find(a => a.kind === 'recording');
  $('#view').innerHTML = `<div class="sec"><h3>Scene graph: ${esc(sc?.title || 'none')}</h3><div class="note">${esc(sc?.notes || '')}</div><div class="beats">${(sc?.beats || []).map(b => `<div class="beat"><h4>${esc(b.label)} <span class="chip">${b.type}</span></h4><div class="note">${b.id}</div>
      ${sc.edges.filter(e => e.from === b.id).map(e => `<div class="edge"><b>${e.action}</b> ${e.cam_from ? `cam ${e.cam_from}→${e.cam_to || e.cam_from}` : ''} → ${e.to || b.id}<div class="th">${(e.assets || []).map(id => M.assets[id] ? `<img title="${id}" data-open="${id}" src="${M.assets[id].stills?.first}">` : `<span class="chip bad">${id}?</span>`).join('')}</div></div>`).join('')}</div>`).join('')}</div></div>
    ${rec ? `<div class="sec"><h3>Recording: ${esc(rec.original_name)}</h3><div class="player" style="max-width:960px"><video controls muted playsinline src="${rec.variants.p540?.url}"></video></div>
      <div class="tl" id="tl"></div><div class="note">Grey: detected shots (${rec.segments?.shots?.length || 0}). Pink: uploaded clips located in this recording by frame matching. Click to seek.</div><div id="aligntbl"></div></div>` : ''}`;
  document.querySelectorAll('[data-open]').forEach(x => x.onclick = () => openAsset(x.dataset.open));
  if (!rec) return;
  const tl = $('#tl'), vid = $('.player video'), dur = rec.actual.duration;
  tl.innerHTML = (rec.segments?.shots || []).map(s => `<div class="shot" style="left:${s.t0 / dur * 100}%;width:${(s.t1 - s.t0) / dur * 100}%" title="${s.t0}s–${s.t1}s"></div>`).join('') +
    Object.values(M.assets).filter(a => a.alignment?.[rec.id]?.status === 'matched').map(a => { const x = a.alignment[rec.id]; return `<div class="clip" style="left:${x.start / dur * 100}%;width:${Math.max(0.3, (x.end - x.start) / dur * 100)}%" title="${a.id} ${x.start}s"></div>`; }).join('') + '<div class="ph"></div>';
  tl.onclick = e => { const b = tl.getBoundingClientRect(); vid.currentTime = (e.clientX - b.left) / b.width * dur; };
  vid.ontimeupdate = () => { $('.ph', tl).style.left = (vid.currentTime / dur * 100) + '%'; };
  const rows = Object.values(M.assets).filter(a => a.alignment?.[rec.id]).sort((x, y) => x.alignment[rec.id].start - y.alignment[rec.id].start);
  $('#aligntbl').innerHTML = `<table><tr><th>clip</th><th>status</th><th>start</th><th>end</th><th>score</th><th>name</th></tr>${rows.map(a => { const x = a.alignment[rec.id]; return `<tr><td><a href="#" data-seek="${x.start}">${a.id}</a></td><td><span class="chip ${x.status === 'matched' ? 'ok' : x.status === 'weak' ? 'warn' : ''}">${x.status}</span></td><td>${x.start}</td><td>${x.end}</td><td>${x.score}</td><td class="note">${esc(a.original_name)}</td></tr>`; }).join('')}</table>`;
  document.querySelectorAll('[data-seek]').forEach(x => x.onclick = e => { e.preventDefault(); vid.currentTime = +x.dataset.seek; vid.play(); });
}

// ---------- coverage ----------
function coverage() {
  if (!COV) { $('#view').innerHTML = '<p class="note">coverage.json missing — run the pipeline export.</p>'; return; }
  const S = COV.summary, local = reviews();
  const localApproved = COV.requirements.filter(r => r.assets.some(id => local.assets[id]?.status === 'approved')).length;
  const kp = (l, v, n) => `<div class="kpi"><b>${v}%</b><span>${l}${n ? ` · ${n}` : ''}</span></div>`;
  const cats = Object.keys(S.categories);
  $('#view').innerHTML = `<p class="note">${esc(S.definition)}. Formula: verified supported requirements / total defined requirements × 100. Multiple recordings of one action count once.</p>
    <div class="kpis">${kp('footage exists', S.percent.footage, `${S.totals.footage}/${S.totals.total}`)}${kp('analysed', S.percent.analysed)}${kp('approved (committed)', S.percent.approved)}${kp('engine seam-tested', S.percent.engine_tested)}${kp('VERIFIED', S.percent.verified, `${S.totals.verified}/${S.totals.total}`)}</div>
    <p class="note">Including approvals stored only in this browser: ${localApproved}/${S.totals.total} requirements have approved footage (export them from Reviews, then run <code>review import</code>).</p>
    <div class="sec"><h3>By category</h3><table><tr><th>category</th><th>total</th><th>footage</th><th>analysed</th><th>approved</th><th>tested</th><th>verified</th><th>verified %</th></tr>
    ${cats.map(c => { const x = S.categories[c]; return `<tr><td>${c}</td><td>${x.total}</td><td>${x.footage}</td><td>${x.analysed}</td><td>${x.approved}</td><td>${x.engine_tested}</td><td>${x.verified}</td><td><div class="fbar"><i style="width:${x.percent.verified}%"></i></div>${x.percent.verified}% (footage ${x.percent.footage}%)</td></tr>`; }).join('')}</table></div>
    <div class="sec"><h3>Requirements</h3><div class="bar"><select id="cf"><option value="">All categories</option>${cats.map(c => `<option>${c}</option>`).join('')}</select><select id="sf"><option value="">Any status</option><option value="nofootage">No footage</option><option value="footage">Has footage</option><option value="tested">Engine tested</option></select></div><div id="rt"></div></div>`;
  const draw = () => { const cf = $('#cf').value, sf = $('#sf').value;
    $('#rt').innerHTML = `<table><tr><th>id</th><th>requirement</th><th>category</th><th>footage</th><th>analysed</th><th>approved</th><th>tested</th><th>verified</th><th>assets</th></tr>${COV.requirements.filter(r => (!cf || r.category === cf) && (!sf || (sf === 'nofootage' ? !r.footage : sf === 'footage' ? r.footage : r.engine_tested)))
      .map(r => `<tr><td>${r.id}</td><td>${esc(r.label)}</td><td>${r.category}</td>${['footage', 'analysed', 'approved', 'engine_tested', 'verified'].map(k => `<td>${r[k] ? '<span class="chip ok">yes</span>' : '<span class="chip">no</span>'}</td>`).join('')}<td>${r.assets.map(a => `<a href="#" data-open="${a}">${a}</a>`).join(' ')}</td></tr>`).join('')}</table>`;
    document.querySelectorAll('#rt [data-open]').forEach(x => x.onclick = e => { e.preventDefault(); openAsset(x.dataset.open); }); };
  $('#cf').onchange = draw; $('#sf').onchange = draw; draw();
}
function missing() {
  let un = {}; try { un = JSON.parse(localStorage.getItem('playback.unsupported') || '{}'); } catch { /* none */ }
  const nofoot = COV ? COV.requirements.filter(r => !r.footage) : [];
  $('#view').innerHTML = `<div class="sec"><h3>Requirements with no footage (${nofoot.length})</h3><table><tr><th>id</th><th>requirement</th><th>category</th></tr>${nofoot.map(r => `<tr><td>${r.id}</td><td>${esc(r.label)}</td><td>${r.category}</td></tr>`).join('')}</table></div>
    <div class="sec"><h3>Unsupported actions attempted during play (this browser)</h3><table><tr><th>beat</th><th>camera</th><th>action</th><th>times</th></tr>${Object.entries(un).sort((a, b) => b[1] - a[1]).map(([k, n]) => { const [b, c, a] = k.split('|'); return `<tr><td>${b}</td><td>${c}</td><td>${a}</td><td>${n}</td></tr>`; }).join('') || '<tr><td colspan="4" class="note">none recorded yet — play the game first</td></tr>'}</table>
    <button class="btn" id="dlun">Export JSON</button></div>`;
  $('#dlun').onclick = () => download('unsupported_actions.json', un);
}
function versions() {
  $('#view').innerHTML = `<p class="note">Every ingest that adds footage creates a library version. Snapshots live in <code>library/versions/</code>; roll back the web manifest with <code>python -m playback_pipeline rollback &lt;version&gt;</code>.</p>` +
    M.versions.slice().reverse().map(v => `<div class="sec"><h3>Library v${v.version} — ${new Date(v.created * 1000).toLocaleString()}</h3><div class="note">${esc(v.note)}</div>
    <div>${v.added.length} new source files, ${v.duplicates.length} duplicate uploads detected (identical bytes)</div>
    <table><tr><th>kind</th><th>file</th><th>sha256</th></tr>${v.added.map(x => `<tr><td>${x.kind}</td><td>${esc(x.name)}</td><td class="note">${x.sha256.slice(0, 16)}…</td></tr>`).join('')}
    ${v.duplicates.map(x => `<tr><td><span class="chip warn">duplicate</span></td><td>${esc(x.name)}</td><td class="note">${x.sha256.slice(0, 16)}…</td></tr>`).join('')}</table></div>`).join('');
}
function diagnostics() {
  let s = []; try { s = JSON.parse(localStorage.getItem('playback.metrics.sessions') || '[]'); } catch { /* none */ }
  const st = (arr, f = 'ms') => { const x = arr.map(r => r[f]).filter(Number.isFinite).sort((a, b) => a - b); return x.length ? `n=${x.length} p50=${x[Math.floor(x.length / 2)]} p95=${x[Math.floor(x.length * .95)]} max=${x[x.length - 1]}` : '—'; };
  $('#view').innerHTML = `<p class="note">Measured in your browser during play (stored locally, last 10 sessions). Nothing here is simulated.</p>` +
    (s.slice().reverse().map(x => `<div class="sec"><h3>${new Date(x.started).toLocaleString()}</h3><table>
      <tr><th>input → first new frame (ms)</th><td>${st(x.latency)}</td></tr><tr><th>clip switch (ms)</th><td>${st(x.transitions)}</td></tr>
      <tr><th>buffering events</th><td>${x.buffering.length} ${st(x.buffering)}</td></tr><tr><th>presented fps</th><td>${st(x.fps, 'fps')}</td></tr>
      <tr><th>seam mean abs diff</th><td>${st(x.seams.filter(q => q.kind === 'cut_diff'), 'mad')}</td></tr><tr><th>errors</th><td>${x.decoderErrors.length}</td></tr><tr><th>unsupported inputs</th><td>${x.unsupported.length}</td></tr>
      <tr><th>device</th><td class="note">${esc(x.ua)}</td></tr></table></div>`).join('') || '<p>No sessions recorded yet.</p>') + '<button class="btn" id="dlm">Export metrics JSON</button>';
  $('#dlm').onclick = () => download('playback_metrics.json', s);
}
function reviewsView() {
  const r = reviews(); const n = Object.keys(r.assets).length;
  $('#view').innerHTML = `<p>${n} asset decisions and ${Object.keys(r.candidates).length} segment decisions stored in this browser.</p><div class="bar"><button class="btn ok" id="exp">Export reviews.json</button><button class="btn bad" id="clr">Clear local decisions</button></div>
    <p class="note">Commit them with: <code>python -m playback_pipeline review import reviews.json</code> then <code>python -m playback_pipeline export</code>. Auto-analysis never approves anything.</p>
    <table><tr><th>asset</th><th>decision</th><th>note</th></tr>${Object.entries(r.assets).map(([id, v]) => `<tr><td><a href="#" data-open="${id}">${id}</a></td><td><span class="chip ${chipFor(v.status)}">${v.status}</span></td><td>${esc(v.note)}</td></tr>`).join('')}</table>`;
  $('#exp').onclick = () => download('reviews.json', r); $('#clr').onclick = () => { if (confirm('Clear local review decisions?')) { localStorage.removeItem(RKEY); reviewsView(); } };
  document.querySelectorAll('[data-open]').forEach(x => x.onclick = e => { e.preventDefault(); openAsset(x.dataset.open); });
}
function ingest() {
  $('#view').innerHTML = `<div class="sec"><h3>Adding footage</h3><p>This site is static (GitHub Pages), so video processing runs in the pipeline, not in the browser.</p>
    <ol><li>Put new ZIPs or MP4s anywhere locally (or a direct download URL).</li><li>Run <code>python -m playback_pipeline run path/to/new.zip --note "what this upload is"</code> from <code>pipeline/</code>.</li>
    <li>Only new bytes are processed (SHA-256 dedupe); a new library version is created; existing approvals are preserved.</li><li>Commit and push — GitHub Actions validates the manifest, scene graph and tests, then Pages redeploys.</li></ol>
    <p>Or use the <b>Ingest footage</b> GitHub Actions workflow (Actions → Ingest footage → Run workflow) with a direct file URL.</p></div>
    <div class="sec"><h3>Current library</h3><pre>${esc(JSON.stringify({ library_version: M.library_version, assets: Object.keys(M.assets).length, transition_classes: M.transition_classes, problems: M.problems }, null, 1))}</pre></div>`;
}
function download(name, obj) { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(obj, null, 1)], { type: 'application/json' })); a.download = name; a.click(); }
load();
