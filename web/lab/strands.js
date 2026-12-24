// Hair as real strands. A few hundred guide hairs have weight, stiffness and something to bump into; every other hair follows the two guides it hangs closest to
// and keeps the wave it was groomed with. Works on any head: give it the head's and the body's place each moment (rotation as three rows, and an offset).
const { min, max, exp, abs, sqrt, floor, hypot, sin, cos } = Math, clamp = (v, a, b) => min(b, max(a, v));
const VERT = `layout(location=0)in uvec2 aG;layout(location=1)in vec2 aS;layout(location=2)in vec2 aWL;layout(location=3)in vec4 aC;
uniform highp usampler2D uPos;uniform highp isampler2D uTan;uniform highp sampler2D uGuide;uniform highp sampler3D uBody;uniform mat3 uHr,uBr;uniform vec3 uHo,uBo,uLo,uHi,uGl,uGh;uniform float uWide,uPx,uMin;uniform int uMany;
out vec3 vW,vT,vS;out float vU,vA,vO,vR;flat out vec4 vC;
vec3 rot(vec4 q,vec3 v){vec3 t=2.*cross(q.xyz,v);return v+q.w*t+cross(q.xyz,t);}
void bend(int g,float s,vec3 p,vec3 t,out vec3 P,out vec3 T){float x=clamp(s,0.,1.)*float(MG-1);int i=min(int(x),MG-2);float f=x-float(i);vec4 a=texelFetch(uGuide,ivec2(i*2,g),0),b=texelFetch(uGuide,ivec2(i*2+1,g),0),c=texelFetch(uGuide,ivec2(i*2+2,g),0),d=texelFetch(uGuide,ivec2(i*2+3,g),0);if(dot(b,d)<0.)d=-d;P=mix(rot(b,p)+a.xyz,rot(d,p)+c.xyz,f);T=rot(normalize(mix(b,d,f)),t);}
// hairs stay outside the shoulders and the neck even when their guide only just misses them
vec3 keep(vec3 p,mat3 r,vec3 o,float a,float b,float m){vec3 l=transpose(r)*(p-o),u=(l-uGl)/(uGh-uGl);if(any(lessThan(u,vec3(.01)))||any(greaterThan(u,vec3(.99))))return p;float k=smoothstep(a,b,l.y);if(k<=0.)return p;vec4 d=texture(uBody,u);float s=d.a*1.2-.4;return s<m?p+r*normalize(d.xyz*2.-1.)*(m-s)*k:p;}
float r3(float n){return fract(sin(n*12.9898)*43758.5453);}
void hair(){int j=gl_VertexID>>1,I=gl_InstanceID/uMany,K=gl_InstanceID%uMany;float side=float(gl_VertexID&1)*2.-1.;ivec2 e=ivec2((I&63)*NP+j,I>>6);uvec4 q=texelFetch(uPos,e,0);vec2 oc=vec2(texelFetch(uTan,e,0).xy)/127.;vec3 t=vec3(oc,1.-abs(oc.x)-abs(oc.y));if(t.z<0.)t.xy=(1.-abs(t.yx))*vec2(t.x>=0.?1.:-1.,t.y>=0.?1.:-1.);t=normalize(t);
vec3 p=mix(uLo,uHi,vec3(q.xyz)/65535.);float r=float(j)/float(NP-1),kid=1.;if(K>0){float n=float(I%7919)+float(K)*.37;vec3 o=vec3(r3(n),r3(n+1.7),r3(n+3.1))*2.-1.,o2=vec3(r3(n+5.3),r3(n+7.9),r3(n+9.7))*2.-1.;p+=mix(o,o2,smoothstep(.1,1.,r))*mix(.030,.020,r)+.007*sin(r*vec3(17.,13.,21.)+o*9.)*smoothstep(0.,.2,r);kid=r3(n+4.4);}vec3 P0,T0,P1,T1;bend(int(aG.x),r*aS.x,p,t,P0,T0);bend(int(aG.y),r*aS.y,p,t,P1,T1);vW=mix(P1,P0,aWL.x);vT=normalize(mix(T1,T0,aWL.x));if(j>1){vW=keep(vW,uHr,uHo,-.35,.0,.02);vW=keep(vW,uBr,uBo,-.1,-.4,.03+.05*aC.z);}
vO=float(q.w)/65535.;vR=r;vC=aC;if(K>0)vC.z=kid;vU=side;}`;
const DRAW = `void main(){hair();vec3 v=vW-uC;float d=length(v);vS=normalize(cross(vT,v));float w=uWide*(.72+.5*vC.z)*(1.-.62*smoothstep(.72,1.,vR))*(vC.w<.003||vC.w>.007&&vC.w<.009?mix(.30,1.,smoothstep(0.,.10,vR)):1.);if(vC.w>.007)w*=vC.w>.011?1.25:.75;float m=uMin*d/uPx;vA=pow(min(1.,w/m),.5);vW+=vS*vU*max(w,m)*.5;gl_Position=proj(vW);}`;
const DEPTH = `uniform vec3 uSx,uSy,uSl,uSo;void main(){hair();vec3 s=normalize(cross(vT,uSl));vW+=s*vU*uWide*.7;vec3 q=vW-uSo;gl_Position=vec4(dot(q,uSx),dot(q,uSy),dot(q,uSl),RANGE)/RANGE;}`;
export const LIGHT = `uniform highp sampler2D uZh,uZb;uniform vec3 uSx,uSy,uSl,uSo,uKey,uSky,uGround,uRimL,uRim;
float r1(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
// how much of the key light gets this far: less with every bit of hair it has crossed, none behind the head
vec2 lit(vec3 W,float rad){vec3 s=vec3(dot(W-uSo,uSx),dot(W-uSo,uSy),dot(W-uSo,uSl))/RANGE*.5+.5;float a=0.,b=0.,t0=r1(gl_FragCoord.xy)*6.283;for(int i=0;i<9;i++){float t=float(i)*2.39996+t0,q=sqrt((float(i)+.5)/9.)*rad;vec2 u=s.xy+vec2(cos(t),sin(t))*q;float z=texture(uZh,u).r,y=texture(uZb,u).r;a+=exp(-max(s.z-z-.0022,0.)*2.*RANGE*3.4);b+=step(s.z-.0075,y);}return vec2(a,b)/9.;}
vec3 around(vec3 n){return mix(uGround,uSky,smoothstep(-.75,.85,n.y));}
vec3 tone(vec3 c){c=max(c,0.);c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14);return mix(c*12.92,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c));}
`;
const FRAG = LIGHT + `in vec3 vW,vT,vS;in float vU,vA,vO,vR;flat in vec4 vC;uniform vec3 uC,uDye,uMid;uniform mat3 uHr;uniform vec3 uHo;uniform float uMs;out vec4 o;
float M(float b,float x){return exp(-.5*x*x/(b*b))/(2.5066*b);}float F(float c){return .046+.954*pow(1.-c,5.);}
// light on one hair: the shine off its outside, the light that goes through it, and the coloured shine off its inside
vec3 strand(vec3 T,vec3 V,vec3 L,vec3 C,float rough,float thru){float sl=dot(T,L),sv=dot(T,V),vl=dot(V,L),cd=cos(.5*abs(asin(clamp(sv,-1.,1.))-asin(clamp(sl,-1.,1.))));vec3 l=L-sl*T,v=V-sv*T;float cp=dot(l,v)*inversesqrt(dot(l,l)*dot(v,v)+1e-4),ch=sqrt(clamp(.5+.5*cp,0.,1.)),b=rough*rough,n=1.19/cd+.36*cd,s=.035;
vec3 c=vec3(M(b,sl+sv+2.*s)*.25*ch*F(sqrt(clamp(.5+.5*vl,0.,1.)))*2.*mix(1.,thru,clamp(-vl,0.,1.)));float a=1./n,h=ch*(1.+a*(.6-.8*cp)),f=F(cd*sqrt(clamp(1.-h*h,0.,1.)));c+=M(b*.5+.02,sl+sv-s)*exp(-3.65*cp-3.98)*(1.-f)*(1.-f)*pow(C,vec3(.5*sqrt(max(1.-h*h*a*a,0.))/cd))*thru;f=F(cd*.5);c+=M(b*2.,sl+sv-4.*s)*exp(17.*cp-16.78)*(1.-f)*(1.-f)*f*pow(C,vec3(.8/cd));return c;}
vec3 many(vec3 T,vec3 V,vec3 L,vec3 C,float sh){vec3 n=normalize(V-T*dot(V,T));float lum=dot(C,vec3(.3,.59,.11));return 1.35*pow(C,vec3(.72))*pow(C/max(lum,1e-3),vec3(1.-sh))*(clamp((dot(n,L)+1.)*.25,0.,1.)/3.1416);}
void main(){float e=1.-smoothstep(.55,1.,abs(vU)),al=vA*mix(1.,e,.55);float grown=vC.w<.003||vC.w>.007&&vC.w<.010?1.:0.;al*=mix(1.,smoothstep(0.,.09,vR)*.9+.1,grown);if(vR>.985&&vC.w>.003)al*=.6;if(uMs>.5){al+=(r1(gl_FragCoord.xy+floor(vC.zy*vec2(911.,577.)+vR*.0))-.5)*.96*step(al,.995);if(al<.04)discard;}else if(al<r1(gl_FragCoord.xy+vC.zy*71.))discard;
vec3 V=normalize(uC-vW),T=normalize(vT+vS*vU*.04+(vC.z-.5)*.035),N=normalize(uHr*vec3(1.)*0.+normalize(vW-(uHr*uMid+uHo))*.75+vS*vU*.5+V*.25);
// colour: no two hairs alike, locks lighter or darker, ends bleached a little by the sun, roots deeper
float v=(vC.x-.5)*.36+(vC.y-.5)*.34+(vC.z-.5)*.34;vec3 C=uDye*exp(v)*mix(1.,mix(.66,1.,smoothstep(.0,.3,vR)),grown)*mix(vec3(1.),vec3(1.42,1.32,1.18),(vC.w>.003&&vC.w<.005?smoothstep(.25,1.,vR):0.)*(.35+.65*vC.y));C=clamp(C,.002,.9);
float ao=vO,deep=mix(.16,1.,pow(ao,.8));vec2 k=lit(vW,.0040);float sh=k.x*k.y,rough=.37+.08*vC.z;
vec3 c=uKey*(strand(T,V,uSl*-1.,C,rough,sh)*sh*(.35+.65*ao)*.95+many(T,V,-uSl,C,sh)*sh*1.05);c+=uRim*(strand(T,V,uRimL,C,rough,ao*ao)*1.5*ao*ao+many(T,V,uRimL,C,ao)*ao*1.0);
// light from all round, and its shine: a soft band where the hair turns over
vec3 up=normalize(vec3(0.,1.,0.)+V*.6);float tb=dot(T,up),band=pow(max(1.-tb*tb,0.),22.);c+=around(N)*C*1.15*deep*deep+around(reflect(-V,N))*band*.040*ao*ao*(.4+1.2*vC.z);
o=vec4(tone(c),clamp(al,0.,1.));}`;

export async function loadHair({ gl, prog, CAM, get }) {
  const J = await get('hair.json', 'json'), raw = await get('hair.bin', 'arrayBuffer'), N = J.hairs, NP = J.points, NG = J.guides, MG = J.joints, O = J.off, RANGE = 3.4, defs = `#define NP ${NP}\n#define MG ${MG}\n`, R3 = `#define RANGE ${RANGE.toFixed(1)}\n`;
  const P = prog(defs + CAM + VERT + DRAW, R3 + FRAG, 'hair'), Z = prog(defs + R3 + VERT + DEPTH, 'void main(){}', 'hair depth');
  const tex = (tgt, fn, filt = gl.NEAREST) => { const t = gl.createTexture(); gl.bindTexture(tgt, t); fn(); for (const q of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(tgt, q, filt); for (const q of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T, gl.TEXTURE_WRAP_R]) gl.texParameteri(tgt, q, gl.CLAMP_TO_EDGE); return t; }, rows = Math.ceil(N / 64), W = 64 * NP;
  gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); const full = (A, off, per) => { const o = new A(W * rows * per); o.set(new A(raw, off, N * NP * per)); return o; };
  const tp = tex(gl.TEXTURE_2D, () => gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16UI, W, rows, 0, gl.RGBA_INTEGER, gl.UNSIGNED_SHORT, full(Uint16Array, O[0], 4))), tt = tex(gl.TEXTURE_2D, () => gl.texImage2D(gl.TEXTURE_2D, 0, gl.RG8I, W, rows, 0, gl.RG_INTEGER, gl.BYTE, full(Int8Array, O[1], 2)));
  const gd = new Float32Array(NG * MG * 8), tg = tex(gl.TEXTURE_2D, () => gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA32F, MG * 2, NG, 0, gl.RGBA, gl.FLOAT, gd));
  const g = J.grid, [nx, ny, nz] = g.n, D = new Int16Array(raw, O[4], nx * ny * nz), cell = g.n.map((n, i) => (g.hi[i] - g.lo[i]) / (n - 1)), at = (i, j, k) => D[(i * ny + j) * nz + k] * g.k;
  const tb = tex(gl.TEXTURE_3D, () => { const d = new Uint8Array(nx * ny * nz * 4); let o = 0; for (let k = 0; k < nz; k++) for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const x = (at(min(i + 1, nx - 1), j, k) - at(max(i - 1, 0), j, k)) / cell[0], y = (at(i, min(j + 1, ny - 1), k) - at(i, max(j - 1, 0), k)) / cell[1], z = (at(i, j, min(k + 1, nz - 1)) - at(i, j, max(k - 1, 0))) / cell[2], l = hypot(x, y, z) || 1; d[o++] = (x / l * .5 + .5) * 255; d[o++] = (y / l * .5 + .5) * 255; d[o++] = (z / l * .5 + .5) * 255; d[o++] = clamp((at(i, j, k) + .4) / 1.2, 0, 1) * 255; } gl.texImage3D(gl.TEXTURE_3D, 0, gl.RGBA8, nx, ny, nz, 0, gl.RGBA, gl.UNSIGNED_BYTE, d); }, gl.LINEAR);
  const vao = gl.createVertexArray(), vb = gl.createBuffer(); gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, new Uint8Array(raw, O[2], N * 24), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribIPointer(0, 2, gl.UNSIGNED_SHORT, 24, 0); for (const [l, c, t, n, o] of [[1, 2, gl.FLOAT, false, 4], [2, 2, gl.FLOAT, false, 12], [3, 4, gl.UNSIGNED_BYTE, true, 20]]) { gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, c, t, n, 24, o); } gl.bindVertexArray(null);
  const depth = (s) => { const t = tex(gl.TEXTURE_2D, () => gl.texImage2D(gl.TEXTURE_2D, 0, gl.DEPTH_COMPONENT24, s, s, 0, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT, null)), f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, t, 0); gl.drawBuffers([gl.NONE]); gl.readBuffer(gl.NONE); gl.bindFramebuffer(gl.FRAMEBUFFER, null); return { t, f, s }; }, zh = depth(1024), zb = depth(512); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4);

  // ---------------------------------------------------------------- the guides
  const G0 = new Float32Array(raw, O[3], NG * MG * 3), n3 = NG * MG * 3, p = new Float32Array(n3), q = new Float32Array(n3), pre = new Float32Array(n3), rest = new Float32Array(n3), seg = new Float32Array(n3), len = new Float32Array(NG * MG), Qt = new Float32Array(NG * MG * 4); for (let k = 0; k < NG * MG; k++) if (k % MG) { for (let c = 0; c < 3; c++) seg[k * 3 + c] = G0[k * 3 + c] - G0[k * 3 - 3 + c]; len[k] = hypot(seg[k * 3], seg[k * 3 + 1], seg[k * 3 + 2]); }
  const S = { stiff: 1, hold: .0070, bend: .24, damp: 5, calm: .88, many: 2, wind: [0, 0, 0], gust: 1, share: 1, dye: [.105, .050, .028] }, H = { r: [1, 0, 0, 0, 1, 0, 0, 0, 1], o: [0, 0, 0] }, B = { r: [1, 0, 0, 0, 1, 0, 0, 0, 1], o: [0, 0, 0] }, was = { r: [...H.r], o: [...H.o] }; let left = 0, clock = 0, fresh = true;
  const toQ = (r) => { const [a, b, c, d, e, f, g_, h, i] = r, t = a + e + i; let x, y, z, w; if (t > 0) { const s = sqrt(t + 1) * 2; w = s / 4; x = (h - f) / s; y = (c - g_) / s; z = (d - b) / s; } else if (a > e && a > i) { const s = sqrt(1 + a - e - i) * 2; w = (h - f) / s; x = s / 4; y = (b + d) / s; z = (c + g_) / s; } else if (e > i) { const s = sqrt(1 + e - a - i) * 2; w = (c - g_) / s; x = (b + d) / s; y = s / 4; z = (f + h) / s; } else { const s = sqrt(1 + i - a - e) * 2; w = (d - b) / s; x = (c + g_) / s; y = (f + h) / s; z = s / 4; } return [x, y, z, w]; };
  // pushes a point out of the head (h: the head's place) or the shoulders (the body's)
  function out(k, F, y0, y1, m) {
    const r = F.r, x = p[k] - F.o[0], y = p[k + 1] - F.o[1], z = p[k + 2] - F.o[2], a = r[0] * x + r[3] * y + r[6] * z, b = r[1] * x + r[4] * y + r[7] * z, c = r[2] * x + r[5] * y + r[8] * z; if (y0 < y1 ? b < y0 : b > y0) return;
    const u = (a - g.lo[0]) / cell[0], v = (b - g.lo[1]) / cell[1], w = (c - g.lo[2]) / cell[2]; if (u < 0 || v < 0 || w < 0 || u >= nx - 1 || v >= ny - 1 || w >= nz - 1) return; const i = floor(u), j = floor(v), l = floor(w), f = u - i, h = v - j, e = w - l, n0 = (i * ny + j) * nz + l, n1 = n0 + nz, n2 = n0 + ny * nz, n4 = n2 + nz;
    const a0 = D[n0], a1 = D[n0 + 1], b0 = D[n1], b1 = D[n1 + 1], c0 = D[n2], c1 = D[n2 + 1], d0 = D[n4], d1 = D[n4 + 1], z00 = a0 + (a1 - a0) * e, z01 = b0 + (b1 - b0) * e, z10 = c0 + (c1 - c0) * e, z11 = d0 + (d1 - d0) * e, y0_ = z00 + (z01 - z00) * h, y1_ = z10 + (z11 - z10) * h, d = (y0_ + (y1_ - y0_) * f) * g.k; if (d >= m) return;
    let gx = (y1_ - y0_) / cell[0], gy = ((z01 - z00) * (1 - f) + (z11 - z10) * f) / cell[1], gz = (((a1 - a0) * (1 - h) + (b1 - b0) * h) * (1 - f) + ((c1 - c0) * (1 - h) + (d1 - d0) * h) * f) / cell[2]; const gl_ = hypot(gx, gy, gz) || 1, t = (m - d) / gl_ * min(1, abs(b - y0) / abs(y1 - y0)); gx *= t; gy *= t; gz *= t;
    const X = r[0] * gx + r[1] * gy + r[2] * gz, Y = r[3] * gx + r[4] * gy + r[5] * gz, Z_ = r[6] * gx + r[7] * gy + r[8] * gz; p[k] += X; p[k + 1] += Y; p[k + 2] += Z_; q[k] += X * .6 + (p[k] - X - q[k]) * .06; q[k + 1] += Y * .6 + (p[k + 1] - Y - q[k + 1]) * .06; q[k + 2] += Z_ * .6 + (p[k + 2] - Z_ - q[k + 2]) * .06;
  }
  const h = 1 / 120, cur = { r: new Array(9), o: new Array(3) }, body = { r: new Array(9), o: new Array(3) };
  function step(f) {
    clock += h; const q0 = toQ(cur.r), r = cur.r, o = cur.o, damp = exp(-h * S.damp), gy = -109, a0 = -r[1] * gy, a1 = gy - r[4] * gy - 42, a2 = -r[7] * gy, [wx, wy, wz] = S.wind, wl = hypot(wx, wy, wz);
    for (let s = 0; s < NG; s++) {
      const base = s * MG * 3; if (!s) { for (let i = 0; i < MG; i++) { const k = i * 3; for (let c = 0; c < 3; c++) p[k + c] = q[k + c] = r[c * 3] * G0[k] + r[c * 3 + 1] * G0[k + 1] + r[c * 3 + 2] * G0[k + 2] + o[c]; Qt.set(q0, i * 4); } continue; }      // the combed part goes with the head
      let x = q0[0], y = q0[1], z = q0[2], w = q0[3];
      for (let i = 0; i < MG; i++) {
        const k = base + i * 3, gx = G0[k], g1 = G0[k + 1], g2 = G0[k + 2], tx = r[0] * gx + r[1] * g1 + r[2] * g2 + o[0], ty = r[3] * gx + r[4] * g1 + r[5] * g2 + o[1], tz = r[6] * gx + r[7] * g1 + r[8] * g2 + o[2]; if (i < 2) { p[k] = q[k] = tx; p[k + 1] = q[k + 1] = ty; p[k + 2] = q[k + 2] = tz; continue; }
        const t = i / (MG - 1); let vx = (p[k] - q[k]) * damp, vy = (p[k + 1] - q[k + 1]) * damp, vz = (p[k + 2] - q[k + 2]) * damp; q[k] = p[k]; q[k + 1] = p[k + 1]; q[k + 2] = p[k + 2];
        let fx = a0, fy = a1, fz = a2; if (wl > .01) { const n = .5 + .5 * sin(clock * 2.3 + tx * .9 + tz * 1.3) + .35 * sin(clock * 5.7 + ty * 2.1 + s) + .2 * sin(clock * 11 + s * 2.4 + i * .5), e = n * t; fx += wx * e; fy += wy * e + wl * .12 * sin(clock * 7 + s) * t; fz += wz * e; }
        // back to how it was groomed: strongly at the root, hardly at the tips
        const kg = (.055 * (1 - t) * (1 - t) + S.hold) * S.stiff; p[k] += vx + fx * h * h + (tx - p[k]) * kg; p[k + 1] += vy + fy * h * h + (ty - p[k + 1]) * kg; p[k + 2] += vz + fz * h * h + (tz - p[k + 2]) * kg;
      }
      for (let k = base; k < base + MG * 3; k++) pre[k] = p[k];
      for (let it = 0; it < 2; it++) { x = q0[0]; y = q0[1]; z = q0[2]; w = q0[3];
        for (let i = 1; i < MG; i++) {         // each piece keeps its bend against the one before it, and its length
          const k = base + i * 3, m = s * MG + i, L = len[m], sx = seg[k], sy = seg[k + 1], sz = seg[k + 2], cx = 2 * (y * sz - z * sy), cy = 2 * (z * sx - x * sz), cz = 2 * (x * sy - y * sx), ex = sx + w * cx + y * cz - z * cy, ey = sy + w * cy + z * cx - x * cz, ez = sz + w * cz + x * cy - y * cx;
          if (i > 1) { const kl = S.bend * S.stiff; p[k] += (p[k - 3] + ex - p[k]) * kl; p[k + 1] += (p[k - 2] + ey - p[k + 1]) * kl; p[k + 2] += (p[k - 1] + ez - p[k + 2]) * kl; let dx = p[k] - p[k - 3], dy = p[k + 1] - p[k - 2], dz = p[k + 2] - p[k - 1]; const l = hypot(dx, dy, dz) || 1, c = (l - L) / l; dx *= c; dy *= c; dz *= c; if (i === 2) { p[k] -= dx; p[k + 1] -= dy; p[k + 2] -= dz; } else { p[k] -= dx * .72; p[k + 1] -= dy * .72; p[k + 2] -= dz * .72; p[k - 3] += dx * .28; p[k - 2] += dy * .28; p[k - 1] += dz * .28; } if (it) { out(k, cur, -.30, .05, .045); out(k, body, -.05, -.4, .07); } }
          const dx = p[k] - p[k - 3], dy = p[k + 1] - p[k - 2], dz = p[k + 2] - p[k - 1], l2 = hypot(dx, dy, dz) || 1, le = hypot(ex, ey, ez) || 1; let ax = (ey * dz - ez * dy) / (l2 * le), ay = (ez * dx - ex * dz) / (l2 * le), az = (ex * dy - ey * dx) / (l2 * le), aw = 1 + (ex * dx + ey * dy + ez * dz) / (l2 * le); const n = 1 / (hypot(ax, ay, az, aw) || 1); ax *= n; ay *= n; az *= n; aw *= n;
          const X = aw * x + ax * w + ay * z - az * y, Y = aw * y - ax * z + ay * w + az * x, Zz = aw * z + ax * y - ay * x + az * w, Ww = aw * w - ax * x - ay * y - az * z; x = X; y = Y; z = Zz; w = Ww; if (it) { const e = m * 4; Qt[e] = x; Qt[e + 1] = y; Qt[e + 2] = z; Qt[e + 3] = w; if (i === 1) { Qt[e - 4] = q0[0]; Qt[e - 3] = q0[1]; Qt[e - 2] = q0[2]; Qt[e - 1] = q0[3]; } }
        } }
      for (let k = base; k < base + MG * 3; k++) q[k] += (p[k] - pre[k]) * S.calm;        // putting a hair back into shape must not throw its tip about: most of that push is not kept as speed
    }
  }
  function send() { for (let m = 0; m < NG * MG; m++) { const k = m * 3, e = m * 4, o = m * 8, x = Qt[e], y = Qt[e + 1], z = Qt[e + 2], w = Qt[e + 3], a = G0[k], b = G0[k + 1], c = G0[k + 2], cx = 2 * (y * c - z * b), cy = 2 * (z * a - x * c), cz = 2 * (x * b - y * a); gd[o] = p[k] - (a + w * cx + y * cz - z * cy); gd[o + 1] = p[k + 1] - (b + w * cy + z * cx - x * cz); gd[o + 2] = p[k + 2] - (c + w * cz + x * cy - y * cx); gd[o + 4] = x; gd[o + 5] = y; gd[o + 6] = z; gd[o + 7] = w; } gl.bindTexture(gl.TEXTURE_2D, tg); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, MG * 2, NG, gl.RGBA, gl.FLOAT, gd); }
  const lerpR = (a, b, t) => { const v = a.map((x, i) => x + (b[i] - x) * t); let l = hypot(v[0], v[3], v[6]); v[0] /= l; v[3] /= l; v[6] /= l; const d = v[0] * v[1] + v[3] * v[4] + v[6] * v[7]; v[1] -= v[0] * d; v[4] -= v[3] * d; v[7] -= v[6] * d; l = hypot(v[1], v[4], v[7]); v[1] /= l; v[4] /= l; v[7] /= l; v[2] = v[3] * v[7] - v[6] * v[4]; v[5] = v[6] * v[1] - v[0] * v[7]; v[8] = v[0] * v[4] - v[3] * v[1]; return v; };
  function settle() { cur.r = [...H.r]; cur.o = [...H.o]; body.r = [...B.r]; body.o = [...B.o]; const r = H.r, o = H.o; for (let k = 0; k < n3; k += 3) for (let c = 0; c < 3; c++) p[k + c] = q[k + c] = r[c * 3] * G0[k] + r[c * 3 + 1] * G0[k + 1] + r[c * 3 + 2] * G0[k + 2] + o[c]; was.r = [...H.r]; was.o = [...H.o]; left = 0; fresh = false; step(1); for (let i = 0; i < 60; i++) step(1); send(); }
  function move(dt) {        // the head goes from where it was to where it is now in small even steps, so a quick turn never tears the hair
    if (fresh) return settle(); left += min(dt, .1); const n = floor(left / h); left -= n * h; body.r = [...B.r]; body.o = [...B.o]; for (let i = 1; i <= n; i++) { const f = i / n; cur.r = lerpR(was.r, H.r, f); cur.o = was.o.map((v, c) => v + (H.o[c] - v) * f); step(f); } if (n) { was.r = [...H.r]; was.o = [...H.o]; send(); }
  }
  const mat = (r) => new Float32Array([r[0], r[3], r[6], r[1], r[4], r[7], r[2], r[5], r[8]]), bind = (u, n, t, k = gl.TEXTURE_2D) => { gl.activeTexture(gl.TEXTURE0 + n); gl.bindTexture(k, t); gl.uniform1i(u, n); };
  const set = (P_) => { const u = P_.u; gl.useProgram(P_.p); bind(u.uPos, 8, tp); bind(u.uTan, 9, tt); bind(u.uGuide, 10, tg); bind(u.uBody, 11, tb, gl.TEXTURE_3D); gl.activeTexture(gl.TEXTURE0); gl.uniformMatrix3fv(u.uHr, false, mat(H.r)); gl.uniform3fv(u.uHo, H.o); gl.uniformMatrix3fv(u.uBr, false, mat(B.r)); gl.uniform3fv(u.uBo, B.o); gl.uniform3fv(u.uLo, J.lo); gl.uniform3fv(u.uHi, J.hi); gl.uniform3fv(u.uGl, g.lo); gl.uniform3fv(u.uGh, g.hi); };
  const divide = (k) => { for (let i = 0; i < 4; i++) gl.vertexAttribDivisor(i, k); };
  const L = { l: [0, -1, 0], x: [1, 0, 0], y: [0, 0, 1], o: [0, 0, 0] };
  const light = (u) => { bind(u.uZh, 12, zh.t); bind(u.uZb, 13, zb.t); gl.activeTexture(gl.TEXTURE0); gl.uniform3fv(u.uSl, L.l); gl.uniform3fv(u.uSx, L.x); gl.uniform3fv(u.uSy, L.y); gl.uniform3fv(u.uSo, L.o); };
  return {
    S, H, B, J, move, settle, light, LIGHT: R3 + LIGHT, guides: p, RANGE,
    // the light's own view of the hair; `head` draws whatever else stands in its way, with uSx uSy uSl uSo already explained by `light`
    shadow(l, head) {
      const n = hypot(...l); L.l = l.map((v) => v / n); const [x, , z] = L.l, e = hypot(x, z) || 1; L.x = [z / e, 0, -x / e]; L.y = [L.x[1] * L.l[2] - L.x[2] * L.l[1], L.x[2] * L.l[0] - L.x[0] * L.l[2], L.x[0] * L.l[1] - L.x[1] * L.l[0]]; const m = [0, .75, -.2]; L.o = [0, 1, 2].map((c) => H.r[c * 3] * m[0] + H.r[c * 3 + 1] * m[1] + H.r[c * 3 + 2] * m[2] + H.o[c]);
      gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.disable(gl.BLEND); for (const [t, d] of [[zb, 0], [zh, 1]]) { gl.bindFramebuffer(gl.FRAMEBUFFER, t.f); gl.viewport(0, 0, t.s, t.s); gl.clear(gl.DEPTH_BUFFER_BIT); if (!d) head(L); else { set(Z); const u = Z.u; gl.uniform3fv(u.uSx, L.x); gl.uniform3fv(u.uSy, L.y); gl.uniform3fv(u.uSl, L.l); gl.uniform3fv(u.uSo, L.o); gl.uniform1f(u.uWide, .022); gl.uniform1i(u.uMany, 1); gl.bindVertexArray(vao); divide(1); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, NP * 2, floor(N * .6 * S.share)); } } gl.bindVertexArray(null);
    },
    draw(cam, eye, px, ms, lights) {
      set(P); const u = P.u; cam(P); light(u); lights(u); const m = S.many, n = floor(N * m * S.share); gl.uniform1i(u.uMany, m); gl.uniform1f(u.uWide, .0125 / sqrt(S.share * m * 1.15)); gl.uniform1f(u.uPx, px); gl.uniform1f(u.uMin, 1.15); gl.uniform1f(u.uMs, ms ? 1 : 0); gl.uniform3fv(u.uDye, S.dye); gl.uniform3fv(u.uMid, J.middle);
      gl.bindVertexArray(vao); divide(m); if (ms) gl.enable(gl.SAMPLE_ALPHA_TO_COVERAGE); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, NP * 2, n); if (ms) gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE); gl.bindVertexArray(null);
    },
  };
}
