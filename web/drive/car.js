// The look of a car: one merged mesh per material, bent by a small 3D grid of offsets, with a live map of scratches and layers of dust, mud and water.
import * as THREE from './vendor/three.module.min.js';
const V3 = THREE.Vector3, GX = 12, GY = 7, GZ = 26;
export const shared = { uNz: { value: null }, uLive: { value: null }, uLiveK: { value: 0 }, uTime: { value: 0 }, uFlash: { value: 0 } };
{ const c = new THREE.WebGLCubeRenderTarget(1); shared.uLive.value = c.texture; }

const VERT_HEAD = `
uniform highp sampler3D uDent; uniform vec3 uDLo, uDInv; uniform float uDentK; varying vec3 vCar, vCarN; varying float vCr;
float hs(vec3 p){p=fract(p*.3183+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float ns(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(hs(i),hs(i+vec3(1,0,0)),f.x),mix(hs(i+vec3(0,1,0)),hs(i+vec3(1,1,0)),f.x),f.y),mix(mix(hs(i+vec3(0,0,1)),hs(i+vec3(1,0,1)),f.x),mix(hs(i+vec3(0,1,1)),hs(i+vec3(1,1,1)),f.x),f.y),f.z);}
vec3 bend(vec3 p){vec3 d=texture(uDent,(p-uDLo)*uDInv).xyz;float m=length(d);if(m<.002)return vec3(0);return d*(.55+.9*ns(p*6.5))+(vec3(ns(p*11.+3.),ns(p*11.+9.),ns(p*11.+17.))-.5)*min(m,.18)*.55;}`;
const VERT_NORMAL = `
vec3 objectNormal=normal;vec3 dOff=vec3(0);vCr=0.;vCar=position;
if(uDentK>.5){dOff=bend(position);vCr=length(dOff);if(vCr>.002){vec3 t=normalize(abs(normal.y)<.9?cross(normal,vec3(0,1,0)):cross(normal,vec3(1,0,0))),b=cross(normal,t);vec3 q=cross(t*.05+bend(position+t*.05)-dOff,b*.05+bend(position+b*.05)-dOff);objectNormal=normalize(q);if(dot(objectNormal,normal)<0.)objectNormal=-objectNormal;}}
vCarN=normal;`;
const FRAG_HEAD = `
uniform sampler2D uNz,uScr;uniform highp samplerCube uLive;uniform float uLiveK,uTime,uDust,uMud,uWet,uKind,uHurt;uniform vec3 uDustC;varying vec3 vCar,vCarN;varying float vCr;
float gDust,gWet,gScr,gCC,gRough;
vec3 tri(vec3 p,vec3 n,float s){vec3 w=abs(n);w/=w.x+w.y+w.z+1e-4;return texture(uNz,p.zy*s).rgb*w.x+texture(uNz,p.xz*s).rgb*w.y+texture(uNz,p.xy*s).rgb*w.z;}
void grime(){vec3 n=normalize(vCarN);vec3 a=tri(vCar,n,.42),b=tri(vCar,n,2.3);float low=smoothstep(1.02,.22,vCar.y),rear=smoothstep(.3,2.4,vCar.z)*abs(n.z);
  if(uKind>3.5){low=.75;rear=0.;} // wheels
  float k=clamp(low*1.05+.42*max(n.y,0.)+rear*.7+.14,0.,1.);gDust=clamp(uDust*k*(.35+1.35*smoothstep(.25,.72,a.r*.7+b.g*.3+uDust*.25)),0.,.96);
  float sp=smoothstep(.62-.32*uMud*low,.72-.32*uMud*low,a.g*.55+b.r*.45);float mud=uMud*smoothstep(.0,.35,low)*sp;gDust=max(gDust,mud*.98);
  gWet=clamp(uWet*(.55+.6*b.b)*(1.2-.5*max(-n.y,0.)),0.,1.);}
`;
const LIVE = THREE.ShaderChunk.envmap_physical_pars_fragment.replace('vec4 envMapColor = textureCubeUV( envMap, envMapRotation * reflectVec, roughness );',
  'vec4 envMapColor = textureCubeUV( envMap, envMapRotation * reflectVec, roughness );if(uLiveK>0.){vec3 lv=textureLod(uLive,vec3(-reflectVec.x,reflectVec.yz),sqrt(roughness)*5.5).rgb;envMapColor.rgb=mix(envMapColor.rgb,lv,uLiveK);}');
// kind 0 paint, 1 trim, 2 glass and lenses, 3 lamps, 4 wheels, 5 plate
function dress(m, U, kind) {
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, shared, U, { uKind: { value: kind } }); if (kind === 4) s.uniforms.uDentK = { value: 0 };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>' + VERT_HEAD + (kind === 2 ? '\nattribute float aPane;varying float vPane;' : '')).replace('#include <beginnormal_vertex>', VERT_NORMAL).replace('#include <begin_vertex>', 'vec3 transformed=position+dOff;' + (kind === 2 ? 'vPane=aPane;' : ''));
    let f = s.fragmentShader.replace('#include <common>', '#include <common>' + FRAG_HEAD + (kind === 2 ? '\nvarying float vPane;uniform float uPane[16];uniform vec3 uPaneAt[16];' : '')).replace('#include <envmap_physical_pars_fragment>', LIVE);
    f = f.replace('#include <color_fragment>', `#include <color_fragment>
      grime();gScr=0.;gCC=1.;gRough=0.;` + (kind === 0 ? `
      vec2 sc=texture(uScr,vMapUv0).rg;gScr=sc.r;float fl=texture(uNz,vCar.zy*9.+vCar.xy*7.).g-.5;diffuseColor.rgb*=1.+fl*.10;
      float rub=sc.g;diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*.35+vec3(.02),rub*.55);
      float pr=smoothstep(.18,.34,gScr),me=smoothstep(.52,.7,gScr);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.30,.30,.29),pr);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.40,.40,.41),me);
      gCC=(1.-pr)*(1.-.5*rub);float cr=smoothstep(.02,.16,vCr);float fold=texture(uNz,vCar.zy*1.7+vCar.xz*1.1).r;float flake=cr*smoothstep(.60,.72,fold);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.30,.30,.29),flake*.85);gCC*=1.-flake;gScr=max(gScr,flake*.4);` : kind === 1 ? 'diffuseColor.rgb*=1.-.45*smoothstep(.03,.2,vCr);' : '') + (kind === 2 ? `
      int pi_=int(vPane+.5);float st=uPane[pi_];if(st>1.5)discard;float crk=0.;if(st>.5){vec3 dv=vCar-uPaneAt[pi_];float r=length(dv);vec2 q=abs(vCarN.x)>.7?dv.zy:dv.xy;float an=atan(q.y,q.x),nq=texture(uNz,q*.9).r;float ray=abs(fract(an*2.9+nq*.8)-.5)*2.;float ring_=abs(fract(r*7.5/(1.+r*2.)+nq*1.4)-.5)*2.;float px=fwidth(r)*2.5;crk=max(smoothstep(.09+px/(r+.05),.0,ray*r*1.2+.0),smoothstep(.10+px*4.,.0,ring_)*.8)*(.4+.6*step(.35,nq));crk=max(crk,smoothstep(.09,.0,r));}
      diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.75,.8,.8),crk*.8);diffuseColor.a=mix(diffuseColor.a,.92,crk*.8);` : '') + `
      vec3 dc=uDustC*(.75+.5*texture(uNz,vCar.zy*3.+vCar.xx).b);dc*=1.-.45*gWet;diffuseColor.rgb=mix(diffuseColor.rgb,dc,gDust);` + (kind === 2 ? 'diffuseColor.a=mix(diffuseColor.a,1.,gDust*.85);' : '') + (kind === 5 || kind === 4 || kind === 1 ? '' : '') )
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor=mix(roughnessFactor,.92,gDust);roughnessFactor=mix(roughnessFactor,.16,gWet*.75);' + (kind === 0 ? 'roughnessFactor=mix(roughnessFactor,mix(.7,.36,smoothstep(.52,.7,gScr)),smoothstep(.18,.34,gScr)*(1.-gDust));' : ''))
      .replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\nmetalnessFactor*=1.-gDust;' + (kind === 0 ? 'metalnessFactor=mix(metalnessFactor,smoothstep(.52,.7,gScr)*.9,smoothstep(.18,.34,gScr)*(1.-gDust));' : ''))
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + (kind < 2 || kind === 5 ? `
      {float cr=smoothstep(.015,.12,vCr);float hB=gScr*-.0035;if(cr>0.)hB+=cr*.022*(texture(uNz,vCar.zy*1.7+vCar.xz*1.1).r+.5*texture(uNz,vCar.zy*4.1+vCar.xy*3.3).g);
      vec3 sx=dFdx(-vViewPosition),sy=dFdy(-vViewPosition);vec3 r1=cross(sy,normal),r2=cross(normal,sx);float dt=dot(sx,r1)*faceDirection;vec3 gr=sign(dt)*(dFdx(hB)*r1+dFdy(hB)*r2);normal=normalize(abs(dt)*normal-clamp(gr,-abs(dt)*1.4,abs(dt)*1.4));}` : ''));
    if (kind === 0) f = f.replace('#include <clearcoat_normal_fragment_maps>', `{vec3 pn=tri(vCar,normalize(vCarN),5.2)-.5;clearcoatNormal=normalize(mix(nonPerturbedNormal,normal,smoothstep(.01,.08,vCr))+pn*.010);}`).replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\nmaterial.clearcoat*=gCC*(1.-gDust);material.clearcoatRoughness=mix(material.clearcoatRoughness,.35,clamp(gDust*2.+smoothstep(.02,.2,vCr)*.3,0.,1.));').replace('uniform sampler2D uNz,uScr;', 'uniform sampler2D uNz,uScr;varying vec2 vMapUv0;');
    if (kind === 0) s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vMapUv0;').replace('vec3 transformed=position+dOff;', 'vec3 transformed=position+dOff;vMapUv0=uv;');
    if (kind === 2) f = f.replace('#include <opaque_fragment>', `vec3 sSp=totalSpecular;float sA=clamp(max(sSp.r,max(sSp.g,sSp.b)),0.,1.);float A=diffuseColor.a+(1.-diffuseColor.a)*sA;outgoingLight=(totalDiffuse*diffuseColor.a+sSp+totalEmissiveRadiance)/max(A,.001);diffuseColor.a=A;
#include <opaque_fragment>`);
    s.fragmentShader = f;
  };
  m.customProgramCacheKey = () => 'car' + kind + (m.clearcoat ? 'c' : ''); return m;
}
function depthMat(U) { const m = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide }); m.onBeforeCompile = (s) => { Object.assign(s.uniforms, U); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>' + VERT_HEAD).replace('#include <begin_vertex>', 'vCr=0.;vCar=position;vCarN=normal;vec3 transformed=position+(uDentK>.5?bend(position):vec3(0));'); }; return m; }

const STAMP_V = 'varying vec3 vP,vN;void main(){vP=position;vN=normal;gl_Position=vec4(uv*2.-1.,0.,1.);}';
const STAMP_F = `varying vec3 vP,vN;uniform vec3 uA[8],uB[8],uD[8];uniform vec4 uK[8];uniform int uN;uniform sampler2D uNz;void main(){vec2 o=vec2(0);for(int i=0;i<8;i++){if(i>=uN)break;vec3 a=uA[i],b=uB[i],ab=b-a;float t=clamp(dot(vP-a,ab)/max(dot(ab,ab),1e-6),0.,1.);vec3 q=vP-a-ab*t;float d=length(q);float R=uK[i].x;if(d>R)continue;if(dot(vN,uD[i])>.25)continue;
 vec3 dir=length(ab)>.004?normalize(ab):normalize(vec3(.1,.05,1.));vec3 s=normalize(cross(dir,uD[i]));float c=dot(vP,s),l=dot(vP,dir);float f=1.-smoothstep(R*.35,R,d);
 float line=texture(uNz,vec2(c*7.+uK[i].w,l*.07+uK[i].w*3.)).g*.60+texture(uNz,vec2(c*13.+uK[i].w,l*.16)).g*.40;float hit=smoothstep(1.10-uK[i].y*.55,1.19-uK[i].y*.55,line+f*.40);
 float chip=smoothstep(.80,.85,texture(uNz,vP.zy*2.7+vP.xy*3.1).g+f*.10+uK[i].z*.18-.2)*uK[i].z;o.r=max(o.r,max(hit*(.45+.55*uK[i].y)*f,chip*f*.8));o.g=max(o.g,f*f*(.25+.5*uK[i].y));}if(o.r+o.g<.004)discard;gl_FragColor=vec4(o,0.,1.);}`;

// ---- parts: { part: { material: { pos, nrm, uv, col, idx } } }, all in car space; wheels and hubs around their own middle
export function partsFromGLB(gltf) {
  gltf.scene.updateMatrixWorld(true); const root = gltf.scene.children[0].userData.kind ? gltf.scene.children[0] : gltf.scene.getObjectByName('pickup') || gltf.scene.getObjectByName('sedan') || gltf.scene.children[0], parts = {}, at = {}, tex = {};
  root.traverse((o) => {
    if (!o.isMesh) return; const holder = o.parent !== root && o.parent.isGroup ? o.parent : o, name = (o.name.match(/^(.*?)(_\d+)?$/)[1]), nm = holder !== o ? holder.name : name; const p = new V3().setFromMatrixPosition(o.matrixWorld), turning = /^(wheel|hub)_/.test(nm), g = o.geometry, pos = new Float32Array(g.attributes.position.array); at[nm] = p; if (!turning) for (let i = 0; i < pos.length; i += 3) { pos[i] += p.x; pos[i + 1] += p.y; pos[i + 2] += p.z; }
    const c = g.attributes.color; let col = null; if (c) { col = new Float32Array(c.count * 3); for (let i = 0; i < c.count; i++) { col[i * 3] = c.getX(i); col[i * 3 + 1] = c.getY(i); col[i * 3 + 2] = c.getZ(i); } }
    (parts[nm] ||= {})[o.material.name] = { pos, nrm: g.attributes.normal.array, uv: g.attributes.uv?.array, col, idx: g.index.array };
    const m = o.material; if (m.name === 'paint') tex.shade = m.aoMap; if (m.name === 'plate') tex.plate = m.map; if (m.name === 'tyre') { tex.tyre = m.map; tex.tyreN = m.normalMap; } if (m.name === 'trim') tex.chart = m.roughnessMap;
  });
  const e = root.userData, wheels = {}; for (const w of ['lf', 'rf', 'lr', 'rr']) wheels[w] = { x: at['wheel_' + w].x, y: at['wheel_' + w].y, z: at['wheel_' + w].z };
  const cab = e.kind === 'pickup' ? [-.62, .62, e.hi[1] - .03, .99, .58] : [-.62, 1.15, e.hi[1] - .03, .98, .56];
  wind(parts); return { parts, at, tex, meta: { ...e, shape: { kind: e.kind, wheels, radius: e.radius, lo: e.lo, hi: e.hi, cabin: cab } } };
}
// every triangle must be wound the way its normals point, or two-sided shading lights it from the wrong side
export function wind(parts) { for (const p of Object.values(parts)) for (const g of Object.values(p)) { const { pos: P, nrm: N, idx: I } = g; for (let t = 0; t < I.length; t += 3) { const a = I[t] * 3, b = I[t + 1] * 3, c = I[t + 2] * 3, ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2]; if ((uy * vz - uz * vy) * (N[a] + N[b] + N[c]) + (uz * vx - ux * vz) * (N[a + 1] + N[b + 1] + N[c + 1]) + (ux * vy - uy * vx) * (N[a + 2] + N[b + 2] + N[c + 2]) < 0) { const k = I[t + 1]; I[t + 1] = I[t + 2]; I[t + 2] = k; } } } return parts; }
const PANE = (n) => /^glass_/.test(n);
export class CarView {
  constructor(renderer, data, o = {}) {
    this.R = renderer; this.d = data; this.meta = data.meta; const { shape } = data.meta, paint = new THREE.Color(...(o.paint || data.meta.paint)); this.group = new THREE.Group(); this.o = o;
    const lo = new V3(...shape.lo).addScalar(-.15), hi = new V3(...shape.hi).addScalar(.15), sz = hi.clone().sub(lo); this.lo = lo; this.sz = sz; this.off = new Float32Array(GX * GY * GZ * 4); this.half = new Uint16Array(GX * GY * GZ * 4);
    const T = this.dentT = new THREE.Data3DTexture(this.half, GX, GY, GZ); T.format = THREE.RGBAFormat; T.type = THREE.HalfFloatType; T.minFilter = T.magFilter = THREE.LinearFilter; T.needsUpdate = true;
    const S = o.mask || 1024; this.scr = new THREE.WebGLRenderTarget(S, S, { depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter }); this.scr.texture.anisotropy = 4; this.clearScr = true;
    this.panes = []; const U = this.U = { uDent: { value: T }, uDLo: { value: new V3(lo.x - sz.x / (GX - 1) * .5, lo.y - sz.y / (GY - 1) * .5, lo.z - sz.z / (GZ - 1) * .5) }, uDInv: { value: new V3((GX - 1) / GX / sz.x, (GY - 1) / GY / sz.y, (GZ - 1) / GZ / sz.z) }, uDentK: { value: 0 }, uScr: { value: this.scr.texture }, uDust: { value: 0 }, uMud: { value: 0 }, uWet: { value: 0 }, uHurt: { value: 0 }, uDustC: { value: new THREE.Color(.36, .285, .20) }, uPane: { value: new Array(16).fill(0) }, uPaneAt: { value: Array.from({ length: 16 }, () => new V3()) } };
    const tex = data.tex, std = (p) => new THREE.MeshStandardMaterial({ side: THREE.DoubleSide, ...p }), lamp = (c, e) => std({ color: c, roughness: .22, emissive: e, emissiveIntensity: 0, vertexColors: true });
    const M = this.mats = {
      paint: dress(new THREE.MeshPhysicalMaterial({ color: paint, metalness: o.metal ?? (shape.kind === 'pickup' ? .28 : .72), roughness: shape.kind === 'pickup' ? .36 : .3, clearcoat: 1, clearcoatRoughness: .035, aoMap: tex.shade || null, side: THREE.DoubleSide }), U, 0),
      trim: dress(std({ vertexColors: true, roughness: 1, metalness: 1, roughnessMap: tex.chart, metalnessMap: tex.chart }), U, 1),
      glass: dress(std({ color: 0x0b1210, roughness: .03, metalness: 0, transparent: true, opacity: o.tint ?? .34, depthWrite: false }), U, 2), lens_clear: dress(std({ color: 0xcdd6dd, roughness: .04, transparent: true, opacity: .14, depthWrite: false }), U, 2), lens_red: dress(std({ color: 0x8a0806, roughness: .06, transparent: true, opacity: .84, depthWrite: false }), U, 2), lens_amber: dress(std({ color: 0xe08008, roughness: .06, transparent: true, opacity: .8, depthWrite: false }), U, 2),
      lamp_tail: dress(lamp(0x5a0a08, 0xff1a08), U, 3), lamp_brake: dress(lamp(0x5a0a08, 0xff1a08), U, 3), lamp_turn: dress(lamp(0x9a5a08, 0xff8a10), U, 3), lamp_head: dress(lamp(0xc8ccd0, 0xfff2dc), U, 3), lamp_rev: dress(lamp(0xb8bcc0, 0xffffff), U, 3), lamp_plate: dress(lamp(0xb0b0b0, 0xfff0d0), U, 3),
      plate: dress(std({ map: tex.plate || null, color: tex.plate ? 0xffffff : 0xd8d4c4, roughness: .42 }), U, 5) };
    this.wheelMats = { trim: dress(std({ vertexColors: true, roughness: 1, metalness: 1, roughnessMap: tex.chart, metalnessMap: tex.chart }), U, 4), tyre: dress(std({ map: tex.tyre || null, normalMap: tex.tyreN || null, normalScale: new THREE.Vector2(1, 1), color: tex.tyre ? 0xffffff : 0x1b1a1a, roughness: .9 }), U, 4) }; this.depth = depthMat(U);
    this.build();
  }
  build() {
    const { parts, at } = this.d, per = {}, names = Object.keys(parts).filter((n) => !/^(wheel|hub|steer)/.test(n)).sort((a, b) => (a === 'body' ? -1 : b === 'body' ? 1 : a < b ? -1 : 1)); this.ranges = {}; this.names = names; this.geo = {}; this.main = {}; this.loose = {}; this.box = {};
    for (const n of names) { const pi = PANE(n) ? this.panes.push(n) - 1 : 15; const b = this.box[n] = new THREE.Box3(); for (const [m, g] of Object.entries(parts[n])) { (per[m] ||= []).push([n, g, pi]); const v = new V3(); for (let i = 0; i < g.pos.length; i += 9) b.expandByPoint(v.fromArray(g.pos, i)); } }
    for (const [m, list] of Object.entries(per)) {
      const nv = list.reduce((a, [, g]) => a + g.pos.length / 3, 0), ni = list.reduce((a, [, g]) => a + g.idx.length, 0), P = new Float32Array(nv * 3), N = new Float32Array(nv * 3), T = list[0][1].uv ? new Float32Array(nv * 2) : null, C = list[0][1].col ? new Float32Array(nv * 3) : null, X = /glass|lens/.test(m) ? new Float32Array(nv) : null, I = new Uint32Array(ni); let v = 0, i = 0; this.ranges[m] = {};
      for (const [n, g, pi] of list) { P.set(g.pos, v * 3); N.set(g.nrm, v * 3); if (T && g.uv) T.set(g.uv, v * 2); if (C && g.col) C.set(g.col, v * 3); if (X) X.fill(pi, v, v + g.pos.length / 3); this.ranges[m][n] = [i, g.idx.length]; for (let k = 0; k < g.idx.length; k++) I[i + k] = g.idx[k] + v; v += g.pos.length / 3; i += g.idx.length; }
      const G = this.geo[m] = new THREE.BufferGeometry(); G.setAttribute('position', new THREE.BufferAttribute(P, 3)); G.setAttribute('normal', new THREE.BufferAttribute(N, 3)); if (T) G.setAttribute('uv', new THREE.BufferAttribute(T, 2)); if (C) G.setAttribute('color', new THREE.BufferAttribute(C, 3)); if (X) G.setAttribute('aPane', new THREE.BufferAttribute(X, 1)); G.setIndex(new THREE.BufferAttribute(I, 1));
      const k = this.mats[m] || this.mats.trim, me = this.main[m] = new THREE.Mesh(G, [k]); me.frustumCulled = false; me.castShadow = !k.transparent && !/lamp|plate/.test(m); me.receiveShadow = !k.transparent; me.customDepthMaterial = this.depth; me.renderOrder = k.transparent ? 5 : 0; this.group.add(me);
    }
    this.regroup();
    this.stampMat = new THREE.ShaderMaterial({ vertexShader: STAMP_V, fragmentShader: STAMP_F, depthTest: false, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendEquation: THREE.MaxEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, uniforms: { uNz: shared.uNz, uN: { value: 0 }, uA: { value: Array.from({ length: 8 }, () => new V3()) }, uB: { value: Array.from({ length: 8 }, () => new V3()) }, uD: { value: Array.from({ length: 8 }, () => new V3()) }, uK: { value: Array.from({ length: 8 }, () => new THREE.Vector4()) } } });
    this.stampScene = new THREE.Scene(); const sm = new THREE.Mesh(this.geo.paint, this.stampMat); sm.frustumCulled = false; this.stampG = this.geo.paint.clone(); this.stampG.clearGroups(); sm.geometry = this.stampG; this.stampScene.add(sm); this.stampCam = new THREE.Camera(); this.queue = [];
    // wheels, brake callipers that steer but do not spin, and the steering wheel
    this.wheels = {}; this.hubs = {}; const mesh = (g, m) => { const G = new THREE.BufferGeometry(); G.setAttribute('position', new THREE.BufferAttribute(g.pos, 3)); G.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(g.nrm), 3)); if (g.uv) G.setAttribute('uv', new THREE.BufferAttribute(g.uv, 2)); if (g.col) G.setAttribute('color', new THREE.BufferAttribute(g.col, 3)); G.setIndex(new THREE.BufferAttribute(g.idx, 1)); const o = new THREE.Mesh(G, m); o.castShadow = o.receiveShadow = true; return o; };
    for (const w of ['lf', 'rf', 'lr', 'rr']) { const g = this.wheels[w] = new THREE.Group(); g.rotation.order = 'YZX'; for (const [m, q] of Object.entries(parts['wheel_' + w])) { const o = mesh(q, this.wheelMats[m] || this.wheelMats.trim); o.userData.m = m; g.add(o); } this.group.add(g); if (parts['hub_' + w]) { const h = this.hubs[w] = new THREE.Group(); for (const [m, q] of Object.entries(parts['hub_' + w])) h.add(mesh(q, this.wheelMats[m] || this.wheelMats.trim)); this.group.add(h); } }
    if (parts.steer) { const s = at.steer, g = this.steer = new THREE.Group(), tilt = new THREE.Group(); for (const [, q] of Object.entries(parts.steer)) { const p = new Float32Array(q.pos); for (let i = 0; i < p.length; i += 3) { p[i] -= s.x; p[i + 1] -= s.y; p[i + 2] -= s.z; } g.add(mesh({ ...q, pos: p }, this.wheelMats.trim)); } tilt.position.copy(s); // the column's lean, from the ring's own plane
      const p = Object.values(parts.steer)[0].pos; let n = new V3(); { const c = new V3(), a = []; for (let i = 0; i < p.length; i += 3) { const v = new V3(p[i] - s.x, p[i + 1] - s.y, p[i + 2] - s.z); if (v.length() > .15) a.push(v); } for (let i = 0; i < a.length; i += 7) for (let j = 3; j < a.length; j += 61) { c.crossVectors(a[i], a[j]); if (c.z < 0) c.negate(); n.add(c); } n.normalize(); } this.steerAxis = n.lengthSq() ? n : new V3(0, .4, .9).normalize(); tilt.add(g); this.group.add(tilt); }
  }
  regroup() { // what is still fixed to the car is drawn in as few pieces as possible
    for (const [m, r] of Object.entries(this.ranges)) { const G = this.geo[m]; G.clearGroups(); let s = -1, n = 0; for (const p of this.names) { const q = r[p]; if (!q) continue; if (this.loose[p]) { if (n) G.addGroup(s, n, 0); s = -1; n = 0; } else if (s < 0) { s = q[0]; n = q[1]; } else if (s + n === q[0]) n += q[1]; else { G.addGroup(s, n, 0); s = q[0]; n = q[1]; } } if (n) G.addGroup(s, n, 0); this.main[m].visible = G.groups.length > 0; }
  }
  // take a part (and what hangs on it) out of the big mesh; the returned group turns about the part's hinge
  release(names, pivot) { const g = new THREE.Group(), inner = new THREE.Group(); g.position.copy(pivot); inner.position.copy(pivot).negate(); g.add(inner); for (const n of names) { this.loose[n] = g; for (const [m, r] of Object.entries(this.ranges)) if (r[n]) { const G = new THREE.BufferGeometry(); for (const [k, a] of Object.entries(this.geo[m].attributes)) G.setAttribute(k, a); G.setIndex(this.geo[m].index); G.setDrawRange(...r[n]); const o = new THREE.Mesh(G, this.mats[m] || this.mats.trim); o.frustumCulled = false; o.castShadow = this.main[m].castShadow; o.receiveShadow = true; o.customDepthMaterial = this.depth; o.renderOrder = this.main[m].renderOrder; inner.add(o); } } this.regroup(); this.group.add(g); return g; }
  // push the metal in at p (car space) along n; amount in metres
  dent(p, n, amount, radius) {
    const { off, lo, sz } = this, r = radius, c = [(p.x - lo.x) / sz.x * (GX - 1), (p.y - lo.y) / sz.y * (GY - 1), (p.z - lo.z) / sz.z * (GZ - 1)], e = [r / sz.x * (GX - 1), r / sz.y * (GY - 1), r / sz.z * (GZ - 1)], R = (v, m) => Math.max(0, Math.min(m - 1, v)); let done = 0;
    for (let k = R(Math.floor(c[2] - e[2]), GZ); k <= R(Math.ceil(c[2] + e[2]), GZ); k++) for (let j = R(Math.floor(c[1] - e[1]), GY); j <= R(Math.ceil(c[1] + e[1]), GY); j++) for (let i = R(Math.floor(c[0] - e[0]), GX); i <= R(Math.ceil(c[0] + e[0]), GX); i++) {
      const x = lo.x + i / (GX - 1) * sz.x - p.x, y = lo.y + j / (GY - 1) * sz.y - p.y, z = lo.z + k / (GZ - 1) * sz.z - p.z, d = Math.hypot(x, y, z) / r; if (d >= 1) continue; const q = (k * GY * GX + j * GX + i) * 4, f = (1 - d * d) * (1 - d * d) * amount;
      const wz = lo.z + k / (GZ - 1) * sz.z, wy = lo.y + j / (GY - 1) * sz.y, cage = Math.abs(wz) < .95 ? .40 : 1, max = (Math.abs(wz) > 1.5 ? .46 : .24) * (wy > 1.1 ? .75 : 1) * (Math.abs(wz) < .7 ? .8 : 1);
      off[q] += n.x * f * cage; off[q + 1] += (n.y * f - Math.abs(f) * .10 * (wy > .7 ? 1 : 0)) * cage; off[q + 2] += n.z * f * cage; const l = Math.hypot(off[q], off[q + 1], off[q + 2]); if (l > max) { const s = max / l; off[q] *= s; off[q + 1] *= s; off[q + 2] *= s; } done = Math.max(done, l); }
    this.dirty = true; this.U.uDentK.value = 1; return done;
  }
  bendAt(p) { const { lo, sz, off } = this, f = (v, l, s, n) => Math.max(0, Math.min(n - 1, Math.round((v - l) / s * (n - 1)))), q = (f(p[2], lo.z, sz.z, GZ) * GY * GX + f(p[1], lo.y, sz.y, GY) * GX + f(p[0], lo.x, sz.x, GX)) * 4; return [p[0] + off[q], p[1] + off[q + 1], p[2] + off[q + 2]]; }
  scratch(a, b, n, radius, deep, chip = 0) { this.queue.push([a.clone(), b.clone(), n.clone(), radius, deep, chip]); if (this.queue.length > 40) this.queue.shift(); }
  crack(name, at) { const i = this.panes.indexOf(name); if (i < 0) return 0; const u = this.U.uPane.value; if (u[i] > 1.5) return 0; u[i]++; if (u[i] === 1 && at) this.U.uPaneAt.value[i].copy(at); return u[i]; }
  flush() {     // send this frame's dents and scratches to the graphics chip
    if (this.dirty) { const h = THREE.DataUtils.toHalfFloat, { off, half } = this; for (let i = 0; i < off.length; i++) half[i] = h(off[i]); this.dentT.needsUpdate = true; this.dirty = false; }
    if (!this.queue.length && !this.clearScr) return; const r = this.R, old = r.getRenderTarget(), ac = r.autoClear, cc = r.getClearColor(new THREE.Color()), ca = r.getClearAlpha(); r.autoClear = false; r.setRenderTarget(this.scr); if (this.clearScr) { r.setClearColor(0, 1); r.clear(); this.clearScr = false; }
    while (this.queue.length) { const n = Math.min(8, this.queue.length), u = this.stampMat.uniforms; u.uN.value = n; for (let i = 0; i < n; i++) { const [a, b, d, R, deep, chip] = this.queue.shift(); u.uA.value[i].copy(a); u.uB.value[i].copy(b); u.uD.value[i].copy(d); u.uK.value[i].set(R, deep, chip, Math.random()); } r.render(this.stampScene, this.stampCam); }
    r.setRenderTarget(old); r.autoClear = ac; r.setClearColor(cc, ca);
  }
  repair() { this.off.fill(0); this.dirty = true; this.U.uDentK.value = 0; this.queue.length = 0; this.clearScr = true; this.U.uPane.value.fill(0); for (const g of new Set(Object.values(this.loose))) g.removeFromParent(); this.loose = {}; this.regroup(); for (const w of Object.values(this.wheels)) { w.visible = true; w.scale.set(1, 1, 1); } for (const k of ['uDust', 'uMud', 'uWet']) this.U[k].value = 0; }
}
