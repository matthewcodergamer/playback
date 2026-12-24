// Her bones at eight moments of a steady walk, exactly as the page works them out: for fitting the shirt over the trousers
import fs from 'fs'; const LAB = process.argv[2]; const W = await import(LAB + '/walk.js'), B = await import(LAB + '/body.js');
B.rig(JSON.parse(fs.readFileSync(process.argv[3]))); W.rest(); const { who } = W, view = { az: 200, el: 0, yaw: 0, pitch: 0 }, want = { az: 200, el: 0 }, out = []; let t = 0, last = 0;
who.h = 164; const dt = 1 / 480; for (let i = 0; i < 480 * 4.2; i++) { t += dt; view.yaw = 0; W.who.ref = null; W.walk(dt, t, 0, -1, false, view, want, [0, 0]); if (who.z > 40) who.z -= 0; const p = B.out.phase * 8; if (t > 2.2 && Math.floor(p) !== Math.floor(last)) out[Math.floor(p) % 8] = [...B.bones]; last = p; }
fs.writeFileSync(process.argv[4], JSON.stringify({ bones: out, amp: who.amp, v: who.v, h: who.h, z: who.z }));
