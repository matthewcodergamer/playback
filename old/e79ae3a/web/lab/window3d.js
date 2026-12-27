// The window scene as a real 3D place: a modelled room, captured detail, Lucia as an animated figure, a living yard and one sun for all of them.
// Room axes: x right along the window wall, y up, z from the glass into the room. The main game does not load this file.
const $ = (q) => document.querySelector(q), Q = new URLSearchParams(location.search), D2R = Math.PI / 180;
const cv = $('#view'), DIR = new URL('w3d/', import.meta.url);
const fail = (m) => { const e = $('#err'); e.textContent = m; e.hidden = false; $('#load').classList.add('done'); };
const gl = cv.getContext('webgl2', { antialias: false, alpha: false, depth: false, powerPreference: 'high-performance', preserveDrawingBuffer: Q.has('shot') });
const on = { detail: true, cell: true, figure: true, yard: true, sun: true, clay: false };

// ------------------------------------------------------------------ small maths
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const norm = (a) => { const l = Math.hypot(...a) || 1; return a.map((v) => v / l); }, clamp = (v, a, b) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t;
const HEAD = [-1.32, 1.33, 4.81], FOV_Y = 49;            // where her head is; the recorded camera's opening angle
const FLOOR = -16.4, TALL = 11;                             // the cell's floor; room units in a metre

// ------------------------------------------------------------------ shaders
const HEADER = '#version 300 es\nprecision highp float;precision highp int;precision highp sampler2D;precision highp usampler2D;\n';
const prog = (v, f, name) => {
  const p = gl.createProgram();
  for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const o = gl.createShader(t); gl.shaderSource(o, HEADER + s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(name + ': ' + gl.getShaderInfoLog(o)); gl.attachShader(p, o); }
  gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(name + ': ' + gl.getProgramInfoLog(p));
  const u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(p, i).name.replace('[0]', ''); u[a] = gl.getUniformLocation(p, a); }
  return { p, u };
};
const CAM = 'uniform mat3 uR;uniform vec3 uC;uniform vec4 uP;vec4 proj(vec3 w){vec3 v=uR*(w-uC);const float n=.1,f=700.;return vec4(v.x*uP.x,v.y*uP.y,(f+n)/(f-n)*v.z-2.*f*n/(f-n),v.z);}\n';
const S = {
  cell: [CAM + 'layout(location=0)in vec4 aP;layout(location=1)in vec3 aN;layout(location=2)in vec2 aU;uniform vec3 uLo,uHi;uniform vec2 uFuzz;out vec2 vU;out vec3 vN,vW;flat out float vM;void main(){vec3 w=mix(uLo,uHi,aP.xyz);vU=aU;vN=aN;vM=floor(aP.w*16.+.5);if(uFuzz.x>0.)w+=normalize(aN)*uFuzz.x*uFuzz.y;w.y-=uFuzz.x*uFuzz.x*uFuzz.y*.7;vW=w;gl_Position=proj(w);}',
    `in vec2 vU;in vec3 vN,vW;flat in float vM;uniform sampler2D uT,uShare;uniform float uSun,uClay;uniform vec3 uC;uniform vec2 uFuzz;out vec4 o;
    float h2(vec2 p){p=fract(p*vec2(.1031,.1030));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.y);}float n2(vec2 x){vec2 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
    void main(){vec3 n=normalize(vN);vec3 an=abs(n);vec2 q=an.z>an.x&&an.z>an.y?vW.xy:an.y>an.x?vW.xz:vW.zy;float far=length(uC-vW);
      if(uFuzz.x>0.){ // one layer of the pile: little tufts that thin out towards their tips
        float sz=vM<1.5?.056:.05;vec2 g=mat2(.92,.39,-.39,.92)*q/sz+vec2(n2(q*5.),n2(q*5.+7.))*3.2;vec2 c=floor(g);float r=h2(c);vec2 d=fract(g)-.5-(vec2(h2(c+3.),h2(c+9.))-.5)*.5;float len=(.35+.65*r)*(.45+.75*n2(q*1.7));if(len<uFuzz.x||length(d)>.62*(1.-uFuzz.x*.75)||uClay>.5)discard;}
      if(uClay>.5){vec3 v=normalize(uC-vW);float k=.18+.62*max(dot(n,normalize(vec3(-.35,.75,.6))),0.)+.2*max(dot(n,v),0.);o=vec4(vec3(.86,.83,.8)*k,1);return;}
      vec3 c=texture(uT,vU).rgb;float s=texture(uShare,vU).r;
      // fine grain that a picture taken from across the room cannot hold; it fades in as you come close
      float near=clamp(1.-(far-5.)/20.,0.,1.);if(vM>.5&&near>0.){float a;if(vM<1.5)a=.34*(n2(q*13.)-.5)+.30*(n2(q*27.)-.5);else if(vM<2.5)a=.26*(n2(q*vec2(9.,30.))-.5)+.2*(n2(q*34.)-.5);else if(vM<3.5)a=.07*(n2(q*22.)-.5)+.06*(n2(q*4.)-.5);else if(vM<4.5)a=.10*(n2(q*17.)-.5)+.06*(n2(q*41.)-.5);else if(vM<5.5)a=.20*(n2(q*11.)-.5)+.16*(n2(q*29.)-.5);else a=.10*(sin(q.x*46.)*sin(q.y*46.))+.12*(n2(q*18.)-.5);c*=1.+a*near;}
      if(uFuzz.x>0.)c*=.80+.42*uFuzz.x;else if(uFuzz.y>0.)c*=.86;
      c*=mix(1.,uSun,s);o=vec4(c,1);}`],
  yard: [CAM + 'layout(location=0)in vec3 aP;layout(location=1)in vec2 aU;out vec2 vU;out vec3 vW;void main(){vU=aU;vW=aP;gl_Position=proj(aP);}',
    `in vec2 vU;in vec3 vW;uniform sampler2D uT;uniform vec3 uC,uGain;uniform float uSun,uClay;out vec4 o;
    float h(vec2 p){p=fract(p*vec2(.3183,.3678)+.1);p*=17.;return fract(p.x*p.y*(p.x+p.y));}float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
    void main(){vec2 g=(uC+(vW-uC)*(uC.z/(uC.z-vW.z))).xy;if(uClay>.5){float k=clamp(-vW.z/170.,0.,1.);vec2 q=fract(vU*vec2(36.,28.));float l=step(.93,max(q.x,q.y));o=vec4(mix(vec3(.75,.55,.4),vec3(.3,.35,.5),k)*(1.-.35*l),1);return;}
    float a=ns(g*7.),b=ns(g*7.+31.);vec2 w=(vec2(a,b)-.5)*.0022+(vec2(ns(g*17.+5.),ns(g*17.+77.))-.5)*.0016;vec3 c=texture(uT,vU+w).rgb*uGain;
    vec2 d=vec2(g.x*1.02+g.y,g.x*1.02-g.y)/.335;vec2 e=abs(fract(d)-.5);float px=fwidth(d.x)+1e-4;vec2 l=1.-smoothstep(vec2(.010),vec2(.010+px*1.),.5-e);float m=max(l.x,l.y)*clamp(.07/px,0.,1.);float lum=dot(c,vec3(.3,.55,.15));vec3 wire=mix(vec3(.86,.6,.33),c*.82,smoothstep(.45,.8,lum));c=mix(c,wire,m*mix(.34,.42,smoothstep(.45,.8,lum)));
    c*=mix(.42,1.,uSun);o=vec4(c,1);}`],
  detail: ['uniform mat3 uR;uniform vec3 uC;uniform vec4 uP;uniform vec2 uV;uniform usampler2D uD;uniform vec3 uSet;layout(location=0)in vec2 aQ;layout(location=1)in uint aI;out vec4 vK;out vec2 vQ;' +
    'void main(){gl_Position=vec4(2.,2.,2.,1.);ivec2 c=ivec2(int(aI&1023u)<<1,int(aI>>10));uvec4 a=texelFetch(uD,c,0),b=texelFetch(uD,c+ivec2(1,0),0);vec3 v=uR*(uintBitsToFloat(a.xyz)-uC);float z=v.z;if(z<.6)return;vec2 ce=vec2(v.x*uP.x,v.y*uP.y)/z;if(abs(ce.x)>1.25||abs(ce.y)>1.3)return;' +
    'vec2 u1=unpackHalf2x16(b.x),u2=unpackHalf2x16(b.y),u3=unpackHalf2x16(b.z);mat3 S=mat3(u1.x,u1.y,u2.x,u1.y,u2.y,u3.x,u2.x,u3.x,u3.y)/64.;S=uR*S*transpose(uR);vec2 f=uP.xy*uV*.5;mat3x2 J=mat3x2(f.x/z,0.,0.,f.y/z,-f.x*v.x/(z*z),-f.y*v.y/(z*z));mat2 s=J*S*transpose(J);s[0][0]+=.22;s[1][1]+=.22;' +
    'float m=(s[0][0]+s[1][1])*.5,r=length(vec2((s[0][0]-s[1][1])*.5,s[0][1]));float l1=m+r,l2=max(m-r,.05);vec2 e=normalize(vec2(s[0][1],l1-s[0][0])+vec2(1e-6,0.));vec2 A=min(sqrt(l1),300.)*e,B=min(sqrt(l2),300.)*vec2(e.y,-e.x);uint k=a.w;vK=vec4(float(k&255u),float((k>>8)&255u),float((k>>16)&255u),float(k>>24))/255.;vK.a*=smoothstep(1.4,3.6,z)*(b.w==0u?uSet.x:b.w==1u?uSet.y:uSet.z);if(vK.a<.012)return;vQ=aQ*2.9;vec2 p=ce+(vQ.x*A+vQ.y*B)/(uV*.5);const float n=.1,F=700.;float q=max(z-2.2,.12);gl_Position=vec4(p,(F+n)/(F-n)-2.*F*n/(F-n)/q,1.);}',
    'in vec4 vK;in vec2 vQ;uniform float uSun,uFade;out vec4 o;void main(){float e=dot(vQ,vQ);if(e>8.4)discard;float a=vK.a*exp(-.5*e)*uFade;vec3 c=vK.rgb;float w=clamp((c.r-c.b)*2.6,0.,1.);c*=mix(1.,uSun,w*.8+.1);o=vec4(c*a,a);}'],
  // her: a skinned figure. Each vertex follows up to four bones; this moment's bone matrices are three texels a bone
  her: [CAM + `layout(location=0)in vec3 aP;layout(location=1)in vec4 aN;layout(location=2)in vec2 aU;layout(location=3)in uvec4 aJ;layout(location=4)in vec4 aW;uniform sampler2D uPose;uniform vec3 uAt;uniform vec2 uFit;out vec2 vU;out vec3 vN,vW,vO;flat out int vM;
    void main(){vec4 x=vec4(0),y=vec4(0),z=vec4(0);for(int i=0;i<4;i++){int j=int(aJ[i]);x+=aW[i]*texelFetch(uPose,ivec2(0,j),0);y+=aW[i]*texelFetch(uPose,ivec2(1,j),0);z+=aW[i]*texelFetch(uPose,ivec2(2,j),0);}
    vec4 h=vec4(aP,1);vec3 p=vec3(dot(x,h),dot(y,h),dot(z,h)),n=vec3(dot(x.xyz,aN.xyz),dot(y.xyz,aN.xyz),dot(z.xyz,aN.xyz));
    vU=aU;vM=int(floor(aN.w*127.+.5));vO=aP;vN=n;vW=uAt+vec3(p.x,p.y-uFit.y,p.z)*uFit.x; // soles on the floor
    gl_Position=proj(vW);const float nr=.1,f=700.;float q=max(gl_Position.w-1.5,.12);gl_Position.z=((f+nr)/(f-nr)-2.*f*nr/(f-nr)/q)*gl_Position.w;}`,
    `in vec2 vU;in vec3 vN,vW,vO;flat in int vM;uniform sampler2D uFace,uIris;uniform vec3 uSkin,uC;uniform float uSun,uClay,uA;out vec4 o;
    float h3(vec3 p){p=fract(p*.3183+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
    void main(){if(fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)>uA)discard;vec3 n=normalize(vN),v=normalize(uC-vW);bool cloth=vM==3||vM==4;if(!gl_FrontFacing&&!cloth)n=-n; // parts of the head are wound inside out: light whichever side is seen
      vec3 c=vM==0?texture(uFace,vU).rgb:vM==1?texture(uIris,vU).rgb:vM==2?uSkin:vM==3?vec3(.80,.78,.73):vM==4?vec3(.72,.34,.12):vec3(.66,.64,.61);
      if(uClay>.5)c=vec3(.66,.56,.49);else if(vM>2){float fine=clamp(1.-(length(uC-vW)-8.)/18.,0.,1.);c*=1.+fine*.07*(n3(vO*vec3(260.,200.,260.))-.5)+.10*(n3(vO*vec3(18.,11.,18.))-.5);}
      if(!gl_FrontFacing&&cloth&&dot(n,v)<0.){n=-n;c*=.7;} // the inside of a sleeve or a collar
      vec3 L=normalize(vec3(.25,.3,-1.));float sun=max(dot(n,L),0.),rim=pow(1.-clamp(dot(n,v),0.,1.),3.)*clamp(dot(-v,L)+.6,0.,1.);
      vec3 k=vec3(.56,.47,.43)+.16*n.y+.10*max(n.x,0.)+vec3(.46,.33,.21)*sun*uSun;o=vec4(c*k+vec3(1.,.66,.38)*rim*.34*uSun*(uClay>.5?0.:1.),1);}`],
  air: ['out vec2 vP;void main(){vP=vec2((gl_VertexID<<1)&2,gl_VertexID&2)*2.-1.;gl_Position=vec4(vP,0,1);}',
    `in vec2 vP;uniform sampler2D uZ;uniform mat3 uR;uniform vec3 uC,uL;uniform vec4 uP;uniform vec2 uWin;uniform float uT,uOn;out vec4 o;
    float h(vec3 p){p=fract(p*.3183+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}float ns(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x),f.y),f.z);}
    float beam(vec3 a,vec3 r,float far,vec2 c,vec2 hs,out float mid){vec2 s=uL.xy/uL.z;vec2 p=a.xy-a.z*s-c,d=r.xy-r.z*s;vec2 k=1./(d+vec2(1e-5));vec2 t0=(-hs-p)*k,t1=(hs-p)*k,lo=min(t0,t1),hi=max(t0,t1);float A=max(max(lo.x,lo.y),0.),B=min(min(hi.x,hi.y),far);if(r.z>0.)A=max(A,-a.z/r.z);else B=min(B,-a.z/r.z);mid=(A+B)*.5;return max(B-A,0.);}
    void main(){float d=texture(uZ,vP*.5+.5).r;const float n=.1,f=700.;float z=2.*f*n/(f+n-(d*2.-1.)*(f-n));vec3 v=vec3(vP.x/uP.x,vP.y/uP.y,1.);float far=z*length(v);vec3 r=normalize(transpose(uR)*v);vec3 c=vec3(0);for(int i=0;i<3;i++){float m;float s=beam(uC,r,min(far,85.),vec2(float(i)*23.4,0.),uWin,m);if(s>0.){vec3 p=uC+r*m;float q=.55+.9*ns(p*.55+vec3(uT*.05,-uT*.03,uT*.02));float g=dot(r,-uL);float ph=.35+1.5*pow(max(g,0.),6.);c+=vec3(1.,.62,.33)*(1.-exp(-s*.0042*q))*ph*exp(-max(p.z,0.)*.018);}}
    vec3 t=uC+r*(uC.z/max(-r.z,1e-3));float veil=r.z<0.&&t.x==t.x?exp(-pow(max(abs(t.x)-uWin.x,0.)*.42,1.)-pow(max(abs(t.y)-uWin.y,0.)*.42,1.))*step(uC.z/max(-r.z,1e-3),far+2.):0.;c+=vec3(1.,.5,.2)*veil*.008;o=vec4(c*uOn,0);}`],
  dust: [CAM + 'uniform vec3 uL;uniform vec2 uWin;uniform float uT,uPx;out float vA;float h(float n){return fract(sin(n*91.345)*47453.5453);}void main(){float i=float(gl_VertexID);vec3 s=vec3(h(i),h(i+.37),h(i+.71));float z=.6+s.z*13.;vec2 w=(s.xy*2.-1.)*uWin*vec2(1.25,1.15);vec3 p=vec3(w+uL.xy/uL.z*z,z);p+=vec3(sin(uT*.11+i),sin(uT*.09+i*1.7)-.3*fract(uT*.02+s.x),cos(uT*.1+i*.6))*.55;vec2 g=p.xy-p.z*uL.xy/uL.z;float in_=smoothstep(uWin.x+.1,uWin.x-.5,abs(g.x))*smoothstep(uWin.y+.1,uWin.y-.5,abs(g.y));gl_Position=proj(p);float d=max(gl_Position.w,.1);gl_PointSize=clamp(uPx*(.5+h(i+.9))*.024/d,1.,4.);vA=in_*(.35+.65*sin(uT*(.5+s.x)+i)*sin(uT*(.5+s.x)+i))*smoothstep(1.2,3.,d);}',
    'in float vA;out vec4 o;void main(){vec2 q=gl_PointCoord*2.-1.;float a=max(1.-dot(q,q),0.);o=vec4(vec3(1.,.72,.42)*a*vA*.3,0);}'],
  post: ['out vec2 vP;void main(){vP=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(vP*2.-1.,0,1);}',
    `in vec2 vP;uniform sampler2D uS;uniform vec2 uPix;uniform float uT,uClay;uniform vec3 uGainE;out vec4 o;
    float L(vec3 c){return dot(c,vec3(.3,.59,.11));}
    void main(){vec3 m=texture(uS,vP).rgb;vec3 a=texture(uS,vP+uPix*vec2(-.5,-.5)).rgb,b=texture(uS,vP+uPix*vec2(.5,-.5)).rgb,c=texture(uS,vP+uPix*vec2(-.5,.5)).rgb,d=texture(uS,vP+uPix*vec2(.5,.5)).rgb;float la=L(a),lb=L(b),lc=L(c),ld=L(d),lm=L(m),mn=min(lm,min(min(la,lb),min(lc,ld))),mx=max(lm,max(max(la,lb),max(lc,ld)));
    if(mx-mn>max(.035,mx*.13)){vec2 g=vec2(-((la+lb)-(lc+ld)),(la+lc)-(lb+ld));g/=min(abs(g.x),abs(g.y))+max((la+lb+lc+ld)*.03,.008);g=clamp(g,-6.,6.)*uPix;vec3 A=.5*(texture(uS,vP+g*(-1./6.)).rgb+texture(uS,vP+g*(1./6.)).rgb),B=A*.5+.25*(texture(uS,vP-g*.5).rgb+texture(uS,vP+g*.5).rgb);float l=L(B);m=l<mn||l>mx?A:B;}
    if(uClay<.5){vec3 g=max(textureLod(uS,vP,3.).rgb-.5,0.)*.35+max(textureLod(uS,vP,4.5).rgb-.42,0.)*.5+max(textureLod(uS,vP,6.).rgb-.3,0.)*.55;m+=g*vec3(1.,.84,.66)*.10;float av=L(textureLod(uS,vec2(.5),12.).rgb);m*=uGainE*clamp(pow(.2/max(av,.04),.16),.94,1.16);}
    vec2 q=(vP-.5)*2.;float r2=q.x*q.x*.76+q.y*q.y*.24;m*=exp(.061*r2-.439*r2*r2);float n=fract(sin(dot(gl_FragCoord.xy+fract(uT)*61.,vec2(12.9898,78.233)))*43758.5453);m+=(n-.5)*.012;o=vec4(m,1);}`],
};

// ------------------------------------------------------------------ loading
let done = 0, total = 1; const tick = (n) => { done += n; $('#bar').style.width = Math.min(100, 100 * done / total) + '%'; };
const get = async (f, as) => { const r = await fetch(new URL(f, DIR)); if (!r.ok) throw new Error(`${f}: ${r.status}`); const b = await r[as](); tick(1); return b; };
const image = async (f, { mips = false } = {}) => {
  // a plain image element: Safari then hands over the colours exactly as they are in the file, also under soft edges
  const url = URL.createObjectURL(await get(f, 'blob')), b = new Image(); b.src = url; await b.decode(); const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, b); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mips ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); if (mips) { gl.generateMipmap(gl.TEXTURE_2D); const e = gl.getExtension('EXT_texture_filter_anisotropic'); if (e) gl.texParameterf(gl.TEXTURE_2D, e.TEXTURE_MAX_ANISOTROPY_EXT, 4); }
  URL.revokeObjectURL(url); return t;
};
const buffer = (d, t = gl.ARRAY_BUFFER, u = gl.STATIC_DRAW) => { const b = gl.createBuffer(); gl.bindBuffer(t, b); gl.bufferData(t, d, u); return b; };
const gridIndex = (nx, ny) => { const a = []; for (let y = 0; y < ny - 1; y++) for (let x = 0; x < nx - 1; x++) { const i = y * nx + x; a.push(i, i + 1, i + nx, i + 1, i + nx + 1, i + nx); } return new Uint16Array(a); };
const gridUV = (nx, ny) => { const a = new Float32Array(nx * ny * 2); for (let y = 0, k = 0; y < ny; y++) for (let x = 0; x < nx; x++) { a[k++] = x / (nx - 1); a[k++] = y / (ny - 1); } return a; };
const gridVao = (pos, nx, ny) => { const v = gl.createVertexArray(); gl.bindVertexArray(v); buffer(pos); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0); buffer(gridUV(nx, ny)); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 0, 0); const i = gridIndex(nx, ny); buffer(i, gl.ELEMENT_ARRAY_BUFFER); gl.bindVertexArray(null); return { v, n: i.length }; };

const SORTER = `let P,N;onmessage=(e)=>{const d=e.data;if(d.p){P=d.p;N=P.length/3;return}const[a,b,c]=d.f,z=new Float32Array(N);let lo=1e9,hi=-1e9;for(let i=0,j=0;i<N;i++,j+=3){const v=P[j]*a+P[j+1]*b+P[j+2]*c;z[i]=v;if(v<lo)lo=v;if(v>hi)hi=v}const K=65536,s=(K-1)/(hi-lo||1),n=new Uint32Array(K),k=new Uint16Array(N);for(let i=0;i<N;i++){k[i]=(hi-z[i])*s;n[k[i]]++}let t=0;for(let i=0;i<K;i++){const v=n[i];n[i]=t;t+=v}const o=d.b?new Uint32Array(d.b):new Uint32Array(N);for(let i=0;i<N;i++)o[n[k[i]]++]=i;postMessage(o.buffer,[o.buffer])}`;

const G = {}; let P = {}, J, rt = null;
async function load() {
  J = await (await fetch(new URL('scene.json', DIR))).json(); total = 11;
  const H = await (await fetch(new URL('her.json', DIR))).json();
  for (const k in S) P[k] = prog(...S[k], k);
  const [body, pose, cell, detail, yard, atlas, share, still, face, iris] = await Promise.all([get('her.bin', 'arrayBuffer'), get('her_pose.bin', 'arrayBuffer'), get('cell.bin', 'arrayBuffer'), get('detail.bin', 'arrayBuffer'), get('yard.bin', 'arrayBuffer'), image('atlas.webp', { mips: true }), image('share.webp'), image('yard.jpg'), image('her_face.webp', { mips: true }), image('her_iris.webp', { mips: true })]);
  { // modelled room
    const v = gl.createVertexArray(), vb = J.cell.verts * 16; gl.bindVertexArray(v); buffer(new Uint8Array(cell, 0, vb));
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.UNSIGNED_SHORT, true, 16, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.BYTE, true, 16, 8); gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 2, gl.UNSIGNED_SHORT, true, 16, 12); buffer(new Uint32Array(cell, vb, J.cell.index), gl.ELEMENT_ARRAY_BUFFER); gl.bindVertexArray(null); G.cell = { v, n: J.cell.index, atlas, share };
  }
  { // captured detail
    const N = J.detail.count, f = new DataView(detail), pos = new Float32Array(N * 3), H = Math.ceil(N / 1024), d = new Uint32Array(2048 * H * 4);
    for (let i = 0; i < N; i++) { const o = i * 28, k = ((i >> 10) * 2048 + ((i & 1023) << 1)) * 4; for (let j = 0; j < 3; j++) { pos[i * 3 + j] = f.getFloat32(o + j * 4, true); d[k + j] = f.getUint32(o + j * 4, true); d[k + 4 + j] = f.getUint32(o + 12 + j * 4, true); } d[k + 3] = f.getUint32(o + 24, true); d[k + 7] = i < J.detail.sets[0] ? 2 : i < J.detail.sets[0] + J.detail.sets[1] ? 1 : 0; }
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA32UI, 2048, H, 0, gl.RGBA_INTEGER, gl.UNSIGNED_INT, d); for (const q of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, q, gl.NEAREST);
    const v = gl.createVertexArray(); gl.bindVertexArray(v); buffer(new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1])); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); const ib = buffer(N * 4, gl.ARRAY_BUFFER, gl.DYNAMIC_DRAW); gl.enableVertexAttribArray(1); gl.vertexAttribIPointer(1, 1, gl.UNSIGNED_INT, 0, 0); gl.vertexAttribDivisor(1, 1); gl.bindVertexArray(null);
    const w = new Worker(URL.createObjectURL(new Blob([SORTER], { type: 'text/javascript' }))); w.postMessage({ p: pos }); G.detail = { v, t, ib, N, n: 0, w, busy: false, last: [9, 9, 9], spare: null };
    w.onmessage = (e) => { gl.bindBuffer(gl.ARRAY_BUFFER, ib); gl.bufferSubData(gl.ARRAY_BUFFER, 0, new Uint32Array(e.data)); G.detail.n = N; G.detail.busy = false; G.detail.spare = e.data; };
  }
  { // her
    const v = gl.createVertexArray(), n = H.verts * 32; gl.bindVertexArray(v); buffer(new Uint8Array(body, 0, n)); for (let i = 0; i < 5; i++) gl.enableVertexAttribArray(i);
    gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 32, 0); gl.vertexAttribPointer(1, 4, gl.BYTE, true, 32, 12); gl.vertexAttribPointer(2, 2, gl.UNSIGNED_SHORT, true, 32, 16); gl.vertexAttribIPointer(3, 4, gl.UNSIGNED_SHORT, 32, 20); gl.vertexAttribPointer(4, 4, gl.UNSIGNED_BYTE, true, 32, 28); buffer(new Uint32Array(body, n, H.index), gl.ELEMENT_ARRAY_BUFFER); gl.bindVertexArray(null);
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA32F, 3, H.joints); for (const q of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, q, gl.NEAREST);
    G.her = { ...H, v, t, face, iris, keys: new Int16Array(pose), now: new Float32Array(H.joints * 12) };
  }
  { const [nx, ny] = J.yard.grid; const v = gl.createVertexArray(), i = gridIndex(nx, ny); gl.bindVertexArray(v); buffer(new Float32Array(yard)); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 20, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 20, 12); buffer(i, gl.ELEMENT_ARRAY_BUFFER); gl.bindVertexArray(null);
    gl.bindTexture(gl.TEXTURE_2D, still); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.MIRRORED_REPEAT); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.MIRRORED_REPEAT); G.yard = { v, n: i.length, t: still, live: false };
    const m = document.createElement('video'); m.muted = true; m.loop = true; m.playsInline = true; m.setAttribute('muted', ''); m.preload = 'auto'; m.src = URL.createObjectURL(await get('yard.mp4', 'blob')); G.yard.m = m; const go = () => m.play().catch(() => {}); go(); addEventListener('pointerdown', go); m.addEventListener('playing', () => { G.yard.live = true; }); }
}
function targets(w, h) {
  if (rt && rt.w === w && rt.h === h) return; if (rt) { gl.deleteTexture(rt.c); gl.deleteTexture(rt.z); gl.deleteFramebuffer(rt.f); gl.deleteFramebuffer(rt.a); }
  const tex = (i, f, t, min) => { const o = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, o); gl.texImage2D(gl.TEXTURE_2D, 0, i, w, h, 0, f, t, null); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, min); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, min === gl.NEAREST ? gl.NEAREST : gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); return o; };
  const c = tex(gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, gl.LINEAR_MIPMAP_LINEAR), z = tex(gl.DEPTH_COMPONENT24, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT, gl.NEAREST), f = gl.createFramebuffer(), a = gl.createFramebuffer();
  gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, c, 0); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, z, 0);
  gl.bindFramebuffer(gl.FRAMEBUFFER, a); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, c, 0); rt = { w, h, c, z, f, a };
}

// ------------------------------------------------------------------ camera
const view = { free: false, az: 23.6, el: -6.5, dist: 8.5, c: [0, 0, 0], yaw: 0, pitch: 0 }, want = { az: 23.6, el: -6.5 };
const reach = (az, el) => 8.5 - 1.35 * clamp((az - 33) / 18, 0, 1) - .3 * clamp(-el / 14, 0, 1) * clamp((az - 33) / 18, 0, 1);   // the recorded camera comes closer on the bunk side
const followPose = (az, el, dist = reach(az, el)) => { const a = az * D2R, e = el * D2R; return { c: [HEAD[0] + dist * Math.sin(a) * Math.cos(e), HEAD[1] + dist * Math.sin(e), HEAD[2] + dist * Math.cos(a) * Math.cos(e)], yaw: 19.6 - az, pitch: clamp(-10.8 - el * 1.05, -30, 9) }; };   // the way the recorded camera keeps her a little left of the middle
const basis = (yaw, pitch) => { const u = J.up, y = yaw * D2R, p = pitch * D2R; let f = [Math.sin(y), 0, -Math.cos(y)]; f = norm(sub(f, u.map((v) => v * dot(f, u)))); const r = cross(f, u), F = norm(f.map((v, i) => v * Math.cos(p) + u[i] * Math.sin(p))), U = cross(r, F); return { r, U, F }; };
const ROOM = [-15.6, 66, -13, 13, 3, 62.4];
const solid = [[3.7, 19.3, 0, 25.7], [27, 42.6, 0, 25.6], [50.2, 65.8, 0, 25.5], [-17.3, -9.8, 12.2, 31.7], [1, 3.4, 42.8, 64.3], [-9.8, -4.6, 57, 64.3]];   // bunks, desk, partition, sink on the floor plan
const round = [[37.89, 43.82, 8.6], [30.14, 36.13, 2.9], [30.2, 51.63, 2.9], [45.99, 51.59, 2.9], [45.99, 36.1, 2.9], [HEAD[0], HEAD[2], 3.2]];   // table, its four seats, Lucia
const stand = (c, n) => { let [x, y, z] = n; x = clamp(x, ROOM[0], ROOM[1]); y = clamp(y, ROOM[2], ROOM[3]); z = clamp(z, ROOM[4], ROOM[5]); const hit = (X, Z) => solid.some(([a, b, d, e]) => X > a && X < b && Z > d && Z < e) || round.some(([a, b, r]) => Math.hypot(X - a, Z - b) < r); if (hit(x, z)) { if (!hit(c[0], z)) x = c[0]; else if (!hit(x, c[2])) z = c[2]; else { x = c[0]; z = c[2]; } } return [x, y, z]; };

// ------------------------------------------------------------------ drawing
let time = 0, sunK = 1;
// Lucia's movement: the model's two quiet standing loops, one after the other, each melting into the next. fixed: hold one moment (for pictures).
const her = { fixed: null }, FADE = .9, poseAt = (t) => { // the matrices of all her bones at this moment
  const m = G.her, { clips, fps, keys, now } = m, W = m.joints * 12, len = clips.map((n) => n / fps), period = len.reduce((a, b) => a + b - FADE, 0);
  const read = (c, at, w) => { const n = clips[c], f = ((at * fps) % n + n) % n, i = Math.floor(f), x = f - i, base = clips.slice(0, c).reduce((a, b) => a + b, 0), A = (base + i) * W, B = (base + (i + 1) % n) * W; for (let k = 0; k < W; k++) now[k] += w * mix(keys[A + k], keys[B + k], x) / (k % 4 === 3 ? 8192 : 16384); };
  let u = ((t % period) + period) % period, c = 0; while (u >= len[c] - FADE) u -= len[c++] - FADE; now.fill(0);
  // the first FADE seconds of a loop still hold the end of the one before it
  if (u < FADE && t >= FADE) { const p = (c + clips.length - 1) % clips.length, k = u / FADE, s = k * k * (3 - 2 * k); read(p, len[p] - FADE + u, 1 - s); read(c, u, s); } else read(c, u, 1);
  return now; };
const EXPO = [[-29, 1.03, 1.06, 1.04], [-4, 1.07, 1.12, 1.08], [16, .98, 1.04, 1.0], [34, .92, .86, .78], [48, .85, .74, .71]];   // measured in the recordings by direction of view
// the game opens its exposure away from the bright window: 1 there, 1.5 towards the room, and cooler light far inside (measured the same way)
const exposure = () => { const y = Math.abs(((view.yaw + 540) % 360) - 180), away = clamp((y - 55) / 40, 0, 1), deep = clamp((view.c[2] - 17) / 15, 0, 1), side = clamp((y - 40) / 45, 0, 1), n = [1 + .55 * away, 1 + .45 * away, 1 + .38 * away], d = [mix(1.27, 1.47, side), mix(1.04, 1.28, side), mix(.82, 1.02, side)]; return n.map((v, i) => mix(v, d[i], deep)); };
const yardGain = (y) => { y = ((y + 540) % 360) - 180; let i = 0; while (i < EXPO.length - 2 && EXPO[i + 1][0] < y) i++; const [p, q] = [EXPO[i], EXPO[i + 1]], t = clamp((y - p[0]) / (q[0] - p[0]), 0, 1); return [1, 2, 3].map((k) => mix(p[k], q[k], t)); };
function draw(w, h) {
  targets(w, h); const { r, U, F } = basis(view.yaw, view.pitch), C = view.c, R = new Float32Array([r[0], U[0], F[0], r[1], U[1], F[1], r[2], U[2], F[2]]);
  const asp = w / h, fy = 1 / Math.tan(FOV_Y * D2R / 2) * (asp < 1.4 ? 1 : clamp(asp / 1.7778, 1, 1.12)), pr = [fy / asp, fy, 0, 0], sun = [J.sun[0] * D2R, J.sun[1] * D2R], Ld = [-Math.sin(sun[0]) * Math.cos(sun[1]), -Math.sin(sun[1]), Math.cos(sun[0]) * Math.cos(sun[1])];
  const live = on.sun ? 1 + .035 * Math.sin(time * .31) + .02 * Math.sin(time * .83 + 1) : .2; sunK += (live - sunK) * .08; const clay = on.clay ? 1 : 0;
  const cam = (p) => { gl.useProgram(p.p); gl.uniformMatrix3fv(p.u.uR, false, R); gl.uniform3fv(p.u.uC, C); gl.uniform4fv(p.u.uP, pr); if (p.u.uSun) gl.uniform1f(p.u.uSun, sunK); if (p.u.uClay) gl.uniform1f(p.u.uClay, clay); if (p.u.uT) gl.uniform1f(p.u.uT, time); };
  const bind = (n, t) => { gl.activeTexture(gl.TEXTURE0 + n); gl.bindTexture(gl.TEXTURE_2D, t); };
  gl.bindFramebuffer(gl.FRAMEBUFFER, rt.f); gl.viewport(0, 0, w, h); gl.depthMask(true); gl.clearColor(...(on.probe ? [1, 0, 1, 1] : on.yard ? [.93 * sunK, .8 * sunK, .72 * sunK, 1] : [.05, .045, .06, 1])); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.disable(gl.BLEND);
  if (on.yard) { const p = P.yard; gl.useProgram(p.p); bind(0, G.yard.t); if (G.yard.live && G.yard.m.readyState > 1 && G.yard.m.currentTime !== G.yard.at) { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, G.yard.m); G.yard.at = G.yard.m.currentTime; } gl.uniformMatrix3fv(p.u.uR, false, R); gl.uniform3fv(p.u.uC, C); gl.uniform4fv(p.u.uP, pr); gl.uniform1f(p.u.uSun, sunK); gl.uniform1f(p.u.uClay, clay); gl.uniform1i(p.u.uT, 0); gl.uniform3fv(p.u.uGain, yardGain(view.yaw)); gl.bindVertexArray(G.yard.v); gl.drawElements(gl.TRIANGLES, G.yard.n, gl.UNSIGNED_SHORT, 0); }
  if (on.cell) { const p = P.cell; gl.useProgram(p.p); bind(0, G.cell.atlas); bind(1, G.cell.share); gl.uniformMatrix3fv(p.u.uR, false, R); gl.uniform3fv(p.u.uC, C); gl.uniform4fv(p.u.uP, pr); gl.uniform1f(p.u.uSun, sunK); gl.uniform1f(p.u.uClay, clay); gl.uniform1i(p.u.uT, 0); gl.uniform1i(p.u.uShare, 1); gl.uniform3fv(p.u.uLo, J.cell.lo); gl.uniform3fv(p.u.uHi, J.cell.hi); gl.bindVertexArray(G.cell.v);
    const [plain, wool, terry] = J.cell.fuzz; gl.uniform2f(p.u.uFuzz, 0, 0); gl.drawElements(gl.TRIANGLES, plain, gl.UNSIGNED_INT, 0); gl.uniform2f(p.u.uFuzz, 0, 1); gl.drawElements(gl.TRIANGLES, wool + terry, gl.UNSIGNED_INT, plain * 4);
    if (on.fuzz !== false && !clay) for (let i = 1, k = scale < .8 ? 4 : 7; i <= k; i++) { gl.uniform2f(p.u.uFuzz, i / k, .095); gl.drawElements(gl.TRIANGLES, terry, gl.UNSIGNED_INT, (plain + wool) * 4); if (i % 2) { gl.uniform2f(p.u.uFuzz, i / k, .06); gl.drawElements(gl.TRIANGLES, wool, gl.UNSIGNED_INT, plain * 4); } } }
  const show = clamp((Math.hypot(C[0] - HEAD[0], (C[1] - HEAD[1]) * .5, C[2] - HEAD[2]) - 2) / 1.2, 0, 1); G.show = show; // solid from every side; she only thins out if the camera is about to go through her 
  if (on.figure && show > .01) { const m = G.her, p = P.her; cam(p); bind(0, m.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 3, m.joints, gl.RGBA, gl.FLOAT, poseAt(her.fixed ?? time)); bind(1, m.face); bind(2, m.iris);
    gl.uniform1i(p.u.uPose, 0); gl.uniform1i(p.u.uFace, 1); gl.uniform1i(p.u.uIris, 2); gl.uniform3f(p.u.uAt, HEAD[0], FLOOR, HEAD[2]); gl.uniform2f(p.u.uFit, TALL, m.ground); gl.uniform3fv(p.u.uSkin, m.skin); gl.uniform1f(p.u.uA, show); gl.bindVertexArray(m.v); gl.drawElements(gl.TRIANGLES, m.index, gl.UNSIGNED_INT, 0); }
  gl.depthMask(false); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  // the captured detail belongs to the corner at her window; further back it steps away and the model carries the room
  const h0 = clamp((17 - C[2]) / 4, 0, 1) * clamp((5.6 - C[0]) / 1.4, 0, 1) * clamp((C[1] + 5) / 2, 0, 1) * clamp((7 - C[1]) / 2, 0, 1); G.near = h0;
  if (on.detail && !clay && h0 > .01) {
    const d = G.detail, p = P.detail; if (!d.busy && dot(F, d.last) < .99985) { d.busy = true; d.last = F; const b = d.spare; d.spare = null; d.w.postMessage({ f: F, b }, b ? [b] : []); }
    if (d.n) { cam(p); gl.uniform2f(p.u.uV, w, h); gl.uniform1f(p.u.uFade, 1); gl.uniform3f(p.u.uSet, h0, 0, 0); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, d.t); gl.uniform1i(p.u.uD, 0); gl.bindVertexArray(d.v); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, d.n); }
  }
  if (!clay && sunK > .25) {
    const win = J.window; if (on.sun) { const p = P.dust; cam(p); gl.uniform3fv(p.u.uL, Ld); gl.uniform2fv(p.u.uWin, win); gl.uniform1f(p.u.uPx, h * fy * .5); gl.blendFunc(gl.ONE, gl.ONE); gl.bindVertexArray(null); gl.drawArrays(gl.POINTS, 0, 260); }
    gl.bindFramebuffer(gl.FRAMEBUFFER, rt.a); gl.disable(gl.DEPTH_TEST); const p = P.air; gl.useProgram(p.p); bind(0, rt.z); gl.uniform1i(p.u.uZ, 0); gl.uniformMatrix3fv(p.u.uR, false, R); gl.uniform3fv(p.u.uC, C); gl.uniform4fv(p.u.uP, pr); gl.uniform3fv(p.u.uL, Ld); gl.uniform2fv(p.u.uWin, win); gl.uniform1f(p.u.uT, time); gl.uniform1f(p.u.uOn, clamp((sunK - .25) / .7, 0, 1.1)); gl.blendFunc(gl.ONE, gl.ONE); gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, cv.width, cv.height); bind(0, rt.c); gl.generateMipmap(gl.TEXTURE_2D); const p = P.post; gl.useProgram(p.p); gl.uniform1i(p.u.uS, 0); gl.uniform2f(p.u.uPix, 1 / w, 1 / h); gl.uniform1f(p.u.uT, time); gl.uniform1f(p.u.uClay, clay); gl.uniform3fv(p.u.uGainE, exposure()); gl.bindVertexArray(null); gl.drawArrays(gl.TRIANGLES, 0, 3);
}

// ------------------------------------------------------------------ controls: two sticks, mouse drag, keys
const st = { move: [0, 0], look: [0, 0] }, keys = {};
for (const id of ['move', 'look']) {
  const el = $('#' + id), nub = el.querySelector('i'); let pid = null; const set = (x, y) => { st[id] = [x, y]; nub.style.transform = `translate(${x * 34}px,${y * 34}px)`; };
  const at = (e) => { const b = el.getBoundingClientRect(); let x = (e.clientX - b.left - b.width / 2) / 44, y = (e.clientY - b.top - b.height / 2) / 44; const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; } set(x, y); };
  el.addEventListener('pointerdown', (e) => { pid = e.pointerId; el.setPointerCapture(pid); at(e); e.preventDefault(); }); el.addEventListener('pointermove', (e) => { if (e.pointerId === pid) at(e); }); for (const n of ['pointerup', 'pointercancel']) el.addEventListener(n, (e) => { if (e.pointerId === pid) { pid = null; set(0, 0); } });
}
{ let pid = null, lx, ly; cv.addEventListener('pointerdown', (e) => { pid = e.pointerId; lx = e.clientX; ly = e.clientY; cv.setPointerCapture(pid); $('#layers').hidden = true; $('#layersBtn').setAttribute('aria-expanded', false); }); cv.addEventListener('pointermove', (e) => { if (e.pointerId !== pid) return; turn((e.clientX - lx) * .16, (e.clientY - ly) * .13); lx = e.clientX; ly = e.clientY; }); for (const n of ['pointerup', 'pointercancel']) cv.addEventListener(n, () => { pid = null; }); }
addEventListener('keydown', (e) => { keys[e.code] = 1; }); addEventListener('keyup', (e) => { keys[e.code] = 0; }); addEventListener('blur', () => { for (const k in keys) keys[k] = 0; });
document.addEventListener('contextmenu', (e) => e.preventDefault());
function turn(dx, dy) { if (view.free) { view.yaw += dx; view.pitch = clamp(view.pitch - dy, -70, 60); } else { want.az = clamp(want.az - dx, -30, 51); want.el = clamp(want.el + dy, -14, 13); } }
function setFree(f) { view.free = f; $('#mode').setAttribute('aria-pressed', f); $('#move').classList.toggle('off', !f); if (!f) { const a = Math.atan2(view.c[0] - HEAD[0], view.c[2] - HEAD[2]) / D2R; want.az = view.az = clamp(a, -30, 51); want.el = view.el = clamp(Math.asin(clamp((view.c[1] - HEAD[1]) / 8.4, -1, 1)) / D2R, -14, 13); } }
$('#mode').onclick = () => setFree(!view.free); $('#layersBtn').onclick = () => { const l = $('#layers'); l.hidden = !l.hidden; $('#layersBtn').setAttribute('aria-expanded', !l.hidden); };
$('#back').onclick = () => { location.href = '../'; }; $('#reset').onclick = () => { setFree(false); want.az = view.az = 23.6; want.el = view.el = -6.5; }; for (const c of document.querySelectorAll('[data-l]')) c.onchange = () => { on[c.dataset.l] = c.checked; };
function step(dt) {
  const k = (a, b) => (keys[a] ? 1 : 0) - (keys[b] ? 1 : 0), lx = st.look[0] + k('ArrowRight', 'ArrowLeft'), ly = st.look[1] + k('ArrowDown', 'ArrowUp'), mx = st.move[0] + k('KeyD', 'KeyA'), my = -st.move[1] + k('KeyW', 'KeyS'); const cu = (v) => v * Math.abs(v) ** .4;
  if (lx || ly) turn(cu(lx) * 75 * dt, cu(ly) * 52 * dt);
  if (view.free) { const { r, F } = basis(view.yaw, 0), s = 9.5 * dt, up = k('KeyE', 'KeyQ') * 6 * dt; if (mx || my || up) view.c = stand(view.c, [view.c[0] + (r[0] * mx + F[0] * my) * s, view.c[1] + up, view.c[2] + (r[2] * mx + F[2] * my) * s]); }
  else { const e = 1 - Math.exp(-dt * 11); view.az += (want.az - view.az) * e; view.el += (want.el - view.el) * e; const q = followPose(view.az, view.el); view.c = q.c; view.yaw = q.yaw + .12 * Math.sin(time * .5); view.pitch = q.pitch + .1 * Math.sin(time * .67 + 1); }
}

// ------------------------------------------------------------------ loop: the picture size follows what the phone manages
let scale = 1, last = 0, acc = 0, cnt = 0; const size = () => { const d = Math.min(devicePixelRatio || 1, 2), w = Math.round(innerWidth * d), h = Math.round(innerHeight * d); if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; } const m = Math.min(1, 1500 / w) * scale; return [Math.max(320, Math.round(w * m / 2) * 2), Math.max(180, Math.round(h * m / 2) * 2)]; };
function frame(t) {
  requestAnimationFrame(frame); const dt = Math.min(.1, (t - last) / 1000 || .016); last = t; if (document.hidden) return; time += dt; step(dt); draw(...size()); acc += dt; cnt++;
  if (acc > 1) { const f = cnt / acc; acc = cnt = 0; if (f < 40 && scale > .5) scale = Math.max(.5, scale * .88); else if (f > 57 && scale < 1) scale = Math.min(1, scale * 1.05); $('#info').textContent = `${Math.round(f)} fps · ${rt.w}×${rt.h}`; }
}
if (!gl) fail('This browser cannot show the 3D scene (WebGL 2 is missing).');
else load().then(() => {
  $('#hud').hidden = false; $('#load').classList.add('done'); $('#reset').click();
  window.__lab = { her, poseAt, view, want, on, G, setFree, turn, still(o, w, h) { Object.assign(view, o); time = o.time ?? 0; sunK = on.sun ? 1 : .2; draw(w || cv.width, h || cv.height); }, ROOM, stand, project(p, w, h) { const { r, U, F } = basis(view.yaw, view.pitch), v = sub(p, view.c), z = dot(v, F), asp = w / h, fy = 1 / Math.tan(FOV_Y * D2R / 2) * (asp < 1.4 ? 1 : clamp(asp / 1.7778, 1, 1.12)); return [(dot(v, r) * fy / asp / z * .5 + .5) * w, (.5 - dot(v, U) * fy / z * .5) * h, z]; }, follow(az, el) { Object.assign(view, followPose(az, el), { az, el }); }, fps: () => $('#info').textContent };
  if (Q.has('shot')) { size(); document.body.dataset.ready = 1; } else requestAnimationFrame(frame);
}).catch((e) => { console.error(e); fail('The scene could not be loaded. ' + e.message); });
cv.addEventListener('webglcontextlost', (e) => { e.preventDefault(); fail('The 3D view was closed by the phone. Reload the page to open it again.'); });
