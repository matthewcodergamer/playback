// Hair as real strands: 53 guides have weight and bump into things (hairsim.js), and the graphics chip hangs up to 15,200 hairs on them.
// This is the engine room. To put the hair on a character use ponytail.js, or three.js for a three.js scene.
// What it costs follows what is seen: fewer, wider hairs with fewer points when the head is small on screen or the phone is slow,
// nothing for hairs behind the head, shadows worked out along each hair instead of at every pixel, and a rest when nothing moves.
import { createSim } from './hairsim.js';
const { min, max, sqrt, floor, hypot } = Math, clamp = (v, a, b) => min(b, max(a, v));
const VERT = `layout(location=0)in uvec2 aG;layout(location=1)in vec2 aS;layout(location=2)in vec2 aWL;layout(location=3)in vec4 aC;
uniform highp usampler2D uPos;uniform highp isampler2D uTan;uniform highp sampler2D uGuide;uniform highp sampler3D uBody;uniform mat3 uHr,uBr;uniform vec3 uHo,uBo,uLo,uHi,uGl,uGh;uniform float uWide,uPx,uMin;uniform int uMany,uStep;
out vec3 vW,vT,vS;out float vU,vA,vO,vR;flat out vec4 vC;
vec3 rot(vec4 q,vec3 v){vec3 t=2.*cross(q.xyz,v);return v+q.w*t+cross(q.xyz,t);}
void bend(int g,float s,vec3 p,vec3 t,out vec3 P,out vec3 T){float x=clamp(s,0.,1.)*float(MG-1);int i=min(int(x),MG-2);float f=x-float(i);vec4 a=texelFetch(uGuide,ivec2(i*3,g),0),b=texelFetch(uGuide,ivec2(i*3+1,g),0),c=texelFetch(uGuide,ivec2(i*3+3,g),0),d=texelFetch(uGuide,ivec2(i*3+4,g),0);if(dot(b,d)<0.)d=-d;P=mix(rot(b,p)+a.xyz,rot(d,p)+c.xyz,f);T=rot(normalize(mix(b,d,f)),t);if(g>0){vec4 m=mix(texelFetch(uGuide,ivec2(i*3+2,g),0),texelFetch(uGuide,ivec2(i*3+5,g),0),f);P=m.xyz+(P-m.xyz)*m.w;vec3 ax=normalize(texelFetch(uGuide,ivec2(i*3+5,g),0).xyz-texelFetch(uGuide,ivec2(i*3+2,g),0).xyz);T=normalize(ax*dot(T,ax)+(T-ax*dot(T,ax))*m.w);}}
// hairs stay outside the shoulders and the neck even when their guide only just misses them
vec3 keep(vec3 p,mat3 r,vec3 o,float a,float b,float m){vec3 l=transpose(r)*(p-o),u=(l-uGl)/(uGh-uGl);if(any(lessThan(u,vec3(.01)))||any(greaterThan(u,vec3(.99))))return p;float k=smoothstep(a,b,l.y);if(k<=0.)return p;vec4 d=texture(uBody,u);float s=d.a*1.2-.4;return s<m?p+r*normalize(d.xyz*2.-1.)*(m-s)*k:p;}
float r3(float n){return fract(sin(n*12.9898)*43758.5453);}
void hair(){int j=min((gl_VertexID>>1)*uStep,NP-1),I=gl_InstanceID/uMany,K=gl_InstanceID%uMany;float side=float(gl_VertexID&1)*2.-1.;ivec2 e=ivec2((I&63)*NP+j,I>>6);uvec4 q=texelFetch(uPos,e,0);vec2 oc=vec2(texelFetch(uTan,e,0).xy)/127.;vec3 t=vec3(oc,1.-abs(oc.x)-abs(oc.y));if(t.z<0.)t.xy=(1.-abs(t.yx))*vec2(t.x>=0.?1.:-1.,t.y>=0.?1.:-1.);t=normalize(t);
vec3 p=mix(uLo,uHi,vec3(q.xyz)/65535.);float r=float(j)/float(NP-1),kid=1.;if(K>0){float n=float(I%7919)+float(K)*.37;vec3 o=vec3(r3(n),r3(n+1.7),r3(n+3.1))*2.-1.,o2=vec3(r3(n+5.3),r3(n+7.9),r3(n+9.7))*2.-1.;p+=mix(o,o2,smoothstep(.1,1.,r))*mix(.030,.011,smoothstep(.3,.9,r))+.007*sin(r*vec3(17.,13.,21.)+o*9.)*smoothstep(0.,.2,r);kid=r3(n+4.4);}if(aG.x==0u&&aWL.x>.999){vW=uHr*p+uHo;vT=uHr*t;}else{bend(int(aG.x),r*aS.x,p,t,vW,vT);if(aWL.x<.999){vec3 P1,T1;bend(int(aG.y),r*aS.y,p,t,P1,T1);vW=mix(P1,vW,aWL.x);vT=normalize(mix(T1,vT,aWL.x));}}if(j>1){vW=keep(vW,uHr,uHo,.0,.30,.02);vW=keep(vW,uBr,uBo,.30,.0,.03+.05*aC.z);}
vO=float(q.w)/65535.;vR=r;vC=aC;if(K>0)vC.z=kid;vU=side;}`;
const DRAW = `uniform highp sampler2D uZh,uZb;uniform vec3 uSx,uSy,uSl,uSo,uMid;uniform int uTaps;out vec2 vK;
// how much of the key light gets this far: less with every bit of hair it has crossed, none behind the head
vec2 lit(vec3 W,float rad,float turn){vec3 s=vec3(dot(W-uSo,uSx),dot(W-uSo,uSy),dot(W-uSo,uSl))/RANGE*.5+.5;float a=0.,b=0.;for(int i=0;i<uTaps;i++){float t=float(i)*2.39996+turn,q=sqrt((float(i)+.5)/float(uTaps))*rad;vec2 u=s.xy+vec2(cos(t),sin(t))*q;float z=texture(uZh,u).r,y=texture(uZb,u).r;a+=exp(-max(s.z-z-.0022,0.)*2.*RANGE*2.0);b+=step(s.z-.0075,y);}return vec2(a,b)/float(uTaps);}
void main(){
// a combed hair on the far side of the head cannot be seen: leave it out
if(aC.w<.003){int I=gl_InstanceID/uMany;vec3 m=mix(uLo,uHi,vec3(texelFetch(uPos,ivec2((I&63)*NP+NP/2,I>>6),0).xyz)/65535.),n=uHr*normalize(m-uMid),w=uHr*m+uHo;if(dot(n,normalize(uC-w))<-.42){gl_Position=vec4(2.,2.,2.,1.);vW=vT=vS=vec3(0.);vU=vA=vO=vR=0.;vC=vec4(0.);vK=vec2(0.);return;}}
hair();vK=lit(vW,.0040,r3(float(gl_InstanceID%4093))*6.283);vec3 v=vW-uC;float d=length(v);vS=normalize(cross(vT,v));float w=uWide*(.72+.5*vC.z)*(1.-.62*smoothstep(.55,1.,vR))*(vC.w<.003||vC.w>.007&&vC.w<.009?mix(.30,1.,smoothstep(0.,.10,vR)):1.);if(vC.w>.007)w*=vC.w>.011?1.25:.75;float m=uMin*d/uPx;vA=pow(min(1.,w/m),.5);vW+=vS*vU*max(w,m)*.5;gl_Position=proj(vW);}`;
const DEPTH = `uniform vec3 uSx,uSy,uSl,uSo;void main(){hair();vec3 s=normalize(cross(vT,uSl));vW+=s*vU*uWide*.7;vec3 q=vW-uSo;gl_Position=vec4(dot(q,uSx),dot(q,uSy),dot(q,uSl),RANGE)/RANGE;}`;
export const LIGHT = `uniform highp sampler2D uZh,uZb;uniform vec3 uSx,uSy,uSl,uSo,uKey,uSky,uGround,uRimL,uRim;
float r1(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
// how much of the key light gets this far: less with every bit of hair it has crossed, none behind the head
vec2 lit(vec3 W,float rad){vec3 s=vec3(dot(W-uSo,uSx),dot(W-uSo,uSy),dot(W-uSo,uSl))/RANGE*.5+.5;float a=0.,b=0.,t0=r1(gl_FragCoord.xy)*6.283;for(int i=0;i<9;i++){float t=float(i)*2.39996+t0,q=sqrt((float(i)+.5)/9.)*rad;vec2 u=s.xy+vec2(cos(t),sin(t))*q;float z=texture(uZh,u).r,y=texture(uZb,u).r;a+=exp(-max(s.z-z-.0022,0.)*2.*RANGE*2.0);b+=step(s.z-.0075,y);}return vec2(a,b)/9.;}
vec3 around(vec3 n){return mix(uGround,uSky,smoothstep(-.75,.85,n.y));}
vec3 tone(vec3 c){c=max(c,0.);c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14);return mix(c*12.92,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c));}
`;
const FRAG = LIGHT + `in vec2 vK;in vec3 vW,vT,vS;in float vU,vA,vO,vR;flat in vec4 vC;uniform vec3 uC,uDye,uMid;uniform mat3 uHr;uniform vec3 uHo;uniform float uMs,uRaw;out vec4 o;
float M(float b,float x){return exp(-.5*x*x/(b*b))/(2.5066*b);}float F(float c){return .046+.954*pow(1.-c,5.);}
// light on one hair: the shine off its outside, the light that goes through it, and the coloured shine off its inside
vec3 strand(vec3 T,vec3 V,vec3 L,vec3 C,float rough,float thru){float sl=dot(T,L),sv=dot(T,V),vl=dot(V,L),cd=cos(.5*abs(asin(clamp(sv,-1.,1.))-asin(clamp(sl,-1.,1.))));vec3 l=L-sl*T,v=V-sv*T;float cp=dot(l,v)*inversesqrt(dot(l,l)*dot(v,v)+1e-4),ch=sqrt(clamp(.5+.5*cp,0.,1.)),b=rough*rough,n=1.19/cd+.36*cd,s=.035;
vec3 c=vec3(M(b,sl+sv+2.*s)*.25*ch*F(sqrt(clamp(.5+.5*vl,0.,1.)))*2.*mix(1.,thru,clamp(-vl,0.,1.)));float a=1./n,h=ch*(1.+a*(.6-.8*cp)),f=F(cd*sqrt(clamp(1.-h*h,0.,1.)));c+=M(b*.5+.02,sl+sv-s)*exp(-3.65*cp-3.98)*(1.-f)*(1.-f)*pow(C,vec3(.5*sqrt(max(1.-h*h*a*a,0.))/cd))*thru;f=F(cd*.5);c+=M(b*2.,sl+sv-4.*s)*exp(17.*cp-16.78)*(1.-f)*(1.-f)*f*pow(C,vec3(.8/cd));return c;}
vec3 many(vec3 T,vec3 V,vec3 L,vec3 C,float sh){vec3 n=normalize(V-T*dot(V,T));float lum=dot(C,vec3(.3,.59,.11));return 1.35*pow(C,vec3(.72))*pow(C/max(lum,1e-3),vec3(1.-sh))*(clamp((dot(n,L)+1.)*.25,0.,1.)/3.1416);}
void main(){float e=1.-smoothstep(.55,1.,abs(vU)),al=vA*mix(1.,e,.55);float grown=vC.w<.003||vC.w>.007&&vC.w<.010?1.:0.;al*=mix(1.,smoothstep(0.,.09,vR)*.9+.1,grown);if(vR>.985&&vC.w>.003)al*=.6;if(uMs>.5){al+=(r1(gl_FragCoord.xy+floor(vC.zy*vec2(911.,577.)+vR*.0))-.5)*.96*step(al,.995);if(al<.04)discard;}else if(al<r1(gl_FragCoord.xy+vC.zy*71.))discard;
vec3 V=normalize(uC-vW),T=normalize(vT+vS*vU*.04+(vC.z-.5)*.035),N=normalize(uHr*vec3(1.)*0.+normalize(vW-(uHr*uMid+uHo))*.75+vS*vU*.5+V*.25);
// colour: no two hairs alike, locks lighter or darker, ends bleached a little by the sun, roots deeper
float v=(vC.x-.5)*.36+(vC.y-.5)*.34+(vC.z-.5)*.34;vec3 C=uDye*exp(v)*mix(1.,mix(.66,1.,smoothstep(.0,.3,vR)),grown)*mix(vec3(1.),vec3(1.42,1.32,1.18),(vC.w>.003&&vC.w<.005?smoothstep(.25,1.,vR):0.)*(.35+.65*vC.y));C=clamp(C,.002,.9);
float ao=vO,deep=mix(.16,1.,pow(ao,.8));float sh=vK.x*vK.y,rough=.37+.08*vC.z;
vec3 c=uKey*(strand(T,V,uSl*-1.,C,rough,sh)*sh*(.35+.65*ao)*.95+many(T,V,-uSl,C,sh)*sh*1.05);c+=uRim*(strand(T,V,uRimL,C,rough,ao*ao)*1.5*ao*ao+many(T,V,uRimL,C,ao)*ao*1.0);
// light from all round, and its shine: a soft band where the hair turns over
vec3 up=normalize(vec3(0.,1.,0.)+V*.6);float tb=dot(T,up),band=pow(max(1.-tb*tb,0.),22.);// a hair lying across the light catches more of it than one pointing along it: that is what draws every curl
vec3 sd=normalize(cross(vec3(0.,1.,0.),V)*.75+vec3(0.,.62,0.)+V*.25);float ta=dot(T,sd),turn=mix(.66,1.22,pow(max(1.-ta*ta,0.),1.4));c+=around(N)*C*1.35*deep*deep*turn+around(reflect(-V,N))*band*.055*ao*ao*(.4+1.2*vC.z);
o=vec4(uRaw>.5?c:tone(c),clamp(al,0.,1.));}`;

const fetched = async (f, as) => { const r = await fetch(new URL(f, import.meta.url)); if (!r.ok) throw new Error(`${f}: ${r.status}`); return r[as](); };
export async function loadHair({ gl, prog, CAM, get = fetched }) {
  const J = await get('hair.json', 'json'), raw = await get('hair.bin', 'arrayBuffer'), N = J.hairs, NP = J.points, NG = J.guides, MG = J.joints, O = J.off, RANGE = 3.4, defs = `#define NP ${NP}\n#define MG ${MG}\n`, R3 = `#define RANGE ${RANGE.toFixed(1)}\n`;
  const P = prog(defs + R3 + CAM + VERT + DRAW, R3 + FRAG, 'hair'), Z = prog(defs + R3 + VERT + DEPTH, 'void main(){}', 'hair depth');
  const tex = (tgt, fn, filt = gl.NEAREST) => { const t = gl.createTexture(); gl.bindTexture(tgt, t); fn(); for (const q of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(tgt, q, filt); for (const q of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T, gl.TEXTURE_WRAP_R]) gl.texParameteri(tgt, q, gl.CLAMP_TO_EDGE); return t; }, rows = Math.ceil(N / 64), W = 64 * NP;
  gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); const full = (A, off, per) => { const o = new A(W * rows * per); o.set(new A(raw, off, N * NP * per)); return o; };
  const tp = tex(gl.TEXTURE_2D, () => gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16UI, W, rows, 0, gl.RGBA_INTEGER, gl.UNSIGNED_SHORT, full(Uint16Array, O[0], 4))), tt = tex(gl.TEXTURE_2D, () => gl.texImage2D(gl.TEXTURE_2D, 0, gl.RG8I, W, rows, 0, gl.RG_INTEGER, gl.BYTE, full(Int8Array, O[1], 2)));
  const gd = new Float32Array(NG * MG * 12), tg = tex(gl.TEXTURE_2D, () => gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA32F, MG * 3, NG, 0, gl.RGBA, gl.FLOAT, gd));
  const g = J.grid, [nx, ny, nz] = g.n, D = new Int16Array(raw, O[4], nx * ny * nz), cell = g.n.map((n, i) => (g.hi[i] - g.lo[i]) / (n - 1)), at = (i, j, k) => D[(i * ny + j) * nz + k] * g.k;
  const solid = () => { const d = new Uint8Array(nx * ny * nz * 4); let o = 0; for (let k = 0; k < nz; k++) for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const x = (at(min(i + 1, nx - 1), j, k) - at(max(i - 1, 0), j, k)) / cell[0], y = (at(i, min(j + 1, ny - 1), k) - at(i, max(j - 1, 0), k)) / cell[1], z = (at(i, j, min(k + 1, nz - 1)) - at(i, j, max(k - 1, 0))) / cell[2], l = hypot(x, y, z) || 1; d[o++] = (x / l * .5 + .5) * 255; d[o++] = (y / l * .5 + .5) * 255; d[o++] = (z / l * .5 + .5) * 255; d[o++] = clamp((at(i, j, k) + .4) / 1.2, 0, 1) * 255; } gl.texImage3D(gl.TEXTURE_3D, 0, gl.RGBA8, nx, ny, nz, 0, gl.RGBA, gl.UNSIGNED_BYTE, d); }, tb = tex(gl.TEXTURE_3D, solid, gl.LINEAR);
  // other shoulders: capsules from a to b, ra and rb thick, run softly together; the head stays as it is
  const shoulders = (caps) => { let q = 0; for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) for (let k = 0; k < nz; k++, q++) { const y = g.lo[1] + j * cell[1]; if (y > .45) continue; const x = g.lo[0] + i * cell[0], z = g.lo[2] + k * cell[2]; let e = 1e3; for (const { a, b, ra, rb } of caps) { const u = b.map((v, c) => v - a[c]), t = clamp(((x - a[0]) * u[0] + (y - a[1]) * u[1] + (z - a[2]) * u[2]) / (u[0] * u[0] + u[1] * u[1] + u[2] * u[2] || 1), 0, 1), d = hypot(x - a[0] - u[0] * t, y - a[1] - u[1] * t, z - a[2] - u[2] * t) - ra - (rb - ra) * t, h = clamp(.5 + .5 * (d - e) / .35, 0, 1); e = d + (e - d) * h - .35 * h * (1 - h); } const m = clamp((.45 - y) / .3, 0, 1), was = D[q] * g.k; D[q] = clamp((was + (e - was) * m) / g.k, -32767, 32767); } gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.bindTexture(gl.TEXTURE_3D, tb); solid(); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); settle(); };
  const vao = gl.createVertexArray(), vb = gl.createBuffer(); gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, new Uint8Array(raw, O[2], N * 24), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribIPointer(0, 2, gl.UNSIGNED_SHORT, 24, 0); for (const [l, c, t, n, o] of [[1, 2, gl.FLOAT, false, 4], [2, 2, gl.FLOAT, false, 12], [3, 4, gl.UNSIGNED_BYTE, true, 20]]) { gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, c, t, n, 24, o); } gl.bindVertexArray(null);
  const depth = (s) => { const t = tex(gl.TEXTURE_2D, () => gl.texImage2D(gl.TEXTURE_2D, 0, gl.DEPTH_COMPONENT24, s, s, 0, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT, null)), f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, t, 0); gl.drawBuffers([gl.NONE]); gl.readBuffer(gl.NONE); gl.bindFramebuffer(gl.FRAMEBUFFER, null); return { t, f, s }; }, fine = depth(1024), coarse = depth(512), zb = depth(512); let zh = fine; gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4);

  // ---------------------------------------------------------------- movement: hairsim.js; here its joints only go to the graphics chip
  const sim = createSim(J, raw), { p, Qt, G0, H, B, coil } = sim, S = Object.assign(sim.S, { auto: true, fps: 60, many: 2, share: 1, dye: [.052, .031, .020] });
  // how much is drawn: `size` from how big the head is on screen, `ease` from how the device keeps up
  const now = { size: 1, ease: 1, step: 1, many: 2, share: 1, taps: 5, ms: 0 }; let last = 0, sum = 0, cnt = 0, cap = 1, capAt = 0, before = 0, vain = 0, dirty = true, odd = 0, lit_ = '';
  function pace() {
    const t = performance.now(), ms = t - last; last = t; if (!(ms > 0 && ms < 250)) return; sum += ms; if (++cnt < 40) return; const m = now.ms = sum / cnt, want = 1000 / S.fps; sum = cnt = 0; if (t - capAt > 20000) cap = 1;
    if (m > want * 1.25 && now.ease > .25) { if (before && m > before * .94) { if (++vain > 1) { now.ease = cap = 1; capAt = t; vain = 0; before = 0; S.fps = Math.max(24, 1000 / m); return; } } else vain = 0; before = m; cap = now.ease * .95; capAt = t; now.ease = Math.max(.25, now.ease * .78); }      // when less hair does not help, the time goes elsewhere: keep the hair
    else if (m < want * 1.08) { before = 0; vain = 0; now.ease = min(cap, now.ease * 1.05); }
  }
  function measure(eye, px) {
    if (!S.auto) { Object.assign(now, { step: 1, many: S.many, share: S.share, taps: 5 }); return; } const m = J.middle, d = hypot(...[0, 1, 2].map((c) => H.r[c * 3] * m[0] + H.r[c * 3 + 1] * m[1] + H.r[c * 3 + 2] * m[2] + H.o[c] - eye[c])), wide = 1.9 * px / max(d, .1);
    now.size += (clamp(wide / 340, .06, 1) - now.size) * (dirty ? 1 : .15); const q = clamp(now.size * now.ease, .06, 1) * 2; now.many = q > 1 ? 2 : 1; now.share = q / now.many; now.step = wide * now.ease > 210 ? 1 : wide * now.ease > 90 ? 2 : 3; now.taps = now.ease > .6 ? 5 : 3; zh = wide * now.ease > 200 ? fine : coarse; S.iters = now.ease > .5 ? 3 : 2;
  }
  function send() { for (let m = 0; m < NG * MG; m++) { const k = m * 3, e = m * 4, o = m * 12, x = Qt[e], y = Qt[e + 1], z = Qt[e + 2], w = Qt[e + 3], a = G0[k], b = G0[k + 1], c = G0[k + 2], cx = 2 * (y * c - z * b), cy = 2 * (z * a - x * c), cz = 2 * (x * b - y * a); gd[o] = p[k] - (a + w * cx + y * cz - z * cy); gd[o + 1] = p[k + 1] - (b + w * cy + z * cx - x * cz); gd[o + 2] = p[k + 2] - (c + w * cz + x * cy - y * cx); gd[o + 4] = x; gd[o + 5] = y; gd[o + 6] = z; gd[o + 7] = w; gd[o + 8] = p[k]; gd[o + 9] = p[k + 1]; gd[o + 10] = p[k + 2]; gd[o + 11] = 1 + coil[floor(m / MG)] * min(1, (m % MG) / 5); } gl.bindTexture(gl.TEXTURE_2D, tg); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, MG * 3, NG, gl.RGBA, gl.FLOAT, gd); }
  const settle = () => { sim.settle(); send(); dirty = true; }, move = (dt) => { pace(); if (sim.move(dt)) { send(); dirty = true; } }, { grab, pull, letGo } = sim;
  const mat = (r) => new Float32Array([r[0], r[3], r[6], r[1], r[4], r[7], r[2], r[5], r[8]]), bind = (u, n, t, k = gl.TEXTURE_2D) => { gl.activeTexture(gl.TEXTURE0 + n); gl.bindTexture(k, t); gl.uniform1i(u, n); };
  const set = (P_) => { const u = P_.u; gl.useProgram(P_.p); bind(u.uPos, 8, tp); bind(u.uTan, 9, tt); bind(u.uGuide, 10, tg); bind(u.uBody, 11, tb, gl.TEXTURE_3D); gl.activeTexture(gl.TEXTURE0); gl.uniformMatrix3fv(u.uHr, false, mat(H.r)); gl.uniform3fv(u.uHo, H.o); gl.uniformMatrix3fv(u.uBr, false, mat(B.r)); gl.uniform3fv(u.uBo, B.o); gl.uniform3fv(u.uLo, J.lo); gl.uniform3fv(u.uHi, J.hi); gl.uniform3fv(u.uGl, g.lo); gl.uniform3fv(u.uGh, g.hi); };
  const divide = (k) => { for (let i = 0; i < 4; i++) gl.vertexAttribDivisor(i, k); };
  const L = { l: [0, -1, 0], x: [1, 0, 0], y: [0, 0, 1], o: [0, 0, 0] };
  const light = (u) => { bind(u.uZh, 12, zh.t); bind(u.uZb, 13, zb.t); gl.activeTexture(gl.TEXTURE0); gl.uniform3fv(u.uSl, L.l); gl.uniform3fv(u.uSx, L.x); gl.uniform3fv(u.uSy, L.y); gl.uniform3fv(u.uSo, L.o); };
  return {
    S, H, B, J, now, shoulders, move, settle, grab, pull, letGo, light, LIGHT: R3 + LIGHT, guides: p, RANGE,
    // the light's own view of the hair; `head` draws whatever else stands in its way, with uSx uSy uSl uSo already explained by `light`
    shadow(l, head, eye, px) {
      if (eye) measure(eye, px); const key = l.join() + zh.s; if (!dirty && key === lit_) return; if (S.auto && now.ease < .5 && lit_ === key && (odd ^= 1)) return; lit_ = key; dirty = false;       // nothing moved, nothing to do
      const n = hypot(...l); L.l = l.map((v) => v / n); const [x, , z] = L.l, e = hypot(x, z) || 1; L.x = [z / e, 0, -x / e]; L.y = [L.x[1] * L.l[2] - L.x[2] * L.l[1], L.x[2] * L.l[0] - L.x[0] * L.l[2], L.x[0] * L.l[1] - L.x[1] * L.l[0]]; const m = [0, .75, -.2]; L.o = [0, 1, 2].map((c) => H.r[c * 3] * m[0] + H.r[c * 3 + 1] * m[1] + H.r[c * 3 + 2] * m[2] + H.o[c]);
      gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.disable(gl.BLEND); for (const [t, d] of [[zb, 0], [zh, 1]]) { gl.bindFramebuffer(gl.FRAMEBUFFER, t.f); gl.viewport(0, 0, t.s, t.s); gl.clear(gl.DEPTH_BUFFER_BIT); if (!d) head(L); else { set(Z); const u = Z.u; gl.uniform3fv(u.uSx, L.x); gl.uniform3fv(u.uSy, L.y); gl.uniform3fv(u.uSl, L.l); gl.uniform3fv(u.uSo, L.o); const n = S.auto ? .34 * max(.45, now.share * now.many / 2) : .6 * S.share; gl.uniform1f(u.uWide, .022 * sqrt(.6 / n)); gl.uniform1i(u.uMany, 1); gl.uniform1i(u.uStep, S.auto ? 2 : 1); gl.bindVertexArray(vao); divide(1); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, S.auto ? 36 : NP * 2, floor(N * n)); } } gl.bindVertexArray(null);
    },
    draw(cam, eye, px, ms, lights) {
      set(P); const u = P.u; cam(P); light(u); lights(u); const m = now.many, n = floor(N * m * now.share); gl.uniform1i(u.uMany, m); gl.uniform1i(u.uStep, now.step); gl.uniform1i(u.uTaps, now.taps); gl.uniform1f(u.uRaw, S.raw ? 1 : 0); gl.uniform1f(u.uWide, .0125 / sqrt(now.share * m * 1.15)); gl.uniform1f(u.uPx, px); gl.uniform1f(u.uMin, 1.15); gl.uniform1f(u.uMs, ms ? 1 : 0); gl.uniform3fv(u.uDye, S.dye); gl.uniform3fv(u.uMid, J.middle);
      gl.bindVertexArray(vao); divide(m); if (ms) gl.enable(gl.SAMPLE_ALPHA_TO_COVERAGE); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, (Math.ceil((NP - 1) / now.step) + 1) * 2, n); if (ms) gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE); gl.bindVertexArray(null);
    },
  };
}
