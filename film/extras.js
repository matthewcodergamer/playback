// Shots that only the video needs; evaluated in the page. Each is a shot as in cinema.js, or { old: commit, path: (t) => view } for an earlier version of the page.
(() => {
  const mix = (a, b, t) => a + (b - a) * t, mix3 = (a, b, t) => a.map((v, i) => mix(v, b[i], t)), PI = Math.PI, clamp = (v, a, b) => Math.min(b, Math.max(a, v)), soft = (t) => t * t * (3 - 2 * t), ring = (c, r, a, y) => [c[0] + Math.sin(a) * r, y, c[2] + Math.cos(a) * r];
  const orbit = (u, t, c, s) => ({ c: mix3([-13, 9.5, 60], [30, 7.5, 57], u), at: mix3([22, -6, 14], [26, -6, 16], u), lens: .82, wide: 0 });
  // places close to her face while she stands at [20.4, 45] and looks a little into the sun: f towards the camera, q to the right, y up from between her eyes
  const near = (f, q, y) => [21.148 + .809 * f + .588 * q, 1.235 + y, 46.012 + .588 * f - .809 * q];
  return {
    // side by side with the pictures
    same_window: { len: 6, cam: (u) => ({ c: mix3([2.35, 1.25, 12.6], [2.15, 1.25, 12.3], u), at: [.62, .35, 0], lens: 1.02, focus: 8.4, wide: 0 }) },
    same_table: { len: 7, her: { from: [40.6, 31.2], face: 2.2 }, cam: (u) => ({ c: mix3([27.6, 5.6, 39.6], [28.4, 5.5, 39.4], u), at: [47.6, -4.4, 37.6], lens: .98, focus: 17, wide: .08 }) },
    // the room by itself: shapes, then everything, then without the sun
    clay: { len: 27, only: ['cell'], clay: true, cam: orbit }, room: { len: 27, only: ['cell', 'yard', 'sun', 'detail'], cam: orbit }, nosun: { len: 27, only: ['cell', 'detail'], cam: orbit },
    beams: { len: 6, only: ['cell', 'yard', 'sun', 'detail'], cam: (u) => ({ c: mix3([-9, 3.4, 34], [-4, 2.2, 31], u), at: mix3([1.5, -.5, 0], [2.5, -1, 0], u), lens: 1.1, focus: 26, wide: .4 }) },
    empty: { len: 7, only: ['cell', 'yard', 'sun', 'detail'], cam: (u) => ({ c: mix3([24, 4.5, 60], [23, 1.5, 47], u), at: [23, -5, 10], lens: .95, focus: 24, wide: .3 }) },
    // her
    suit: { len: 8, her: { from: [21, 42], face: PI }, dee: { from: [52, 57], face: 0 }, cam: (u, t, c, s) => ({ c: ring([21, 0, 42], 15, mix(.35, 3.6, s), -2.2), at: [21, -4.0, 42], lens: 1.12, focus: 14.6, wide: .24 }) },
    fold: { len: 4.6, her: { from: [-8.4, 30.2], to: [46, 30.2], pace: .3 }, cam: (u, t, c) => ({ c: [c.her.x + 2.8, -2.9, c.her.z + 8.4], at: [c.her.x + .1, -4.0, c.her.z], lens: 1.3, focus: 7.8, wide: .14 }) },
    pony: { len: 6.6, slow: 3.2, pre: .35, her: { from: [54, 57.4], to: [12, 57.4], pace: 1, gear: 1 }, cam: (u, t, c) => ({ c: [c.her.x + 8.6, 1.9, c.her.z - 4.6], at: [c.her.x + .6, -.4, c.her.z], lens: 1.5, focus: 8.6, wide: .15 }) },
    eye: { len: 5, her: { from: [20.4, 45], face: PI }, still: 1, cam: (u) => ({ c: mix3([20.5, 1.10, 49.8], [20.35, 1.10, 49.5], u), at: [20.02, 1.02, 46.2], lens: 2.9, focus: mix(3.62, 3.32, u), wide: .035 }) },
    skin: { len: 5, her: { from: [20.4, 45], face: PI }, still: 1, cam: (u) => ({ c: mix3([24.3, .9, 48.3], [23.9, 1.1, 48.6], u), at: [20.9, 1.0, 45.8], lens: 2.3, focus: mix(3.75, 3.6, u), wide: .045 }) },
    macro: { len: 4, her: { from: [20.4, 45], face: PI * .7 }, still: 1, cam: (u) => ({ c: near(3.3, .42, -.02), at: mix3(near(0, .34, .05), near(0, .22, .05), u), lens: mix(5.2, 7.0, u), focus: 3.3, wide: .02 }) },
    brow: { len: 4, her: { from: [20.4, 45], face: PI * .7 }, still: 1, cam: (u) => ({ c: mix3(near(3.7, 1.5, .25), near(3.7, 1.0, .2), u), at: near(0, .22, .1), lens: 2.7, focus: 3.7, wide: .035 }) },
    face: { len: 6, her: { from: [21, 44], face: PI * .72 }, cam: (u) => ({ c: mix3([29.2, 1.5, 49.2], [27.4, 1.4, 49.4], u), at: [21.4, .95, 44.6], lens: 1.75, focus: mix(8.0, 6.6, u), wide: .2 }) },
    // the others
    meet_yolanda: { len: 3.6, cam: (u) => ({ c: mix3([35.0, -.8, 45.4], [35.8, -1.0, 44.7], u), at: [45.6, -3.2, 36], lens: 1.42, focus: mix(13.4, 12.4, u), wide: .22 }) },
    meet_zoey: { len: 3.8, cam: (u) => ({ c: mix3([20.6, -2.9, 31.4], [20.9, -3.0, 30.2], u), at: [26.7, -4.0, 18.6], lens: 1.4, focus: mix(13.0, 11.9, u), wide: .24 }) },
    meet_dee: { len: 3.2, dee: { from: [22, 58], to: [8, 33], pace: .34 }, cam: (u, t, c) => ({ c: [c.dee.x - 6.5, -.4, c.dee.z - 9.5], at: [c.dee.x, -.9, c.dee.z], lens: 1.3, focus: 10.8, wide: .24 }) },
    meet_rosa: { len: 3.8, cam: (u) => ({ c: mix3([24.4, 7.2, 24], [25.4, 6.8, 23], u), at: [34.8, 2.6, 9], lens: 1.35, focus: mix(17, 15.6, u), wide: .3 }) },
    sweat: { len: 4, sweat: 1, her: { from: [20.4, 45], face: PI * .7 }, still: 1, cam: (u) => ({ c: mix3(near(3.1, -.9, .5), near(3.1, -.5, .45), u), at: mix3(near(0, -.05, .34), near(0, .05, .30), u), lens: mix(4.6, 5.2, u), focus: 3.2, wide: .03 }) },
    tap: { len: 5, water: 1, cam: (u) => ({ c: mix3([-3.4, -2.2, 53.6], [-4.0, -2.7, 54.6], u), at: [-7.3, -5.4, 60.4], lens: 1.35, focus: mix(8.4, 7.2, u), wide: .16 }) },
    // sounds, the edge of the map, plates for words
    step: { len: 3, her: { from: [-3, 44], to: [-3, 12], pace: .3 }, cam: (u, t, c) => ({ c: [c.her.x + 6.4, -14.9, c.her.z - 2.2], at: [c.her.x, -15.0, c.her.z - 1.0], lens: 1.2, focus: 6.2, wide: .16 }) },
    lock: { len: 6, guard: { from: [21.2, 69.5], face: 0 }, door: 2.8, cam: (u) => ({ c: mix3([22.8, -4.0, 55.4], [22.4, -3.8, 57.0], u), at: [24.6, -4.8, 64], lens: 1.5, focus: mix(9.6, 7.8, u), wide: .16 }) },
    beyond: { len: 7, her: { from: [118, 74.6], to: [168, 74.6], pace: .42 }, guard: { from: [113.5, 80], face: PI / 2 }, door: 1, gate: 1, cam: (u, t, c, s) => ({ c: mix3([150, 2, 75], [330, 46, 128], Math.pow(s, 1.7)), at: mix3([190, 0, 75], [110, -4, 62], soft(clamp(s * 1.5, 0, 1))), lens: 1, wide: 0 }) },
    outside: { len: 7, cam: (u, t, c, s) => ({ c: mix3([24, 2, 40], [150, 95, 190], Math.pow(s, 1.5)), at: mix3([24, -4, 20], [30, -6, 34], u), lens: 1, wide: 0 }) },
    plate: { len: 14, cam: (u, t, c, s) => ({ c: mix3([7.5, 3.0, 36], [5.4, 2.8, 30], s), at: [2.2, .2, 0], lens: 1.2, focus: 60, wide: .9 }) },
  };
})()
