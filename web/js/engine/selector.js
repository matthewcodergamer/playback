// Footage selection: given a scene edge and the clip currently on screen, choose the candidate with the
// best measured transition score (precomputed offline), avoiding immediate repeats for idle variety.
import { settings } from '../core/settings.js';
const BLOCKED = new Set(['rejected', 'unusable']);

export class Selector {
  constructor(manifest, quality) {
    this.m = manifest; this.q = quality; this.recent = [];
    this.group = {}; for (const g of manifest.groups || []) for (const id of g.members) this.group[id] = g;
  }
  usable(id) { const a = this.m.assets[id]; return a && !BLOCKED.has(a.review) && !(a.synthetic && settings.get('allowSynthetic') === false) && !!this.q.variantFor(a); }
  // Collapse resolution-equivalent sources: pick the member that natively offers the preferred variant.
  resolve(id) {
    const g = this.group[id]; if (!g) return id;
    const want = this.q.preferred();
    return g.members.find(m => this.m.assets[m]?.variants?.[want] && this.usable(m)) || g.members.find(m => this.usable(m)) || id;
  }
  score(from, to) {
    if (!from) return 0.6;
    const ids = new Set([to, ...(this.group[to]?.members || [])]);
    const froms = [from, ...(this.group[from]?.members || [])];
    let best = null;
    for (const f of froms) for (const e of this.m.transitions[f] || []) if (ids.has(e.to) && (!best || e.score > best.score)) best = e;
    return best;
  }
  pick(edge, fromId, { avoidRepeat = true } = {}) {
    const seen = new Set(); const cands = [];
    for (const raw of edge.assets || []) {
      const id = this.resolve(raw); const gid = this.group[id]?.id || id;
      if (seen.has(gid) || !this.usable(id)) continue; seen.add(gid); cands.push(id);
    }
    if (!cands.length) return null;
    const ranked = cands.map(id => {
      const t = this.score(fromId, id);
      const s = (t && typeof t === 'object' ? t.score : t) ?? 0.5;
      const rep = avoidRepeat && this.recent.includes(this.group[id]?.id || id) ? 0.25 : 0;
      return { id, s: s - rep, t };
    }).sort((a, b) => b.s - a.s);
    const best = ranked[0];
    return { id: best.id, asset: this.m.assets[best.id], variant: this.q.variantFor(this.m.assets[best.id]),
      transition: best.t && typeof best.t === 'object' ? best.t : null, alternatives: ranked.slice(1).map(r => r.id) };
  }
  played(id) { this.recent.push(this.group[id]?.id || id); if (this.recent.length > 3) this.recent.shift(); }
}
