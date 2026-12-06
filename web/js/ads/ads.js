// Google AdSense for the game: display units in menus and loading screens, and H5 Games Ads (Ad Placement
// API) for interstitials at natural breaks and opt-in rewarded ads. Gameplay itself carries no display ads;
// interstitials during play happen only at breaks (pause, scene change) and at most every few minutes.
// Publisher: the same account as matthewcodergamer.github.io (ads.txt there covers this path).
import { bus } from '../core/bus.js';

const CLIENT = 'ca-pub-5025566183652379';
// The account's approved in-feed (fluid) unit, used in every place
const UNIT = { slot: '2048798319', format: 'fluid', layoutKey: '-5x+c5+s-27+gr' };
export const AD_SLOTS = new Proxy({}, { get: () => UNIT });    // every ad place uses the approved unit
const GAMEPLAY_GAP_MS = 2 * 60 * 1000;            // interstitials while playing: never closer than this

class Ads {
  constructor() {
    this.ready = false; this.lastBreak = 0; this.inGame = false; this.diag = { config: 'loading', breaks: [] };
    window.adsbygoogle = window.adsbygoogle || [];
    window.adBreak = window.adBreak || (o => window.adsbygoogle.push(o));
    window.adConfig = window.adConfig || (o => window.adsbygoogle.push(o));
    this.preview = !!window.__adsPreview;            // tests: build the ad units without contacting Google
    if (location.protocol === 'file:' || navigator.webdriver) { this.diag.config = this.preview ? 'preview' : 'off (local/test)'; return; }   // never request ads from tests
    const s = document.createElement('script'); s.async = true; s.crossOrigin = 'anonymous';
    s.src = `https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=${CLIENT}`;
    s.dataset.adFrequencyHint = '30s';                // the shortest gap Google allows between ad breaks
    s.onerror = () => { this.diag.config = 'blocked'; };
    document.head.appendChild(s);
    window.adConfig({ preloadAdBreaks: 'on', sound: 'on', onReady: () => { this.ready = true; this.diag.config = 'ready'; } });
  }
  enabled() { return this.preview || (this.diag.config !== 'blocked' && !this.diag.config.startsWith('off')); }
  // Interstitial at a natural break. type: 'start' | 'pause' | 'next' | 'browse'. Resolves when play may go on.
  interstitial(type, name) {
    if (!this.enabled() || this.preview) return Promise.resolve('off');
    if (this.inGame && type !== 'start' && performance.now() - this.lastBreak < GAMEPLAY_GAP_MS) return Promise.resolve('spaced');
    return new Promise(res => {
      let done = false, started = false; const fin = r => { if (done) return; done = true; this.diag.breaks.push({ type, name, r, t: Date.now() }); res(r); };
      try {
        window.adBreak({ type, name,
          beforeAd: () => { started = true; this.lastBreak = performance.now(); bus.emit('ad', { showing: true }); },
          afterAd: () => bus.emit('ad', { showing: false }),
          adBreakDone: info => fin(info?.breakStatus || 'done') });
      } catch { fin('error'); }
      setTimeout(() => { if (!started) fin('no-ad'); }, 1500);          // no ad available: never hold the player up
    });
  }
  // Opt-in rewarded ad: resolves true only when the player watched it to the end.
  reward(name) {
    if (!this.enabled()) return Promise.resolve({ ok: false, why: 'unavailable' });
    return new Promise(res => {
      let done = false, granted = false; const fin = why => { if (done) return; done = true; res({ ok: granted, why }); };
      try {
        window.adBreak({ type: 'reward', name,
          beforeAd: () => bus.emit('ad', { showing: true }), afterAd: () => bus.emit('ad', { showing: false }),
          beforeReward: showAdFn => showAdFn(),
          adDismissed: () => fin('dismissed'), adViewed: () => { granted = true; fin('viewed'); },
          adBreakDone: info => fin(info?.breakStatus || 'done') });
      } catch { fin('error'); }
    });
  }
  // Fill every [data-ad] placeholder under root that has a slot id, once it is on screen.
  display(root = document) {
    if (!this.enabled()) return;
    for (const el of root.querySelectorAll('[data-ad]')) {
      const key = el.dataset.ad, u = AD_SLOTS[key]; if (!u?.slot || el.dataset.adDone) continue;
      const fill = () => {
        if (el.dataset.adDone || !el.getClientRects().length) return; el.dataset.adDone = '1';
        el.innerHTML = `<ins class="adsbygoogle" style="display:block" data-ad-format="${u.format}"${u.layoutKey ? ` data-ad-layout-key="${u.layoutKey}"` : ''} data-ad-client="${CLIENT}" data-ad-slot="${u.slot}"></ins>`;
        if (!this.preview) try { window.adsbygoogle.push({}); } catch { /* blocked */ }
      };
      if ('IntersectionObserver' in window) new IntersectionObserver((es, io) => { if (es.some(e => e.isIntersecting)) { io.disconnect(); fill(); } }).observe(el); else fill();
    }
  }
}
export const ads = new Ads();
