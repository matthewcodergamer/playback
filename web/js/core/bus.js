// Tiny pub/sub used across engine, UI and diagnostics.
export class Bus {
  constructor() { this.m = new Map(); }
  on(ev, fn) { (this.m.get(ev) || this.m.set(ev, new Set()).get(ev)).add(fn); return () => this.off(ev, fn); }
  off(ev, fn) { this.m.get(ev)?.delete(fn); }
  emit(ev, data) { this.m.get(ev)?.forEach(fn => { try { fn(data); } catch (e) { console.error(`[bus:${ev}]`, e); } }); }
}
export const bus = new Bus();
