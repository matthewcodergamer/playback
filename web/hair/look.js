// The look over the finished picture: steady (thin hairs do not shimmer), a little painted, glowing where it is bright, hazy, graded like film.
//
//   const look = createLook(gl);
//   every frame, when everything is drawn on the canvas:   look.apply({ width, height, glow: .5, haze: .15, hazeColor: [.78, .60, .46] });
//
// It copies what is on the canvas, works on the copy and draws it back. `look.reset()` after a cut, so the old picture does not linger.
const V = '#version 300 es\nout vec2 vP;void main(){vP=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(vP*2.-1.,0,1);}', F = '#version 300 es\nprecision highp float;precision highp sampler2D;in vec2 vP;out vec4 o;uniform vec2 uPix;\n';
const STEADY = `uniform sampler2D uNow,uOld;uniform float uPaint,uKeep;
void main(){vec3 c=texture(uNow,vP).rgb,lo=c,hi=c,sum=vec3(0.),sq=vec3(0.);for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec3 t=texture(uNow,vP+vec2(x,y)*uPix).rgb;lo=min(lo,t);hi=max(hi,t);sum+=t;sq+=t*t;}
// a soft brush: every point takes the calmest of four small patches round it, so fine hairs melt into strokes while edges stay
if(uPaint>0.){vec3 best=vec3(0.);float w=0.;for(int k=0;k<4;k++){vec2 s=vec2(k%2==0?-1.:1.,k<2?-1.:1.);vec3 m=vec3(0.),q=vec3(0.);for(int i=0;i<4;i++){vec3 t=texture(uNow,vP+uPix*s*vec2(float(i%2),float(i/2))*1.2).rgb;m+=t;q+=t*t;}m*=.25;q=abs(q*.25-m*m);float v=1./(1.+900.*(q.r+q.g+q.b));v*=v;best+=m*v;w+=v;}c=mix(c,best/w,uPaint);}
// the last pictures, as far as they still fit what is here now: sparkle goes, movement stays sharp
vec3 m=sum/9.,d=sqrt(max(sq/9.-m*m,0.))*1.1+.004,old=clamp(texture(uOld,vP).rgb,max(lo,m-d),min(hi,m+d));float k=uKeep*(1.-.55*smoothstep(.03,.22,length(old-c)));o=vec4(mix(c,old,k),1);}`;
const DOWN = `uniform sampler2D uS;uniform float uFrom;void main(){vec3 c=texture(uS,vP).rgb*4.;for(int i=0;i<4;i++)c+=texture(uS,vP+uPix*vec2(i%2==0?-1.:1.,i<2?-1.:1.)).rgb;c/=8.;if(uFrom>0.){float l=max(c.r,max(c.g,c.b));c*=smoothstep(uFrom,uFrom+.45,l);}o=vec4(c,1);}`;
const UP = `uniform sampler2D uS;void main(){vec3 c=vec3(0.);for(int i=0;i<4;i++){vec2 d=vec2(i%2==0?-1.:1.,i<2?-1.:1.)*uPix;c+=texture(uS,vP+d*.5).rgb*2.+texture(uS,vP+vec2(d.x,0)*float(i<2)+vec2(0,d.y)*float(i>1)).rgb;}o=vec4(c/12.,1);}`;
const FILM = `uniform sampler2D uS,uB,uW;uniform float uGlow,uHaze,uFilm;uniform vec3 uHazeC;
void main(){vec3 c=texture(uS,vP).rgb,b=texture(uB,vP).rgb,w=texture(uW,vP).rgb;c=1.-(1.-c)*(1.-clamp(b*uGlow,0.,1.));c=1.-(1.-c)*(1.-clamp(w*uGlow*.8,0.,1.));
float l=dot(c,vec3(.3,.59,.11));vec3 veil=uHazeC*(.42+.75*dot(w,vec3(.4)));c=mix(c,veil,uHaze*(1.-.55*l));
c=mix(c,c*c*(3.-2.*c),.22*uFilm);l=dot(c,vec3(.3,.59,.11));c=mix(vec3(l),c,1.+.10*uFilm);c+=uFilm*mix(vec3(-.006,.002,.010),vec3(.014,.004,-.012),smoothstep(.15,.75,l));vec2 e=vP-.5;c*=1.-.32*uFilm*smoothstep(.22,.75,dot(e,e)*1.5);
o=vec4(c+(fract(sin(dot(gl_FragCoord.xy,vec2(12.99,78.23)))*43758.5)-.5)/255.,1);}`;
export function createLook(gl) {
  const prog = (f) => { const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, V], [gl.FRAGMENT_SHADER, F + f]]) { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error('look: ' + gl.getShaderInfoLog(o)); gl.attachShader(p, o); } gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('look: ' + gl.getProgramInfoLog(p)); const u = {}; for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { const a = gl.getActiveUniform(p, i).name; u[a] = gl.getUniformLocation(p, a); } return { p, u }; };
  const steady = prog(STEADY), down = prog(DOWN), up = prog(UP), film = prog(FILM), va = gl.createVertexArray(), LEVELS = 5; let size = null, copy, past = [], mips = [], turn = 0, fresh = true;
  const make = (w, h, fmt) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, fmt, w, h); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return { t, f, w, h }; }, drop = (r) => { gl.deleteTexture(r.t); gl.deleteFramebuffer(r.f); };
  function fit(w, h, own) { const k = w + 'x' + h + own; if (size === k) return; if (size) { [copy, ...past, ...mips].forEach((r) => r && drop(r)); } size = k; copy = own ? null : make(w, h, gl.RGB8); past = [make(w, h, gl.RGB10_A2), make(w, h, gl.RGB10_A2)]; mips = []; for (let i = 1; i <= LEVELS; i++) mips.push(make(Math.max(2, w >> i), Math.max(2, h >> i), gl.RGB10_A2)); fresh = true; }
  const pass = (p, to, tex, pix) => { gl.bindFramebuffer(gl.FRAMEBUFFER, to.f); gl.viewport(to.x || 0, to.y || 0, to.w, to.h); gl.useProgram(p.p); let n = 0; for (const [k, t] of Object.entries(tex)) { gl.activeTexture(gl.TEXTURE0 + n); gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform1i(p.u[k], n++); } if (p.u.uPix) gl.uniform2f(p.u.uPix, pix[0], pix[1]); };
  return {
    // source: a texture with the picture; left out, the canvas is copied. steady 0 to .9, paint 0 to 1, glow 0 to 1, haze 0 to .5, film 0 to 1
    apply({ width: w, height: h, source, steady: keep = .80, paint = .55, glow = .4, from = .52, haze = .10, hazeColor = [.74, .62, .52], film: amount = 1 }) {
      const fb = gl.getParameter(gl.FRAMEBUFFER_BINDING), vp = gl.getParameter(gl.VIEWPORT); fit(w, h, !!source); gl.bindVertexArray(va); for (const c of [gl.DEPTH_TEST, gl.BLEND, gl.CULL_FACE, gl.SCISSOR_TEST, gl.STENCIL_TEST]) gl.disable(c); gl.colorMask(true, true, true, true);
      if (!source) { gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, copy.t); gl.copyTexSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 0, 0, w, h); }
      const now = past[turn], old = past[turn ^= 1], tri = () => gl.drawArrays(gl.TRIANGLES, 0, 3); pass(steady, now, { uNow: source || copy.t, uOld: old.t }, [1 / w, 1 / h]); gl.uniform1f(steady.u.uPaint, paint); gl.uniform1f(steady.u.uKeep, fresh ? 0 : keep); tri(); fresh = false;
      let s = now; mips.forEach((m, i) => { pass(down, m, { uS: s.t }, [1 / s.w, 1 / s.h]); gl.uniform1f(down.u.uFrom, i ? 0 : from); tri(); s = m; });
      // wide glow stays in the smallest but one, narrow glow climbs back up; each step adds to what is there
      gl.enable(gl.BLEND); gl.blendColor(0, 0, 0, .55); for (let i = LEVELS - 1; i > 0; i--) { pass(up, mips[i - 1], { uS: mips[i].t }, [1 / mips[i].w, 1 / mips[i].h]); gl.blendFunc(gl.CONSTANT_ALPHA, gl.ONE_MINUS_CONSTANT_ALPHA); tri(); } gl.disable(gl.BLEND);
      pass(film, { f: fb, x: vp[0], y: vp[1], w: vp[2], h: vp[3] }, { uS: now.t, uB: mips[1].t, uW: mips[3].t }, [1 / w, 1 / h]); gl.uniform1f(film.u.uGlow, glow); gl.uniform1f(film.u.uHaze, haze); gl.uniform1f(film.u.uFilm, amount); gl.uniform3fv(film.u.uHazeC, hazeColor); tri(); gl.bindVertexArray(null); gl.useProgram(null); gl.activeTexture(gl.TEXTURE0);
    },
    reset() { fresh = true; },
  };
}
