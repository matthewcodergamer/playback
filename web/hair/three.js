// The ponytail in a three.js scene. How to: README.md in this folder.
//
//   const hair = await addPonytail(renderer, { head: headBone, chest: chestBone, center, width, forward, light });
//   every frame:  renderer.render(scene, camera); hair.render(camera, dt);
import { createPonytail } from './ponytail.js';
import { createLook } from './look.js';
const list = (v) => (v && v.toArray ? v.toArray() : v), world = (o) => { o.updateWorldMatrix(true, false); return o.matrixWorld.elements; };
export async function addPonytail(renderer, { head, chest, center, width, forward, up, light, sky, ground, rim, look, ...options }) {
  const gl = renderer.getContext(), hair = await createPonytail(gl, options), film = look ? createLook(gl) : null; hair.bind({ head: world(head), chest: world(chest), center: list(center), width, forward: list(forward), up: list(up) }); renderer.resetState();
  // a DirectionalLight or SpotLight of the scene, or plain { direction, color }
  const lamp = () => { if (!light) return {}; if (!light.isLight) return light; const a = world(light), b = light.target ? world(light.target) : null, k = light.intensity; return { direction: [0, 1, 2].map((c) => (b ? b[12 + c] : 0) - a[12 + c]), color: [light.color.r * k, light.color.g * k, light.color.b * k] }; };
  return Object.assign(Object.create(hair), {
    render(camera, dt) { hair.follow(world(head), world(chest)); hair.update(dt); const drawn = hair.draw({ view: camera.matrixWorldInverse.elements, projection: camera.projectionMatrix.elements, width: renderer.domElement.width, height: renderer.domElement.height, light: { sky, ground, rim, ...lamp() } }); if (film) film.apply({ width: renderer.domElement.width, height: renderer.domElement.height, ...(look === true ? {} : look) }); renderer.resetState(); return drawn; },
  });
}
