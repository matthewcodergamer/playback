// The room's own light, for anything that stands or walks in it.
//   sun    one look at the room from the sun, kept as a depth picture: it knows the window frames, the narrow panes above them, the bunks, the partition, the desk
//   around the light from six sides, measured on an 11 by 9 grid over the floor
// A shader takes GLSL below, the page calls use(p) before drawing with it. Nothing in here depends on who is standing there.
export const GLSL = `uniform highp sampler2DShadow uRoomSun;uniform vec3 uRx,uRy,uRo,uRs,uRl;uniform sampler2D uAround;uniform vec4 uAg;uniform vec3 uAc;
float rnd2(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
// 0..1: how much of the sun reaches this point through the windows, soft further from them
float roomSun(vec3 W,float wide){vec3 q=W-uRo;vec3 s=vec3(dot(q,uRx),dot(q,uRy),dot(q,uRl))/uRs*.5+.5;if(s.x<=0.||s.x>=1.||s.y<=0.||s.y>=1.)return 0.;s.z-=.0016;float r=(.035+.0035*max(W.z,0.))*wide,a=0.;for(int i=0;i<12;i++){float t=float(i)*2.39996,k=sqrt((float(i)+.5)/12.)*r;a+=texture(uRoomSun,s+vec3(cos(t)*k/uRs.x,sin(t)*k/uRs.y,0.));}return smoothstep(.02,.98,a/12.);}
float roomSun1(vec3 W){vec3 q=W-uRo;vec3 s=vec3(dot(q,uRx),dot(q,uRy),dot(q,uRl))/uRs*.5+.5;s.z-=.0016;return texture(uRoomSun,s);}
#define ASIDE(k) (textureLod(uAround,vec2(g.x/uAc.x,(g.y+uAc.y*float(k))/(uAc.y*6.)),0.).rgb)
// soft light from everywhere else on a surface turned towards n (linear light)
vec3 roomAround(vec3 W,vec3 n){vec2 g=clamp((W.xz-uAg.xy)/uAg.zw,vec2(0.),uAc.xy-1.),f=fract(g);g=floor(g)+f*f*(3.-2.*f)+.5;vec3 q=n*n,a=n.x>0.?ASIDE(0):ASIDE(1),b=n.y>0.?ASIDE(2):ASIDE(3),c=n.z>0.?ASIDE(4):ASIDE(5);return(a*a*q.x+b*b*q.y+c*c*q.z)*uAc.z;}
`;
export function roomLight({ gl, prog, G, J, L }) {
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], norm = (a) => { const l = Math.hypot(...a); return a.map((v) => v / l); };
  const x = norm(cross(L, [0, 1, 0])), y = cross(x, L), o = [24.5, -1, 32], lo = [-17.5, -16.6, -1.5], hi = [66.5, 14.6, 64.4], half = [0, 0, 0];
  for (let i = 0; i < 8; i++) { const p = [0, 1, 2].map((k) => (i >> k & 1 ? hi[k] : lo[k]) - o[k]); [x, y, L].forEach((a, k) => { half[k] = Math.max(half[k], Math.abs(p[0] * a[0] + p[1] * a[1] + p[2] * a[2])); }); }
  const rs = half.map((v) => v * 1.004), W = 2048, H = 1024, t = gl.createTexture(), f = gl.createFramebuffer();
  gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT16, W, H); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE], [gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, t, 0); gl.viewport(0, 0, W, H); gl.drawBuffers([gl.NONE]);
  // glass lets the sun through; so do the narrow panes, where the wall behind them is solid in the model
  const p = prog('layout(location=0)in vec4 aP;uniform vec3 uLo,uHi,uX,uY,uD,uO,uS;out vec3 vW;flat out int vM;void main(){vW=mix(uLo,uHi,aP.xyz);vM=int(aP.w*31.999+.004)>>1;vec3 q=vW-uO;gl_Position=vec4(vec3(dot(q,uX),dot(q,uY),dot(q,uD))/uS,1.);}',
    'in vec3 vW;flat in int vM;void main(){if(vM==8)discard;if(vW.z<1.&&vW.y>6.1&&vW.y<8.4)for(int i=0;i<3;i++)if(abs(vW.x-23.075*float(i))<4.25)discard;}', 'sun');
  gl.useProgram(p.p); gl.uniform3fv(p.u.uLo, J.cell.lo); gl.uniform3fv(p.u.uHi, J.cell.hi); gl.uniform3fv(p.u.uX, x); gl.uniform3fv(p.u.uY, y); gl.uniform3fv(p.u.uD, L); gl.uniform3fv(p.u.uO, o); gl.uniform3fv(p.u.uS, rs);
  gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.depthFunc(gl.LEQUAL); gl.disable(gl.BLEND); gl.clear(gl.DEPTH_BUFFER_BIT); gl.bindVertexArray(G.cell.v); gl.drawElements(gl.TRIANGLES, J.cell.index, gl.UNSIGNED_INT, 0); gl.bindVertexArray(null); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.deleteFramebuffer(f);
  const l = J.light, grid = [l.x[0], l.z[0], (l.x[1] - l.x[0]) / (l.nx - 1), (l.z[1] - l.z[0]) / (l.nz - 1)];
  return { map: t, use(p, unit = 7, unit2 = 6) { const u = p.u, on = (n, tex, name) => { if (!u[name]) return; gl.activeTexture(gl.TEXTURE0 + n); gl.bindTexture(gl.TEXTURE_2D, tex); gl.uniform1i(u[name], n); };
    on(unit, t, 'uRoomSun'); on(unit2, G.light, 'uAround'); gl.activeTexture(gl.TEXTURE0); const v3 = (n, v) => u[n] && gl.uniform3fv(u[n], v); v3('uRx', x); v3('uRy', y); v3('uRo', o); v3('uRs', rs); v3('uRl', L); if (u.uAg) gl.uniform4fv(u.uAg, grid); if (u.uAc) gl.uniform3f(u.uAc, l.nx, l.nz, l.top); } };
}
