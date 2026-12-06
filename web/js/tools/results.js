// Results page: everything measured and produced so far, read live from the published data files
// (manifest.json, composites.json, coverage.json) and from results/ (evidence images, screenshots and playtest
// sheets copied from docs/ by the Pages workflow; listed in results/index.json).
import { Compositor } from '../media/compositor.js';
import { ads } from '../ads/ads.js';

const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const mb = b => (b / 1048576).toFixed(1) + ' MB';
const get = async (u, fallback = null) => { try { const r = await fetch(u, { cache: 'no-cache' }); if (!r.ok) throw 0; return await r.json(); } catch { return fallback; } };
const date = s => new Date(s * 1000).toISOString().slice(0, 10);

const [m, comps, cov, files, play, build] = await Promise.all([get('data/manifest.json'), get('data/composites.json', {}), get('data/coverage.json'),
  get('results/index.json', { compositing: [], screenshots: [], playtest: [] }), get('results/playtest/playtest.json'), get('data/build.json')]);

const assets = Object.values(m.assets);
const kinds = assets.reduce((a, x) => (a[x.kind] = (a[x.kind] || 0) + 1, a), {});
const variants = assets.flatMap(a => Object.values(a.variants || {}));
const bytes = variants.reduce((s, v) => s + (v.bytes || 0), 0);
const hours = assets.filter(a => a.kind === 'recording' || a.kind === 'clip').reduce((s, a) => s + (a.actual?.duration || 0), 0) / 60;
const edges = m.scenes[0].edges.length;
const cs = m.coverage_summary;
const img = (dir, name, cap) => `<figure><a href="results/${dir}/${name}" target="_blank"><img loading="lazy" src="results/${dir}/${name}" alt="${esc(cap || name)}"></a><figcaption>${esc(cap || name.replace(/[_-]/g, ' ').replace(/\.\w+$/, ''))}</figcaption></figure>`;
const hasFile = (dir, n) => (files[dir] || []).includes(n);

let html = `<div class="hero"><h1>Library v${m.library_version}</h1><span class="chip ok">live</span><span style="color:var(--dim)">manifest generated ${date(m.generated)}${build ? ` · live build <a href="https://github.com/matthewcodergamer/playback/commit/${esc(build.commit)}" style="color:var(--acc)">${esc(build.short)}</a> deployed ${esc(build.deployed)}` : ''} · every number on this page is read from the published data</span></div>
<section class="block" id="library"><h2>What is uploaded</h2>
<p class="lead">All footage you uploaded, ingested incrementally across ${m.versions.length} library versions. Originals are preserved untouched in the repository; the game plays browser copies.</p>
<div class="kpis">
 <div class="kpi"><b>${assets.length}</b><small>assets (${Object.entries(kinds).map(([k, n]) => `${n} ${k}${n > 1 ? 's' : ''}`).join(', ')})</small></div>
 <div class="kpi"><b>${variants.length}</b><small>playable video files · ${mb(bytes)}</small></div>
 <div class="kpi"><b>${hours.toFixed(0)} min</b><small>of recorded footage analysed</small></div>
 <div class="kpi"><b>${edges}</b><small>scene moves the engine can play</small></div>
 <div class="kpi"><b>${Object.keys(m.transitions).length}</b><small>clips with scored transitions</small></div>
 <div class="kpi"><b>${cs.percent.footage}%</b><small>of required moves have footage · ${cs.percent.engine_tested}% engine-tested</small></div>
</div>
<table class="ver"><tr><th>Version</th><th>Date</th><th>What it added</th><th>Files</th></tr>
${m.versions.map(v => `<tr><td>v${v.version}</td><td>${date(v.created)}</td><td>${esc(v.note || '')}</td><td>${(v.added || []).map(a => esc(a.name)).join('<br>')}</td></tr>`).join('')}</table>
</section>`;

const zoneComps = Object.values(comps).filter(x => x.method === 'zone').sort((a, b) => (b.quality?.auto_ok ? 1 : 0) - (a.quality?.auto_ok ? 1 : 0));
for (const d of zoneComps) {
  const q = d.quality, ok = q.auto_ok;
  html += `<section class="block" id="${zoneComps[0] === d ? 'composite' : 'composite-' + esc(d.id)}"><h2>Living-world idle — pose ${esc(d.pose)} ${ok ? '<span class="chip ok">in the game</span>' : '<span class="chip bad">failed its quality gate — not used</span>'}</h2>
<p class="lead">At the window the room and yard run on their own recorded loop while Lucia idles on hers. Pixels inside a conservative zone around her come from her recorded frame,
re-projected through the tracked camera; everything else comes from the world frame. No cut-out, no invented background. Below it runs live in your browser, from the same files the game uses.</p>
<div class="cols">
 <div><div class="live" ${ok ? `data-live="${esc(d.id)}"` : ''}><span class="tag">${ok ? 'Composite — live (WebGL2)' : 'Not shown live: failed quality gate'}</span>${ok ? '' : `<video class="orig" muted playsinline loop autoplay src="results/compositing/${esc(d.id)}_preview.mp4"></video>`}</div><figcaption>world loop ${d.env.duration}s · Lucia loop ${d.char.duration}s · the pair only repeats every ~${Math.round(lcm(d.env.frames, d.char.frames) / d.fps)}s</figcaption></div>
 <div><div class="live"><span class="tag">Original recorded idle clip (loops every ${m.assets[d.source]?.actual?.duration || '?'}s)</span>
   <video class="orig" muted playsinline loop autoplay src="${esc(m.assets[d.source]?.variants?.v1080?.url || '')}"></video></div><figcaption>source ${esc(d.source)} — the clip the game used to repeat</figcaption></div>
</div>
<div class="kpis" style="margin-top:1rem">
 <div class="kpi"><b>${q.zone_leak_max === 0 ? '0' : q.zone_leak_max}</b><small>Lucia pixels outside her zone</small></div>
 <div class="kpi"><b>${q.invented_pixels}</b><small>invented pixels</small></div>
 <div class="kpi"><b>${q.holdout_mad_zone_rect}</b><small>error vs original, same moment (of 255)</small></div>
 <div class="kpi"><b>${q.feather_mismatch_mean}</b><small>background mismatch across the join (mean)</small></div>
 <div class="kpi"><b>${q.camera.window_drift_px_max}px</b><small>max camera drift tracked</small></div>
 <div class="kpi"><b>${q.auto_ok ? 'passed' : 'failed'}</b><small>offline quality gate · review: ${esc(d.review)}</small></div>
</div>
<div class="gal">
 ${hasFile('compositing', `${d.id}_preview.mp4`) ? `<figure><video controls muted loop playsinline preload="metadata" src="results/compositing/${d.id}_preview.mp4"></video><figcaption>14 s offline render with both clocks running (counters bottom-left)</figcaption></figure>` : ''}
 ${hasFile('compositing', `${d.id}_evidence.jpg`) ? img('compositing', `${d.id}_evidence.jpg`, 'Evidence: original world frame, original Lucia frame, zone matte, composite, x4 differences') : ''}
 ${hasFile('screenshots', 'composite_gpu_vs_reference.jpg') ? img('screenshots', 'composite_gpu_vs_reference.jpg', 'Chrome GPU output | offline math | x4 difference (automated test, MAD 2.7)') : ''}
 ${hasFile('screenshots', 'composite_live.png') ? img('screenshots', 'composite_live.png', 'The game during the living-world idle (automated test capture)') : ''}
</div>
${ok ? '' : `<p style="color:var(--bad);font-size:.85rem">Why it fails: ${q.lucia_loop_crossfade_mad_max >= 12 ? `Lucia's loop ends in a different pose than it starts (crossfade difference ${q.lucia_loop_crossfade_mad_max}, limit 12)` : ''} ${q.env_loop?.seam_mad_ref >= 10 ? `· the world loop seam is too visible (${q.env_loop.seam_mad_ref}, limit 10)` : ''} ${q.camera?.window_drift_px_max > 30 ? `· the camera drifts ${q.camera.window_drift_px_max}px in the only still stretch` : ''}. The game keeps the recorded idle here.</p>`}
<p style="color:var(--dim);font-size:.85rem">Limits: about ${Math.round(q.zone_frac_of_picture * 100)}% of the picture (her and the wall/window behind her) runs on her clock; only the centre window framing is covered so far. Earlier cut-out attempts failed and are documented in docs/COMPOSITING.md.</p>
</section>`;
}

if (play) {
  const rows = Object.entries(play).filter(([, v]) => Array.isArray(v)).flatMap(([dev, list]) => list.map(r => ({ dev, ...r })));
  html += `<section class="block" id="playtest"><h2>Hands-on playtest</h2>
<p class="lead">Controls pressed one by one in Chrome (desktop keyboard and phone multi-touch), with what the engine played, the measured seam and the input-to-picture latency.</p>
<div class="gal">${(files.playtest || []).filter(n => /\.(jpg|png)$/.test(n)).map(n => img('playtest', n)).join('')}</div>
<table style="margin-top:.8rem"><tr><th>Device</th><th>Input</th><th>Pose</th><th>Result</th><th>Seam MAD</th><th>Latency</th></tr>
${rows.map(r => `<tr><td>${esc(r.dev)}</td><td>${esc(r.input)}</td><td>${esc(r.pose_before)}</td><td>${esc(r.result)}</td><td>${r.seam_mad ?? '–'}</td><td>${r.latency_ms != null ? r.latency_ms + ' ms' : '–'}</td></tr>`).join('')}</table></section>`;
}

if (cov) {
  const c = cov.summary;
  html += `<section class="block" id="coverage"><h2>Coverage</h2><p class="lead">${esc(c.definition)}. Nothing is marked verified until you approve footage in the asset browser.</p>
<table><tr><th>Category</th><th>Required</th><th>Has footage</th><th>Engine-tested</th><th>Verified</th></tr>
${Object.entries(c.categories).map(([k, v]) => `<tr><td>${esc(k.replace(/_/g, ' '))}</td><td>${v.total}</td><td>${v.footage} (${v.percent.footage}%)</td><td>${v.engine_tested}</td><td>${v.verified}</td></tr>`).join('')}
<tr><th>Total</th><th>${c.totals.total}</th><th>${c.totals.footage} (${c.percent.footage}%)</th><th>${c.totals.engine_tested} (${c.percent.engine_tested}%)</th><th>${c.totals.verified}</th></tr></table>
${(cov.summary.unsupported || cs.unsupported || []).length ? `<p style="color:var(--dim)">Still needs footage: ${(cs.unsupported || []).map(esc).join(', ')}</p>` : ''}</section>`;
}

html += `<section class="block" id="shots"><h2>Screenshots from the automated browser tests</h2>
<div class="gal">${(files.screenshots || []).filter(n => /\.(png|jpg)$/.test(n)).map(n => img('screenshots', n)).join('') || '<p class="missing">No screenshots published.</p>'}</div></section>`;
let adN = 0;   // an in-feed ad before every section
$('#main').innerHTML = html.replace(/<section class="block"/g, m => `<div class="ad-box" data-ad="results${adN++}" style="margin:0 0 1rem"></div>` + m);
ads.display();

function lcm(a, b) { const g = (x, y) => (y ? g(y, x % y) : x); return a / g(a, b) * b; }

// live composite, same compositor the game uses (only composites that passed their gate)
for (const host of document.querySelectorAll('[data-live]')) {
  const d = comps[host.dataset.live], info = host.nextElementSibling;
  const c = new Compositor(host);
  if (!c.supported) info.textContent += ' · WebGL2 unavailable in this browser (the game falls back to the recorded idle)';
  else {
    const go = async () => { try { await c.prepare(d); await c.start(d); } catch (e) { info.textContent += ' · could not start: ' + e.message; } };
    const io = new IntersectionObserver(es => es.forEach(e => e.isIntersecting ? (c.active ? c.resume() : go()) : c.pause()), { threshold: 0.2 });
    io.observe(host);
  }
}
