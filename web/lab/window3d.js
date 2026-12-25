// The window scene as a real 3D place: a modelled room, fine detail, the character, a living yard and one sun for all of them.
// Room axes: x right along the window wall, y up, z from the glass into the room. The main game does not load this file.
import { makeHer, wrap } from './her.js';
import { LIGHT, FLESH, DARK, makeShade } from './skin.js';
import { CLOTH, LINEN, SUIT } from './suit.js';
import { makeCloth } from './cloth.js';
import { makeTail } from './tail.js';
import { LEVELS, makeQuality, settingsPanel } from './quality.js';
import * as hang from './hang.js';
import { GLSL as LIT, roomLight } from './light.js';
const $ = (q) => document.querySelector(q), Q = new URLSearchParams(location.search), D2R = Math.PI / 180;
const cv = $('#view'), DIR = new URL('w3d/', import.meta.url);
const fail = (m) => { const e = $('#err'); e.textContent = m; e.hidden = false; $('#load').classList.add('done'); };
const gl = cv.getContext('webgl2', { antialias: false, alpha: false, depth: false, powerPreference: 'high-performance', preserveDrawingBuffer: Q.has('shot') });
const on = { detail: true, cell: true, figure: true, yard: true, sun: true, clay: false, hair: Q.get('hair') !== '0' };       // ?hair=0: without her hair, for a very slow computer

// ------------------------------------------------------------------ small maths
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const norm = (a) => { const l = Math.hypot(...a) || 1; return a.map((v) => v / l); }, clamp = (v, a, b) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t;
const FLOOR = -16.4, TALL = 11;
const HEAD = [-1.32, 1.33, 4.81], FOV_Y = 49;            // where she stands; the recorded camera's opening angle

// ------------------------------------------------------------------ shaders
const HEADER = '#version 300 es\nprecision highp float;precision highp int;precision highp sampler2D;precision highp usampler2D;precision highp sampler2DShadow;\n';
const prog = (v, f, name) => {
  const p = gl.createProgram();
  for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const o = gl.createShader(t); gl.shaderSource(o, HEADER + s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(name + ': ' + gl.getShaderInfoLog(o)); gl.attachShader(p, o); }
  gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(name + ': ' + gl.getProgramInfoLog(p));
  const u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(p, i).name.replace('[0]', ''); u[a] = gl.getUniformLocation(p, a); }
  return { p, u };
};
const CAM = 'uniform mat3 uR;uniform vec3 uC;uniform vec4 uP;vec4 proj(vec3 w){vec3 v=uR*(w-uC);const float n=.1,f=700.;return vec4(v.x*uP.x,v.y*uP.y,(f+n)/(f-n)*v.z-2.*f*n/(f-n),v.z);}\n';
const S = {
  cell: [CAM + 'layout(location=0)in vec4 aP;layout(location=1)in vec4 aN;layout(location=2)in vec2 aU;uniform vec3 uLo,uHi;uniform vec2 uFuzz;uniform vec4 uHang[17];out vec2 vU;out vec3 vN,vW;flat out int vM;void main(){vec3 w=mix(uLo,uHi,aP.xyz);vU=aU;vN=aN.xyz;vM=int(aP.w*31.999+.004);int g=int(aN.w*127.+.5);if(g>0){vec4 q=uHang[g];float d=max(q.z-w.y,0.),e=mix(d,d*d*q.w,step(1e-4,q.w));w.xz+=q.xy*e;w.y+=.5*dot(q.xy,q.xy)*e;}if(uFuzz.x>0.){float up=1.-smoothstep(18.,25.,distance(w,uC));w+=normalize(aN.xyz)*(uFuzz.x*uFuzz.y*up-.08*step(up,0.));w.y-=uFuzz.x*uFuzz.x*uFuzz.y*.7*up;}vW=w;gl_Position=proj(w);}',
    `in vec2 vU;in vec3 vN,vW;flat in int vM;uniform sampler2D uT,uT1,uV;uniform float uSun,uClay;uniform vec3 uC;uniform vec2 uFuzz;uniform vec4 uWall[6];uniform vec2 uWallO[6];uniform vec4 uFar;uniform float uNear;uniform highp sampler2DShadow uFig;uniform vec3 uFx,uFy,uFz,uFo;uniform float uFon,uFr,uRich;out vec4 o;
    float h2(vec2 p){p=fract(p*vec2(.1031,.1030));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.y);}float n2(vec2 x){vec2 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
    // the lamp: two bright tubes behind a square grid that you look past at an angle
    vec3 lamp(vec3 p,vec3 r,float px){float x=mod(p.x+9.8+11.865,23.73)-11.865;vec2 s=r.xz/max(r.y,.06);vec2 q=vec2(x,p.z);const float k=.485;vec2 a=abs(fract(q/k)-.5),b=abs(fract((q+s*.30)/k)-.5);float w=clamp(px/k,.0,1.),g=smoothstep(.40-w*.5,.44+w*.5,max(a.x,a.y)),side=smoothstep(.36-w*.5,.46+w*.5,max(b.x,b.y));float u=q.x+s.x*.9,t=exp(-pow((abs(u)-2.15)/1.05,2.))*.5+.62;vec3 c=vec3(.93,.97,1.)*t*(1.-.38*side)*(1.-.45*g);return c*1.12;}
    // what a polished thing at p would show in direction r: the real walls, floor, ceiling and lamps of this room
    vec3 room(vec3 p,vec3 r,float lod){if(uRich<.5)return vec3(.11,.09,.085);vec3 iv=1./(r+vec3(1e-5)),t=max((vec3(-17.3,-16.4,.3)-p)*iv,(vec3(66.35,14.5,64.2)-p)*iv);float d=min(t.x,min(t.y,t.z));vec3 q=p+r*d;int i;vec2 c;if(d==t.y){i=r.y>0.?3:2;c=q.xz;}else if(d==t.x){i=r.x>0.?1:0;c=q.zy;}else{i=r.z>0.?5:4;c=q.xy;}vec4 w=uWall[i];vec2 v=vec2((c.x-w.x)*w.z,w.w>0.?(w.y-c.y)*w.z:(c.y-w.y)*w.z);vec2 e=vec2(exp2(lod)*.7);v=clamp(v,e,uWallO[i]-e);vec3 m=textureLod(uT1,(v+vec2(floor(abs(w.w)/8192.),mod(abs(w.w),8192.))-0.)/4096.,lod).rgb*1.25;
      if(i==3){float x=abs(mod(q.x+9.8+11.865,23.73)-11.865),z=abs(q.z-37.8),s=.25+exp2(lod)*.035;m=mix(m,vec3(1.05,1.1,1.15),smoothstep(4.9+s,4.9-s,x)*smoothstep(8.6+s,8.6-s,z));}return m;}
    vec3 outside(vec3 r,bool end){vec2 u;if(end){float t=(366.35-uC.x)/max(r.x,.02);vec2 p=uC.zy+r.zy*t;u=vec2((p.x+240.)/512.,clamp((90.-p.y)/170.,.004,.994)*.33203125);}else{float t=(-uFar.w-uC.z)/min(r.z,-.02);vec2 p=uC.xy+r.xy*t;u=vec2((p.x-uFar.x)*uFar.z/2048.,(1030.+clamp((uFar.y-p.y)*uFar.z,0.,1010.))/2048.);}u.x=abs(mod(u.x+1.,2.)-1.);return texture(uV,u).rgb;}
    void main(){int code=vM;bool sb=(code&1)==1;int mt=code>>1;vec3 n=normalize(vN);if(!gl_FrontFacing&&mt==6)n=-n;vec3 an=abs(n);vec2 q=an.z>an.x&&an.z>an.y?vW.xy:an.y>an.x?vW.xz:vW.zy;vec3 v=uC-vW;float far=length(v);v/=far;
      vec2 dx=dFdx(vU),dy=dFdy(vU);float wp=length(fwidth(vW));
      if(uFuzz.x>0.){ // one layer of the pile: little tufts that thin out towards their tips
        float sz=mt==1?.050:.05;vec2 g=mat2(.92,.39,-.39,.92)*q/sz+vec2(n2(q*5.),n2(q*5.+7.))*3.2;vec2 c=floor(g);float r=h2(c);vec2 d=fract(g)-.5-(vec2(h2(c+3.),h2(c+9.))-.5)*.5;float len=(.35+.65*r)*(.45+.75*n2(q*1.7));if(len<uFuzz.x||length(d)>mix(.62*(1.-uFuzz.x*.75),.9,smoothstep(6.,15.,far))||uClay>.5)discard;if(far<4.&&r<(4.-far)*.6)discard;}
      if(uClay>.5){float k=.18+.62*max(dot(n,normalize(vec3(-.35,.75,.6))),0.)+.2*max(dot(n,v),0.);o=vec4(vec3(.86,.83,.8)*k,1);return;}
      vec3 r=reflect(-v,n);float nv=clamp(dot(n,v),0.,1.),fr=pow(1.-nv,5.);
      if(mt==11){o=vec4(lamp(vW,-v,wp),1);return;}
      if(mt==8){bool end=an.x>.5;if(!end&&vW.z<0.&&vW.x<9.&&h2(gl_FragCoord.xy)<uNear)discard; // close to the first window the living yard shows instead
        vec3 c=outside(-v,end);vec2 g=end?vW.zy:vW.xy;vec2 d=vec2(g.x*1.02+g.y,g.x*1.02-g.y)/.30;vec2 e=abs(fract(d)-.5);float px=fwidth(d.x)+1e-4;vec2 l=1.-smoothstep(vec2(.02),vec2(.02+px),.5-e);float m=max(l.x,l.y)*clamp(.10/px,0.,1.);c=mix(c,c*.72+vec3(.05,.025,.0),m*.5);c=c*mix(.45,1.,uSun)+room(vW,r,2.)*(.02+.35*fr);o=vec4(c,1);return;}
      if(mt==7){bool door=vW.x<28.;vec3 c;if(door){vec2 u=vec2((23.22-vW.x)/2.,(5.9-vW.y)/7.88);u.x=1.-u.x;c=texture(uV,vec2(300.+1.+u.x*83.,684.+1.+u.y*338.)/2048.).rgb;}else{vec3 p=vW-v*(2.6/max(-v.z,.2)*-1.);p=vW+(-v)*(2.6/max(abs(v.z),.25));vec2 u=vec2((p.x-32.)/10.8,(9.-p.y)/13.5);u.x=abs(mod(u.x+1.,2.)-1.);u.y=clamp(u.y,.01,.99);c=texture(uV,vec2(4.+1.+u.x*272.,684.+1.+u.y*338.)/2048.).rgb*.9;}
        c+=room(vW,r,1.2)*(door?vec3(.05):vec3(.30,.27,.26))*(door?.42+1.4*fr:.75+1.4*fr);o=vec4(c,1);return;}
      if(mt==9){vec2 sp=vec2(n2(q*3.),n2(q*3.+9.))-.5;vec3 m=room(vW,normalize(r+vec3(sp*.02,0.)),.6);float e=min(min(vW.x+9.78,-6.54-vW.x),min(vW.y+.06,4.28-vW.y)),rim=smoothstep(.55,0.,e)*n2(q*7.);o=vec4(m*vec3(.80,.72,.66)*(1.-.45*rim)+vec3(.012,.01,.009),1);return;}
      if(mt==10){vec3 w=normalize(n+.34*(vec3(n2(q*2.3+vW.z),n2(q*2.7+4.),n2(q*2.1+8.))-.5)+.2*(vec3(n2(q*7.),n2(q*8.+4.),n2(q*7.5+8.))-.5));vec3 rr=reflect(-v,w);vec3 m=room(vW,rr,1.6);float wn=max(rr.z*-1.,0.);m+=vec3(1.,.5,.2)*smoothstep(.55,.95,wn)*.5*uSun;o=vec4(m*.95+.03+.25*fr,1);return;}
      vec3 c=(sb?textureGrad(uT1,vU,dx,dy):textureGrad(uT,vU,dx,dy)).rgb*1.25;float lum=dot(c,vec3(.3,.55,.15)),s=smoothstep(.10,.32,c.r-c.b)*smoothstep(.35,.8,lum);
      // fine grain that a picture taken from across the room cannot hold; it fades in as you come close
      float near=clamp(1.-(far-3.)/13.,0.,1.);if(near>0.&&mt>0){float a;if(mt==1)a=.30*(n2(q*13.)-.5)+.26*(n2(q*27.)-.5);else if(mt==2)a=.22*(n2(q*vec2(9.,30.))-.5)+.2*(n2(q*34.)-.5);else if(mt==3||mt==13)a=.05*(n2(q*22.)-.5)+.05*(n2(q*6.)-.5);else if(mt==4)a=.07*(n2(q*17.)-.5)+.06*(n2(q*41.)-.5);else if(mt==5)a=.16*(n2(q*11.)-.5)+.14*(n2(q*29.)-.5);else if(mt==12)a=.05*(n2(q*vec2(60.,3.))-.5);else a=.08*(sin(q.x*46.)*sin(q.y*46.))+.10*(n2(q*18.)-.5);c*=1.+a*near;}
      float ff=smoothstep(6.,15.,far);if(uFuzz.x>0.)c*=mix(.84+.34*uFuzz.x,1.,ff);else if(uFuzz.y>0.)c*=mix(.92,1.,ff);
      if(uFon>.5&&s>.02){vec3 f=vW-uFo;float z=dot(f,uFz);vec2 p=vec2(dot(f,uFx),dot(f,uFy))/uFr;if(z>.6&&max(abs(p.x),abs(p.y))<1.){float a=0.,w=.0016+.00028*z;for(int i=0;i<5;i++){float t=float(i)*2.4;a+=texture(uFig,vec3((p*.5+.5+vec2(cos(t),sin(t))*w*sqrt(float(i)*.25))*vec2(.25,1.)+vec2(.5,0.),1.-1e-4));}c*=mix(1.,a*.2,s*.72);}}
      c*=mix(1.,uSun,s);
      // a sheen that moves with you: paint, floor and steel show the lamps and windows
      if(mt==5){float wet=smoothstep(.30,.10,lum)*.6+.4*n2(q*.55);vec3 m=room(vW,normalize(r+vec3(n2(q*2.)-.5,0.,n2(q*2.+5.)-.5)*.05),5.);c+=m*(.010+.30*fr)*wet;}
      else if(mt==3){vec3 m=room(vW,r,5.4);c+=m*.10*fr;}
      else if(mt==13){vec3 m=room(vW,r,4.6);c=c*.80+m*(.05+.55*fr);}
      else if(mt==12){vec3 m=room(vW,r,4.);c=c*.84+m*(.09+.22*fr);}
      o=vec4(c,1);}`],
  yard: [CAM + 'layout(location=0)in vec3 aP;layout(location=1)in vec2 aU;out vec2 vU;out vec3 vW;uniform vec3 uEye0;void main(){vU=aU;vec3 p=uC+normalize(aP-uEye0)*420.;vW=p;gl_Position=proj(p);}',
    `in vec2 vU;in vec3 vW;uniform sampler2D uT;uniform vec3 uC,uGain;uniform float uSun,uClay;out vec4 o;
    float h(vec2 p){p=fract(p*vec2(.3183,.3678)+.1);p*=17.;return fract(p.x*p.y*(p.x+p.y));}float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
    void main(){vec2 g=(uC+(vW-uC)*(uC.z/(uC.z-vW.z))).xy;if(uClay>.5){float k=clamp(-vW.z/170.,0.,1.);vec2 q=fract(vU*vec2(36.,28.));float l=step(.93,max(q.x,q.y));o=vec4(mix(vec3(.75,.55,.4),vec3(.3,.35,.5),k)*(1.-.35*l),1);return;}
    float a=ns(g*7.),b=ns(g*7.+31.);vec2 w=(vec2(a,b)-.5)*.0005;vec3 c=texture(uT,vU+w).rgb*uGain;
    vec2 d=vec2(g.x*1.02+g.y,g.x*1.02-g.y)/.335;vec2 e=abs(fract(d)-.5);float px=fwidth(d.x)+1e-4;vec2 l=1.-smoothstep(vec2(.010),vec2(.010+px*1.),.5-e);float m=max(l.x,l.y)*clamp(.07/px,0.,1.);float lum=dot(c,vec3(.3,.55,.15));vec3 wire=mix(vec3(.86,.6,.33),c*.82,smoothstep(.45,.8,lum));c=mix(c,wire,m*mix(.21,.24,smoothstep(.45,.8,lum)));
    c*=mix(.42,1.,uSun);o=vec4(c,1);}`],
  detail: ['uniform mat3 uR;uniform vec3 uC;uniform vec4 uP;uniform vec2 uV;uniform usampler2D uD;uniform vec3 uSet;layout(location=0)in vec2 aQ;layout(location=1)in uint aI;out vec4 vK;out vec2 vQ;' +
    'void main(){gl_Position=vec4(2.,2.,2.,1.);ivec2 c=ivec2(int(aI&1023u)<<1,int(aI>>10));uvec4 a=texelFetch(uD,c,0),b=texelFetch(uD,c+ivec2(1,0),0);vec3 v=uR*(uintBitsToFloat(a.xyz)-uC);float z=v.z;if(z<.6)return;vec2 ce=vec2(v.x*uP.x,v.y*uP.y)/z;if(abs(ce.x)>1.25||abs(ce.y)>1.3)return;' +
    'vec2 u1=unpackHalf2x16(b.x),u2=unpackHalf2x16(b.y),u3=unpackHalf2x16(b.z);mat3 S=mat3(u1.x,u1.y,u2.x,u1.y,u2.y,u3.x,u2.x,u3.x,u3.y)/64.;S=uR*S*transpose(uR);vec2 f=uP.xy*uV*.5;mat3x2 J=mat3x2(f.x/z,0.,0.,f.y/z,-f.x*v.x/(z*z),-f.y*v.y/(z*z));mat2 s=J*S*transpose(J);s[0][0]+=.22;s[1][1]+=.22;' +
    'float m=(s[0][0]+s[1][1])*.5,r=length(vec2((s[0][0]-s[1][1])*.5,s[0][1]));float l1=m+r,l2=max(m-r,.05);vec2 e=normalize(vec2(s[0][1],l1-s[0][0])+vec2(1e-6,0.));vec2 A=min(sqrt(l1),300.)*e,B=min(sqrt(l2),300.)*vec2(e.y,-e.x);uint k=a.w;vK=vec4(float(k&255u),float((k>>8)&255u),float((k>>16)&255u),float(k>>24))/255.;vK.a*=smoothstep(1.4,3.6,z)*(b.w==0u?uSet.x:b.w==1u?uSet.y:uSet.z);if(vK.a<.012)return;vQ=aQ*2.9;vec2 p=ce+(vQ.x*A+vQ.y*B)/(uV*.5);const float n=.1,F=700.;float q=max(z-2.2,.12);gl_Position=vec4(p,(F+n)/(F-n)-2.*F*n/(F-n)/q,1.);}',
    'in vec4 vK;in vec2 vQ;uniform float uSun,uFade;out vec4 o;void main(){float e=dot(vQ,vQ);if(e>8.4)discard;float a=vK.a*exp(-.5*e)*uFade;vec3 c=vK.rgb;float w=clamp((c.r-c.b)*2.6,0.,1.);c*=mix(1.,uSun,w*.8+.1);o=vec4(c*a,a);}'],
  // her: a skinned figure. Each vertex follows up to four bones; this moment's bone matrices are three texels a bone
  her: [CAM + `layout(location=0)in vec3 aP;layout(location=1)in vec4 aN;layout(location=2)in vec2 aU;layout(location=3)in uvec4 aJ;layout(location=4)in vec4 aW;uniform sampler2D uPose;uniform vec3 uAt;uniform vec2 uFit,uWay;out vec2 vU;out vec3 vN,vW,vO;flat out int vM;flat out mat3 vB;
    void main(){vec4 x=vec4(0),y=vec4(0),z=vec4(0);for(int i=0;i<4;i++){int j=int(aJ[i]);x+=aW[i]*texelFetch(uPose,ivec2(0,j),0);y+=aW[i]*texelFetch(uPose,ivec2(1,j),0);z+=aW[i]*texelFetch(uPose,ivec2(2,j),0);}
    vec4 h=vec4(aP,1);vec3 p=vec3(dot(x,h),dot(y,h),dot(z,h)),n=vec3(dot(x.xyz,aN.xyz),dot(y.xyz,aN.xyz),dot(z.xyz,aN.xyz));
    vU=aU;vM=int(floor(aN.w*127.+.5));vO=aP;mat3 way=mat3(uWay.x,0,uWay.y,0,1,0,-uWay.y,0,uWay.x);vB=way*transpose(mat3(x.xyz,y.xyz,z.xyz));vN=way*n;vW=uAt+way*vec3(p.x,p.y-uFit.y,p.z)*uFit.x; // soles on the floor, facing the way she goes
    gl_Position=proj(vW);const float nr=.1,f=700.;float q=max(gl_Position.w-1.5,.12);gl_Position.z=((f+nr)/(f-nr)-2.*f*nr/(f-nr)/q)*gl_Position.w;}`,
    `in vec2 vU;in vec3 vN,vW,vO;flat in int vM;flat in mat3 vB;uniform sampler2D uFace,uIris;uniform vec3 uSkin,uC;uniform float uSun,uClay,uA,uDeep;uniform vec3 uLid;out vec4 o;
    float h3(vec3 p){p=fract(p*.3183+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
    ${LIGHT}${FLESH}${CLOTH}${LINEN}
    void main(){if(fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)>uA)discard;vec3 n=normalize(vN),v=normalize(uC-vW);if(!gl_FrontFacing)n=-n; // parts of the head are wound inside out: light whichever side is seen
      if(uClay<.5){bool inside=!gl_FrontFacing;o=vec4(show(vM==1?eyeLight(vU,vO,v,vW,vB):vM==0?faceLight(vU,n,v,vO,vW,lin(uSkin)):vM==2?bodyLight(lin(uSkin),n,v,vO,vW,vB):vM==3?teeLight(vU,vO,n,v,vW,inside):clogLight(vO,n,v,vW,inside)),1);return;}
      vec3 k=mix(vec3(.56,.47,.43),vec3(.44,.51,.60),uDeep)+.16*n.y+vec3(.46,.33,.21)*max(dot(n,uL),0.)*uSun*(1.-.88*uDeep);o=vec4(vec3(.66,.56,.49)*k,1);}`],
  suit: SUIT(CAM, LIGHT), // the inmate suit: cloth.js hangs it, suit.js draws it
  dark: DARK, // her shadow, and that of her clothes
  darkSuit: ['layout(location=0)in vec3 aW;uniform vec3 uMid;uniform mat3 uView;uniform float uRad,uFloor;void main(){vec3 d=(vec3(0,uFloor,0)+aW*11.-uMid)*uView/uRad;gl_Position=vec4(d.xy,-d.z*.5,1);}', 'void main(){}'],
  // her brows, lashes and the wet edge of her lids: every hair a ribbon turned to the camera, riding the head bone. A hair thinner than a dot of the picture
  // is drawn a dot wide and as faint as it is thin, so that it does not flicker or vanish
  hair: [CAM + `layout(location=0)in vec3 aP;layout(location=1)in vec4 aD;layout(location=2)in vec4 aK;uniform sampler2D uPose;uniform int uJoint;uniform vec3 uAt,uL;uniform vec2 uFit,uWay;uniform float uPx,uSun,uDeep,uA;out vec4 vC;
    void main(){vec4 x=texelFetch(uPose,ivec2(0,uJoint),0),y=texelFetch(uPose,ivec2(1,uJoint),0),z=texelFetch(uPose,ivec2(2,uJoint),0),h=vec4(aP,1);mat3 way=mat3(uWay.x,0,uWay.y,0,1,0,-uWay.y,0,uWay.x);
    vec3 p=vec3(dot(x,h),dot(y,h),dot(z,h)),w=uAt+way*vec3(p.x,p.y-uFit.y,p.z)*uFit.x,t=normalize(way*vec3(dot(x.xyz,aD.xyz),dot(y.xyz,aD.xyz),dot(z.xyz,aD.xyz))),n=normalize(way*vec3(x.z,y.z,z.z)),v=normalize(uC-w);
    float far=max((uR*(w-uC)).z,.2),half_=aK.x*1e-6*uFit.x,least=.55*far/uPx,drawn=max(half_,least);vec3 side=cross(t,v);side/=max(length(side),1e-4);w+=side*aD.w*drawn;
    int kind=int(aK.w+.5);vec3 base=kind==0?vec3(.205,.146,.120):kind==4?vec3(.19,.115,.075):kind==2?vec3(.86,.70,.66):vec3(.024,.015,.013);
    vec3 k=mix(vec3(.56,.47,.43),vec3(.44,.51,.60),uDeep)+vec3(.46,.33,.21)*max(dot(n,uL),0.)*uSun*(1.-.88*uDeep);vec3 c=base*k;
    if(kind!=2&&kind!=3){float th=dot(t,normalize(uL+v));c+=vec3(.20,.12,.07)*pow(max(1.-th*th,0.),40.)*smoothstep(-.12,.35,dot(n,uL))*uSun*(1.-.85*uDeep)*(kind==1?.30:.60);} // the streak of light across hair
    float a=clamp(half_/drawn,0.,1.)*(aK.y/255.)*uA*(kind==2?.34:1.);vC=vec4(c*a,a);
    gl_Position=proj(w);const float nr=.1,f=700.;float q=max(gl_Position.w-1.506,.114);gl_Position.z=((f+nr)/(f-nr)-2.*f*nr/(f-nr)/q)*gl_Position.w;}`,
    'in vec4 vC;out vec4 o;void main(){o=vC;}'],
  // the soft dark patch under her and under each shoe, lighter as the shoe lifts
  shade: [CAM + 'uniform vec3 uO;out vec2 vP;void main(){vP=(vec2(gl_VertexID&1,gl_VertexID>>1)*2.-1.)*5.5;gl_Position=proj(vec3(uO.x+vP.x,-16.31,uO.z+vP.y));}',
    'in vec2 vP;uniform vec3 uO,uF[2];uniform vec2 uHd;uniform float uA;out vec4 o;void main(){float s=.40*exp(-dot(vP,vP)/6.5);for(int i=0;i<2;i++){vec2 d=vP+uO.xz-uF[i].xy;d=vec2(d.x*uHd.x-d.y*uHd.y,d.x*uHd.y+d.y*uHd.x);float l=uF[i].z;s+=(.62*exp(-dot(d*vec2(1.25,.62),d*vec2(1.25,.62))/(.55+l*.9)))/(1.+l*1.6);}s*=smoothstep(5.4,3.2,length(vP));o=vec4(vec3(1.-min(s,.8)*uA*vec3(.92,.97,1.)),1);}'],
  air: ['out vec2 vP;void main(){vP=vec2((gl_VertexID<<1)&2,gl_VertexID&2)*2.-1.;gl_Position=vec4(vP,0,1);}',
    LIT + `in vec2 vP;uniform highp sampler2D uZ;uniform mat3 uR;uniform vec3 uC,uL;uniform vec4 uP;uniform vec2 uWin;uniform float uT,uOn,uSteps;out vec4 o;
    float h(vec3 p){p=fract(p*.3183+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}float ns(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x),f.y),f.z);}
    float beam(vec3 a,vec3 r,float far,vec2 c,vec2 hs,out float mid){vec2 s=uL.xy/uL.z;vec2 p=a.xy-a.z*s-c,d=r.xy-r.z*s;vec2 k=1./(d+vec2(1e-5));vec2 t0=(-hs-p)*k,t1=(hs-p)*k,lo=min(t0,t1),hi=max(t0,t1);float A=max(max(lo.x,lo.y),0.),B=min(min(hi.x,hi.y),far);if(r.z>0.)A=max(A,-a.z/r.z);else B=min(B,-a.z/r.z);mid=(A+B)*.5;return max(B-A,0.);}
    void main(){float d=texture(uZ,vP*.5+.5).r;const float n=.1,f=700.;float z=2.*f*n/(f+n-(d*2.-1.)*(f-n));vec3 v=vec3(vP.x/uP.x,vP.y/uP.y,1.);float far=z*length(v);vec3 r=normalize(transpose(uR)*v);vec3 c=vec3(0);for(int i=0;i<3;i++){float m;float s=beam(uC,r,min(far,85.),vec2(float(i)*23.075,0.),uWin,m);if(s>0.){vec3 p=uC+r*m;float j=rnd2(gl_FragCoord.xy)-.5,lit=0.;for(int k=0;k<int(uSteps);k++)lit+=roomSun1(uC+r*(m+s*((float(k)+.5+j)/uSteps-.5)));s*=lit/uSteps;float q=.55+.9*ns(p*.55+vec3(uT*.05,-uT*.03,uT*.02));float g=dot(r,-uL);float ph=.35+1.5*pow(max(g,0.),6.);c+=vec3(1.,.62,.33)*(1.-exp(-s*.0042*q))*ph*exp(-max(p.z,0.)*.018);}}
    vec3 t=uC+r*(uC.z/max(-r.z,1e-3));float veil=r.z<0.&&t.x==t.x?exp(-pow(max(abs(t.x)-uWin.x,0.)*.42,1.)-pow(max(abs(t.y)-uWin.y,0.)*.42,1.))*step(uC.z/max(-r.z,1e-3),far+2.):0.;c+=vec3(1.,.5,.2)*veil*.008;o=vec4(c*uOn,0);}`],
  dust: [CAM + 'uniform vec3 uL;uniform vec2 uWin;uniform float uT,uPx;out float vA;float h(float n){return fract(sin(n*91.345)*47453.5453);}void main(){float i=float(gl_VertexID);vec3 s=vec3(h(i),h(i+.37),h(i+.71));float z=.6+s.z*13.;vec2 w=(s.xy*2.-1.)*uWin*vec2(1.25,1.15);vec3 p=vec3(w+uL.xy/uL.z*z,z);p+=vec3(sin(uT*.11+i),sin(uT*.09+i*1.7)-.3*fract(uT*.02+s.x),cos(uT*.1+i*.6))*.55;vec2 g=p.xy-p.z*uL.xy/uL.z;float in_=smoothstep(uWin.x+.1,uWin.x-.5,abs(g.x))*smoothstep(uWin.y+.1,uWin.y-.5,abs(g.y));gl_Position=proj(p);float d=max(gl_Position.w,.1);gl_PointSize=clamp(uPx*(.5+h(i+.9))*.024/d,1.,4.);vA=in_*(.35+.65*sin(uT*(.5+s.x)+i)*sin(uT*(.5+s.x)+i))*smoothstep(1.2,3.,d);}',
    'in float vA;out vec4 o;void main(){vec2 q=gl_PointCoord*2.-1.;float a=max(1.-dot(q,q),0.);o=vec4(vec3(1.,.72,.42)*a*vA*.3,0);}'],
  // two last steps. post: smooths what the samples left jagged, brings back the crispness of a picture that is drawn smaller than it is shown, glow, brightness, contrast, dark corners.
  // Every look into the picture says which of its smaller copies it wants: left to itself a phone's graphics chip takes any copy it likes inside an `if`, and drew the picture's
  // average colour as a dashed line round everything
  post: ['out vec2 vP;void main(){vP=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(vP*2.-1.,0,1);}',
    `in vec2 vP;uniform sampler2D uS;uniform vec2 uPix,uCrisp;uniform float uClay;uniform vec3 uGainE;out vec4 o;
    float L(vec3 c){return dot(c,vec3(.3,.59,.11));}vec3 S(vec2 p){return textureLod(uS,p,0.).rgb;}
    void main(){vec3 m=S(vP),a=S(vP+uPix*vec2(-.5,-.5)),b=S(vP+uPix*vec2(.5,-.5)),c=S(vP+uPix*vec2(-.5,.5)),d=S(vP+uPix*vec2(.5,.5));float la=L(a),lb=L(b),lc=L(c),ld=L(d),lm=L(m),mn=min(lm,min(min(la,lb),min(lc,ld))),mx=max(lm,max(max(la,lb),max(lc,ld)));
    float edge=smoothstep(1.,1.6,(mx-mn)/max(.035,mx*uCrisp.y));vec3 soft=m;
    if(edge>0.){vec2 g=vec2(-((la+lb)-(lc+ld)),(la+lc)-(lb+ld));g/=min(abs(g.x),abs(g.y))+max((la+lb+lc+ld)*.03,.008);g=clamp(g,-6.,6.)*uPix;vec3 A=.5*(S(vP+g*(-1./6.))+S(vP+g*(1./6.))),B=A*.5+.25*(S(vP-g*.5)+S(vP+g*.5));float l=L(B);soft=l<mn||l>mx?A:B;}
    vec3 lo=min(m,min(min(a,b),min(c,d))),hi=max(m,max(max(a,b),max(c,d))),room=min(lo,1.-hi)/max(hi,1e-3);m=mix(clamp(m+(m-.25*(a+b+c+d))*uCrisp.x*sqrt(clamp(room,0.,1.)),lo-.02,hi+.02),soft,edge);
    if(uClay<.5){vec3 g=max(textureLod(uS,vP,3.).rgb-.5,0.)*.35+max(textureLod(uS,vP,4.5).rgb-.42,0.)*.5+max(textureLod(uS,vP,6.).rgb-.3,0.)*.55;m+=g*vec3(1.,.84,.66)*.10;m*=uGainE;m=mix(m,.72+.33*(1.-exp(-(m-.72)/.33)),step(.72,m));}
    if(uClay<.5){float y=max(L(m),1e-3),t=1.09*y-.035*(1.-exp(-y/.04));m=mix(m*(t/y),1.09*m-.035*(1.-exp(-m/.04)),.6);}vec2 q=(vP-.5)*2.;float r2=q.x*q.x*.76+q.y*q.y*.24;m*=exp(.061*r2-.439*r2*r2);o=vec4(m,1);}`],
  // show: the finished picture on the screen. Where it was drawn smaller, it is enlarged along the edges it holds instead of being smeared evenly
  // (the method is that of AMD FidelityFX Super Resolution 1, MIT licence, Copyright (c) 2021 Advanced Micro Devices, Inc.; written anew for this page)
  show: ['out vec2 vP;void main(){vP=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(vP*2.-1.,0,1);}',
    `in vec2 vP;uniform sampler2D uS;uniform vec2 uFrom;uniform float uT,uGrow;out vec4 o;
    vec3 P(ivec2 p){return texelFetch(uS,clamp(p,ivec2(0),ivec2(uFrom)-1),0).rgb;}float L(vec3 c){return c.g+.5*(c.r+c.b);}
    void way(inout vec2 dir,inout float len,float w,float up,float le,float c,float ri,float dn){vec2 d=vec2(ri-le,dn-up),m=max(abs(vec2(ri,dn)-c),abs(c-vec2(le,up)));dir+=d*w;vec2 s=clamp(abs(d)/max(m,vec2(1e-5)),0.,1.);len+=dot(s,s)*w;}
    vec2 D,Q;float K,Z,W=0.;vec3 C=vec3(0);void tap(vec2 q,vec3 c){vec2 v=vec2(dot(q,D),dot(q,vec2(-D.y,D.x)))*Q;float d=min(dot(v,v),Z),a=.4*d-1.,b=K*d-1.;a=1.5625*a*a-.5625;float w=a*b*b;C+=c*w;W+=w;}
    void main(){vec3 m;if(uGrow<.5)m=P(ivec2(gl_FragCoord.xy));else{
      vec2 p=vP*uFrom-.5,q=floor(p),f=p-q;ivec2 i=ivec2(q);vec3 b=P(i+ivec2(0,-1)),c=P(i+ivec2(1,-1)),e=P(i+ivec2(-1,0)),F=P(i),g=P(i+ivec2(1,0)),h=P(i+ivec2(2,0)),l=P(i+ivec2(-1,1)),j=P(i+ivec2(0,1)),k=P(i+ivec2(1,1)),r=P(i+ivec2(2,1)),n=P(i+ivec2(0,2)),s=P(i+ivec2(1,2));
      float B=L(b),c_=L(c),E=L(e),F_=L(F),G=L(g),H=L(h),I=L(l),J=L(j),k_=L(k),R=L(r),N=L(n),S=L(s),len=0.;vec2 dir=vec2(0);
      way(dir,len,(1.-f.x)*(1.-f.y),B,E,F_,G,J);way(dir,len,f.x*(1.-f.y),c_,F_,G,H,k_);way(dir,len,(1.-f.x)*f.y,F_,I,J,k_,N);way(dir,len,f.x*f.y,G,J,k_,R,S);
      float t=dot(dir,dir);D=t<3e-5?vec2(1,0):dir*inversesqrt(t);len=len*.5;len*=len;Q=vec2(1.+(1./max(abs(D.x),abs(D.y))-1.)*len,1.-.5*len);K=.5-.29*len;Z=1./K;
      tap(vec2(0,-1)-f,b);tap(vec2(1,-1)-f,c);tap(vec2(-1,0)-f,e);tap(-f,F);tap(vec2(1,0)-f,g);tap(vec2(2,0)-f,h);tap(vec2(-1,1)-f,l);tap(vec2(0,1)-f,j);tap(vec2(1,1)-f,k);tap(vec2(2,1)-f,r);tap(vec2(0,2)-f,n);tap(vec2(1,2)-f,s);
      m=clamp(C/W,min(min(F,g),min(j,k)),max(max(F,g),max(j,k)));}
    float n_=fract(sin(dot(gl_FragCoord.xy+fract(uT)*61.,vec2(12.9898,78.233)))*43758.5453);o=vec4(m+(n_-.5)*.012,1);}`],
};

// ------------------------------------------------------------------ loading
let done = 0, total = 1; const tick = (n) => { done += n; $('#bar').style.width = Math.min(100, 100 * done / total) + '%'; };
const get = async (f, as) => { const r = await fetch(new URL(f, DIR)); if (!r.ok) throw new Error(`${f}: ${r.status}`); const b = await r[as](); tick(1); return b; };
const image = async (f, { mips = false, tile = false } = {}) => {
  // a plain image element: Safari then hands over the colours exactly as they are in the file, also under soft edges
  const url = URL.createObjectURL(await get(f, 'blob')), b = new Image(); b.src = url; await b.decode(); const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, b); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  if (tile) for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, gl.REPEAT);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mips ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); if (mips) { gl.generateMipmap(gl.TEXTURE_2D); const e = gl.getExtension('EXT_texture_filter_anisotropic'); if (e) gl.texParameterf(gl.TEXTURE_2D, e.TEXTURE_MAX_ANISOTROPY_EXT, 4); }
  URL.revokeObjectURL(url); return t;
};
const buffer = (d, t = gl.ARRAY_BUFFER, u = gl.STATIC_DRAW) => { const b = gl.createBuffer(); gl.bindBuffer(t, b); gl.bufferData(t, d, u); return b; };
const gridIndex = (nx, ny) => { const a = []; for (let y = 0; y < ny - 1; y++) for (let x = 0; x < nx - 1; x++) { const i = y * nx + x; a.push(i, i + 1, i + nx, i + 1, i + nx + 1, i + nx); } return new Uint16Array(a); };
const gridUV = (nx, ny) => { const a = new Float32Array(nx * ny * 2); for (let y = 0, k = 0; y < ny; y++) for (let x = 0; x < nx; x++) { a[k++] = x / (nx - 1); a[k++] = y / (ny - 1); } return a; };
const gridVao = (pos, nx, ny) => { const v = gl.createVertexArray(); gl.bindVertexArray(v); buffer(pos); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0); buffer(gridUV(nx, ny)); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 0, 0); const i = gridIndex(nx, ny); buffer(i, gl.ELEMENT_ARRAY_BUFFER); gl.bindVertexArray(null); return { v, n: i.length }; };

const SORTER = `let P,N;onmessage=(e)=>{const d=e.data;if(d.p){P=d.p;N=P.length/3;return}const[a,b,c]=d.f,z=new Float32Array(N);let lo=1e9,hi=-1e9;for(let i=0,j=0;i<N;i++,j+=3){const v=P[j]*a+P[j+1]*b+P[j+2]*c;z[i]=v;if(v<lo)lo=v;if(v>hi)hi=v}const K=65536,s=(K-1)/(hi-lo||1),n=new Uint32Array(K),k=new Uint16Array(N);for(let i=0;i<N;i++){k[i]=(hi-z[i])*s;n[k[i]]++}let t=0;for(let i=0;i<K;i++){const v=n[i];n[i]=t;t+=v}const o=d.b?new Uint32Array(d.b):new Uint32Array(N);for(let i=0;i<N;i++)o[n[k[i]]++]=i;postMessage(o.buffer,[o.buffer])}`;

const G = {}; let P = {}, J, rt = null;
const setLevel = (l) => { fine = l; const m = G.her, most = gl.getParameter(gl.MAX_TEXTURE_SIZE) >= l.shade * 4 ? l.shade : 1024; if (m.shade.size !== most) { m.shade.free(); m.shade = makeShade(gl, most); } if (m.tail) Object.assign(m.tail.hair.S, { top: l.hair, full: !!l.full, fps: 32 }); if (rt) rt.w = 0; };
async function load() {
  J = await (await fetch(new URL('scene.json', DIR))).json(); total = on.hair ? 20 : 17; 
  const H = await (await fetch(new URL('her.json', DIR))).json();
  for (const k in S) P[k] = prog(...S[k], k);
  total += H.core; her = makeHer(H, (f) => get(f, 'arrayBuffer'), TALL, [HEAD[0], HEAD[2]], room); const moves = Promise.all(H.clips.slice(0, H.core).map((c, i) => her.load(i)));
  const [body, hair, cell, detail, yard, sheet0, sheet1, sight, still, face, iris, relief, pores, pattern, words, air] = await Promise.all([get('her.bin', 'arrayBuffer'), get('her_hair.bin', 'arrayBuffer'), get('cell.bin', 'arrayBuffer'), get('detail.bin', 'arrayBuffer'), get('yard.bin', 'arrayBuffer'), image('sheet0.webp', { mips: true }), image('sheet1.webp', { mips: true }), image('view.webp', { mips: true }), image('yard.jpg'), image('her_face.webp', { mips: true }), image('her_iris.webp', { mips: true }), image('her_relief.webp', { mips: true }), image('her_pores.webp', { mips: true, tile: true }), get('her_suit.bin', 'arrayBuffer'), image('her_words.webp', { mips: true }), get('light.bin', 'arrayBuffer')]); const tail = on.hair && await makeTail({ gl, prog, LIGHT, get: (f, as) => get('../../hair/' + f, as), fit: H.fit, solid: await get('her_fit.bin', 'arrayBuffer'), TALL, still: Q.has('shot') });
  hang.setup(J.hang);
  { // modelled room
    const v = gl.createVertexArray(), vb = J.cell.verts * 16; gl.bindVertexArray(v); buffer(new Uint8Array(cell, 0, vb));
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.UNSIGNED_SHORT, true, 16, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.BYTE, true, 16, 8); gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 2, gl.UNSIGNED_SHORT, true, 16, 12); buffer(new Uint32Array(cell, vb, J.cell.index), gl.ELEMENT_ARRAY_BUFFER); gl.bindVertexArray(null); G.cell = { v, n: J.cell.index, sheet0, sheet1, sight, wall: new Float32Array(J.walls.flatMap(([u, w, k, x, y]) => [u, w, Math.abs(k), (k < 0 ? -1 : 1) * (x * 8192 + y + .25)])), size: new Float32Array([1928, 876, 1928, 876, 2018, 1516, 851, 640, 2385, 818, 2555, 876]) };
    // the pile of towels and blankets is many thin layers: they are kept in small pieces, so that only what is close and in view is drawn
    const place = new Uint16Array(cell, 0, vb / 2), idx = new Uint32Array(cell, vb, J.cell.index), [plain, wool, terry] = J.cell.fuzz, pieces = (from, n) => { const out = []; for (let a = from; a < from + n; a += 1536) { const m = Math.min(1536, from + n - a), lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let i = a; i < a + m; i++) for (let k = 0; k < 3; k++) { const v = J.cell.lo[k] + place[idx[i] * 8 + k] / 65535 * (J.cell.hi[k] - J.cell.lo[k]); if (v < lo[k]) lo[k] = v; if (v > hi[k]) hi[k] = v; } out.push({ a, m, c: lo.map((v, k) => (v + hi[k]) / 2), r: Math.hypot(...lo.map((v, k) => hi[k] - v)) / 2 + .4 }); } return out; };
    G.cell.plain = pieces(0, plain); G.cell.wool = pieces(plain, wool); G.cell.terry = pieces(plain + wool, terry);
  }
  { // captured detail
    const N = J.detail.count, f = new DataView(detail), pos = new Float32Array(N * 3), H = Math.ceil(N / 1024), d = new Uint32Array(2048 * H * 4);
    for (let i = 0; i < N; i++) { const o = i * 28, k = ((i >> 10) * 2048 + ((i & 1023) << 1)) * 4; for (let j = 0; j < 3; j++) { pos[i * 3 + j] = f.getFloat32(o + j * 4, true); d[k + j] = f.getUint32(o + j * 4, true); d[k + 4 + j] = f.getUint32(o + 12 + j * 4, true); } d[k + 3] = f.getUint32(o + 24, true); d[k + 7] = i < J.detail.sets[0] ? 2 : i < J.detail.sets[0] + J.detail.sets[1] ? 1 : 0; }
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA32UI, 2048, H, 0, gl.RGBA_INTEGER, gl.UNSIGNED_INT, d); for (const q of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, q, gl.NEAREST);
    const v = gl.createVertexArray(); gl.bindVertexArray(v); buffer(new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1])); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); const ib = buffer(N * 4, gl.ARRAY_BUFFER, gl.DYNAMIC_DRAW); gl.enableVertexAttribArray(1); gl.vertexAttribIPointer(1, 1, gl.UNSIGNED_INT, 0, 0); gl.vertexAttribDivisor(1, 1); gl.bindVertexArray(null);
    const w = new Worker(URL.createObjectURL(new Blob([SORTER], { type: 'text/javascript' }))); w.postMessage({ p: pos }); G.detail = { v, t, ib, N, n: 0, w, busy: false, last: [9, 9, 9], spare: null };
    w.onmessage = (e) => { gl.bindBuffer(gl.ARRAY_BUFFER, ib); gl.bufferSubData(gl.ARRAY_BUFFER, 0, new Uint32Array(e.data)); G.detail.n = N; G.detail.busy = false; G.detail.spare = e.data; };
  }
  { const l = J.light, d = new Uint8Array(l.nx * l.nz * 6 * 4); for (let i = 0; i < d.length / 4; i++) d.set([l.v[i * 3], l.v[i * 3 + 1], l.v[i * 3 + 2], 255], i * 4); G.light = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, G.light); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, l.nx, l.nz * 6, 0, gl.RGBA, gl.UNSIGNED_BYTE, d); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); }
  { const s = [J.sun[0] * D2R, J.sun[1] * D2R]; G.sky = roomLight({ gl, prog, G, J, L: [-Math.sin(s[0]) * Math.cos(s[1]), -Math.sin(s[1]), Math.cos(s[0]) * Math.cos(s[1])] }); }
  {
    const v = gl.createVertexArray(), n = H.verts * 32; gl.bindVertexArray(v); buffer(new Uint8Array(body, 0, n)); for (let i = 0; i < 5; i++) gl.enableVertexAttribArray(i);
    gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 32, 0); gl.vertexAttribPointer(1, 4, gl.BYTE, true, 32, 12); gl.vertexAttribPointer(2, 2, gl.UNSIGNED_SHORT, true, 32, 16); gl.vertexAttribIPointer(3, 4, gl.UNSIGNED_SHORT, 32, 20); gl.vertexAttribPointer(4, 4, gl.UNSIGNED_BYTE, true, 32, 28); buffer(new Uint32Array(body, n, H.index), gl.ELEMENT_ARRAY_BUFFER); gl.bindVertexArray(null);
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA32F, 3, H.joints); for (const q of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, q, gl.NEAREST);
    const hv = gl.createVertexArray(), hn = H.hair.verts * 20; gl.bindVertexArray(hv); buffer(new Uint8Array(hair, 0, hn)); for (let i = 0; i < 3; i++) gl.enableVertexAttribArray(i);
    gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 20, 0); gl.vertexAttribPointer(1, 4, gl.BYTE, true, 20, 12); gl.vertexAttribPointer(2, 4, gl.UNSIGNED_BYTE, false, 20, 16); buffer(new Uint16Array(hair, hn, H.hair.index), gl.ELEMENT_ARRAY_BUFFER); gl.bindVertexArray(null);
    G.air = new Uint8Array(air); const cloth = makeCloth(pattern, H.suit), sv = gl.createVertexArray(); gl.bindVertexArray(sv); const live = buffer(cloth.data.byteLength, gl.ARRAY_BUFFER, gl.DYNAMIC_DRAW); for (let i = 0; i < 5; i++) gl.enableVertexAttribArray(i);
    gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 28, 0); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 28, 12); gl.vertexAttribPointer(2, 1, gl.FLOAT, false, 28, 24); buffer(new Uint8Array(pattern, 0, H.suit.corners * 28)); gl.vertexAttribPointer(3, 3, gl.FLOAT, false, 28, 0); gl.vertexAttribPointer(4, 1, gl.BYTE, false, 28, 15); buffer(cloth.tri, gl.ELEMENT_ARRAY_BUFFER); gl.bindVertexArray(null);
    G.her = { ...H, v, t, face, iris, relief, pores, hv, words, cloth, sv, live, hung: { t: -1, key: '' }, shade: makeShade(gl), tail }; await moves;
  }
  { const [nx, ny] = J.yard.grid; const v = gl.createVertexArray(), i = gridIndex(nx, ny); gl.bindVertexArray(v); buffer(new Float32Array(yard)); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 20, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 20, 12); buffer(i, gl.ELEMENT_ARRAY_BUFFER); gl.bindVertexArray(null);
    gl.bindTexture(gl.TEXTURE_2D, still); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.MIRRORED_REPEAT); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.MIRRORED_REPEAT); G.yard = { v, n: i.length, t: still, live: false };
    const m = document.createElement('video'); m.muted = true; m.loop = true; m.playsInline = true; m.setAttribute('muted', ''); m.preload = 'auto'; m.src = URL.createObjectURL(await get('yard.mp4', 'blob')); G.yard.m = m; const go = () => m.play().catch(() => {}); go(); addEventListener('pointerdown', go); m.addEventListener('playing', () => { G.yard.live = true; }); }
}
function targets(w, h) {
  if (rt && rt.w === w && rt.h === h) return; if (rt) { gl.deleteTexture(rt.c); gl.deleteTexture(rt.z); gl.deleteFramebuffer(rt.f); gl.deleteFramebuffer(rt.a); gl.deleteFramebuffer(rt.r); gl.deleteTexture(rt.o); gl.deleteFramebuffer(rt.n); if (rt.ms) rt.b.forEach((b) => gl.deleteRenderbuffer(b)); }
  const tex = (i, f, t, min) => { const o = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, o); gl.texImage2D(gl.TEXTURE_2D, 0, i, w, h, 0, f, t, null); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, min); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, min === gl.NEAREST ? gl.NEAREST : gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); return o; };
  const ms = on.soft !== false && fine.ms ? Math.min(fine.ms, gl.getParameter(gl.MAX_SAMPLES)) : 0; const c = tex(gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, gl.LINEAR_MIPMAP_LINEAR), z = tex(gl.DEPTH_COMPONENT24, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT, gl.NEAREST), f = gl.createFramebuffer(), a = gl.createFramebuffer();
  gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, c, 0); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, z, 0);
  gl.bindFramebuffer(gl.FRAMEBUFFER, a); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, c, 0); let F = f, b = null; if (ms) { F = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, F); b = [[gl.RGBA8, gl.COLOR_ATTACHMENT0], [gl.DEPTH_COMPONENT24, gl.DEPTH_ATTACHMENT]].map(([i, at]) => { const o = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, o); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, ms, i, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, at, gl.RENDERBUFFER, o); return o; }); }
  const o = tex(gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, gl.NEAREST), n = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, n); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, o, 0);
  rt = { w, h, c, z, f: F, a, r: f, ms, b, o, n };
}

// ------------------------------------------------------------------ camera
const view = { free: false, az: 23.6, el: -6.5, dist: 8.5, c: [0, 0, 0], yaw: 0, pitch: 0 }, want = { az: 23.6, el: -6.5 };
const reach = (az, el) => 8.5 - 1.35 * clamp((az - 33) / 18, 0, 1) - .3 * clamp(-el / 14, 0, 1) * clamp((az - 33) / 18, 0, 1);   // the recorded camera comes closer on the bunk side
const upright = () => clamp(cv.width / cv.height / 1.4, .25, 1);               // on a phone held upright she stands in the middle
const followPose = (az, el, dist = reach(az, el)) => { const a = az * D2R, e = el * D2R; return { c: [HEAD[0] + dist * Math.sin(a) * Math.cos(e), HEAD[1] + dist * Math.sin(e), HEAD[2] + dist * Math.cos(a) * Math.cos(e)], yaw: 19.6 * upright() - az, pitch: clamp(-10.8 - el * 1.05, -30, 9) }; };   // the way the recorded camera keeps her a little left of the middle
const basis = (yaw, pitch) => { const u = J.up, y = yaw * D2R, p = pitch * D2R; let f = [Math.sin(y), 0, -Math.cos(y)]; f = norm(sub(f, u.map((v) => v * dot(f, u)))); const r = cross(f, u), F = norm(f.map((v, i) => v * Math.cos(p) + u[i] * Math.sin(p))), U = cross(r, F); return { r, U, F }; };
const ROOM = [-15.6, 66, -13, 13, 3, 62.4];
const solid = [[3.7, 19.3, 0, 25.7], [27, 42.6, 0, 25.6], [50.2, 65.8, 0, 25.5], [-17.3, -9.8, 12.2, 31.7], [1, 3.4, 42.8, 64.3], [-9.8, -4.6, 57, 64.3]];   // bunks, desk, partition, sink on the floor plan
const round = [[37.89, 43.82, 8.6], [30.14, 36.13, 2.9], [30.2, 51.63, 2.9], [45.99, 51.59, 2.9], [45.99, 36.1, 2.9]];   // table, its four seats
const stand = (c, n) => { let [x, y, z] = n; x = clamp(x, ROOM[0], ROOM[1]); y = clamp(y, ROOM[2], ROOM[3]); z = clamp(z, ROOM[4], ROOM[5]); const hit = (X, Z) => solid.some(([a, b, d, e]) => X > a && X < b && Z > d && Z < e) || round.some(([a, b, r]) => Math.hypot(X - a, Z - b) < r) || Math.hypot(X - her.x, Z - her.z) < 3.2; if (hit(x, z)) { if (!hit(c[0], z)) x = c[0]; else if (!hit(x, c[2])) z = c[2]; else { x = c[0]; z = c[2]; } } return [x, y, z]; };

// where she can walk: the same floor plan with the width of her shoulders kept free
const room = (x, z) => x > -14.6 && x < 64.8 && z > 3.4 && z < 61.4 && !solid.some(([a, b, d, e]) => x > a - .9 && x < b + .9 && z > d - .9 && z < e + .9) && !round.some(([a, b, r]) => Math.hypot(x - a, z - b) < r + .3);
// what the camera behind her may not go into: walls, floor, ceiling and the tall things, with their heights
const TALLS = [[4.9, 18.2, 3.2, 0, 24.7], [28.1, 41.4, 3.2, 0, 24.7], [51.3, 64.6, 3.2, 0, 24.7], [-17.4, -10.9, -2.2, 13, 31.4], [1.5, 2.9, 5, 43, 64.4], [-10.6, -5.8, -5, 56, 64.4]];   // x from, to, top, z from, to
const LOWS = [[37.89, 43.82, 8.6, -6.5], [30.14, 36.13, 2.9, -10], [30.2, 51.63, 2.9, -10], [45.99, 51.59, 2.9, -10], [45.99, 36.1, 2.9, -10]];             // the table and its seats: x, z, radius, top
const within = (x, y, z) => LOWS.some(([a, b, r, t]) => y < t + 1.5 && Math.hypot(x - a, z - b) < r + 1.5) || x < -16.1 || x > 66.6 || y < -15.4 || y > 12.6 || z < 1.5 || z > 63.1 || TALLS.some(([a, b, t, d, e]) => x > a - .6 && x < b + .6 && y < t + .6 && z > d - .6 && z < e + .6);
const head = () => [her.x, FLOOR + 17.6, her.z];
// how far the camera can go back from her this way: a line from her middle and one from each side, all three clear
const beam = (T, az, el, full) => { const a = az * D2R, e = el * D2R, d = [Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e)]; let far = full;
  for (const side of [0, 1.9, -1.9]) { let out = !side; for (let q = side ? 0 : 1; q <= far + .6; q += .35) { const w = side * (1 - q / full), hit = within(T[0] + d[0] * q + Math.cos(a) * w, T[1] + d[1] * q, T[2] + d[2] * q - Math.sin(a) * w); if (!hit) out = true; else if (out) { far = q - .9; break; } } }
  return [Math.max(1, Math.min(far, full)), d]; };
let zoom = 1, follow = 0, boom = 8.5, rise = 0, swing = 0, rested = 9, aimed = 0;
// Away from the window the camera is the one of the recorded walk through this cell: a good metre behind her head, a little above it, her head left of the middle, 21 to 25 % of the picture high with its
// crown 27 % down, so that she is seen down to the hips. It backs off somewhat when she runs. Where a wall or a bunk is in the way it comes closer or goes round, and the lens opens so that she keeps her size
const BACK = 13.2, RISE = 4.5, ABOVE = 6.2, UNDER = -26, OVER = 46;
// how much a very wide picture (a phone on its side with the browser's bars) is narrowed, or its sides would be drawn out; the camera steps back by as much
const lens = (asp) => asp < 1.4 ? 1 : clamp(asp / 1.7778, 1, 1.16);
let behind = 0;                                             // looking over her shoulder at what is behind: held down, as with the right stick of the game
const chase = (dt) => {
  follow += ((her.away ? 1 : 0) - follow) * (1 - Math.exp(-dt * 2.2)); if (follow < .002) { follow = 0; zoom = 1; boom = reach(view.az, view.el); rise = swing = 0; return followPose(view.az, view.el); }
  const k = follow, to = head(), T = HEAD.map((v, i) => mix(v, to[i], k)), far = BACK * lens(cv.width / cv.height) * mix(1.3, 1, clamp(cv.width / cv.height, 0, 1)) * (1 + .22 * clamp((her.v / TALL - 2) / 3.5, 0, 1)), full = mix(reach(view.az, view.el), far, k), v = her.v * k, soon = (t) => { const x = T[0] + Math.sin(her.h) * v * t, z = T[2] - Math.cos(her.h) * v * t; return room(x, z) ? [x, T[1], z] : T; }, S = soon(.3); let best = -1e9, s1 = 0, r1 = 0;
  for (const s of [0, 20, -20, 42, -42, 70, -70]) for (const r of [0, 12, 26]) { const score = beam(S, view.az + s, Math.min(62, view.el + r), full)[0] - Math.abs(s) * .055 - r * .09 - Math.abs(s - swing) * .02; if (score > best) { best = score; s1 = s; r1 = r; } }
  const e = 1 - Math.exp(-dt * 2.6); swing += (s1 * k - swing) * e; rise += (r1 * k - rise) * e;
  const az = view.az + swing + (behind ? 180 : 0), el = behind ? 6 : Math.min(62, view.el + rise), [hard, d] = beam(T, az, el, full), near = Math.min(hard, beam(soon(.25), az, el, full)[0], beam(soon(.5), az, el, full)[0] + 3);     // it already gives way to what she is about to pass
  boom = near < boom ? Math.max(mix(boom, near, 1 - Math.exp(-dt * 7)), boom - 40 * dt) : mix(boom, near, 1 - Math.exp(-dt * 2.8)); if (boom > hard) { const spot = (b) => within(...T.map((v, i) => v + d[i] * b)), least = boom - 95 * dt; while (boom > Math.max(hard, least) && spot(boom)) boom -= .25; }   // it may look past an edge for a moment, and leaves anything solid in two or three frames, not in one
  zoom = mix(1, clamp(boom / full, .72, 1), k * .85); const box = [[-16.1, 66.6], [-15.4, 12.6], [1.5, 63.1]];
  return { c: T.map((v, i) => clamp(v + d[i] * boom, ...box[i])), yaw: 19.6 * upright() - az, pitch: mix(clamp(-10.8 - view.el * 1.05, -30, 9), -el - ABOVE, k) };
};
// she walks on and LOOK is left alone: the camera slowly comes round behind her and settles at its own height; never while she comes towards it
const settle = (dt) => { rested += dt; if (!her.away || view.free || rested < 1.1 || her.v < 6) return; const off = 19.6 * upright(), d = wrap((off - her.h / D2R - want.az) * D2R) / D2R, w = clamp((150 - Math.abs(d)) / 50, 0, 1) * clamp(her.v / 18, 0, 1); want.az += d * w * (1 - Math.exp(-dt * .75)); want.el += (RISE - want.el) * (1 - Math.exp(-dt * .6)); };
// what "up" on the stick means: where the camera looked when it was pushed, turned along with LOOK, so that a camera going round a bunk does not bend her path
let held = null;
const heading = (mx, my) => { const yaw = view.yaw + (behind ? 180 : 0); if (Math.hypot(mx, my) <= .15) { held = null; return yaw; } const a = Math.atan2(mx, my); if (!held || Math.abs(Math.atan2(Math.sin(a - held.a), Math.cos(a - held.a))) > .5) held = { a, yaw, aimed }; return held.yaw + aimed - held.aimed; };

// ------------------------------------------------------------------ drawing
let time = 0, sunK = 1;
let fine = LEVELS.high;                                    // how much of the picture is worked out: quality.js
let her = null, sweat = .42; const HOT = .42; /* sweat: a run brings it out within seconds, it dries slowly */                                            // where she is and how she moves: her.js
const EXPO = [[-29, 1.03, 1.06, 1.04], [-4, 1.07, 1.12, 1.08], [16, .98, 1.04, 1.0], [34, .92, .86, .78], [48, .85, .74, .71]];   // measured in the recordings by direction of view
// how bright and how warm the game shows the room from here: read off the recordings by place and direction, blended between
const exposure = () => { const e = J.eye, f = (a, v) => { let i = 0; while (i < a.length - 2 && v > a[i + 1]) i++; return [i, clamp((v - a[i]) / (a[i + 1] - a[i]), 0, 1)]; }, [i, u] = f(e.x, view.c[0]), [k, w] = f(e.z, view.c[2]), y = ((view.yaw % 360 + 360) % 360) / 360 * e.n, a = Math.floor(y) % e.n, t = y - Math.floor(y), o = [0, 0, 0], m = e.z.length;
  for (const [p, P] of [[i, 1 - u], [i + 1, u]]) for (const [q, W] of [[k, 1 - w], [k + 1, w]]) for (const [b, T] of [[a, 1 - t], [(a + 1) % e.n, t]]) for (let c = 0; c < 3; c++) o[c] += P * W * T * e.v[((p * m + q) * e.n + b) * 3 + c]; return o; };
const yardGain = (y) => { y = ((y + 540) % 360) - 180; let i = 0; while (i < EXPO.length - 2 && EXPO[i + 1][0] < y) i++; const [p, q] = [EXPO[i], EXPO[i + 1]], t = clamp((y - p[0]) / (q[0] - p[0]), 0, 1); return [1, 2, 3].map((k) => mix(p[k], q[k], t)); };
// her pose for this moment, the clothes that hang on it, and her shadow as the sun and the lamps throw it: head and shoulders close, then all of her
function herLight(Ld, bind, px) {
  const m = G.her, S = m.shade, M = her.pose(time), c = Math.cos(her.h), s = Math.sin(her.h), j = m.hair.joint * 12, H = m.hung, key = [her.x, her.z, her.h, M[j + 3], M[j + 7], M[j + 11], M[3], M[43]].map((v) => v.toFixed(5)).join();
  const at = [0, .555, .02], q = [0, 1, 2].map((i) => M[j + i * 4] * at[0] + M[j + i * 4 + 1] * at[1] + M[j + i * 4 + 2] * at[2] + M[j + i * 4 + 3]), spot = (y, x = 0, z = 0) => [her.x + (c * x - s * z) * TALL, FLOOR + y * TALL, her.z + (s * x + c * z) * TALL], mids = [spot(q[1] - her.ground, q[0], q[2]), spot(.86)];
  const dt = time - H.t, fresh = H.t < 0 || dt < 0 || dt > .3; if (!fresh || key !== H.key) { const D = m.cloth.hang(M, { x: her.x / TALL, z: her.z / TALL, h: her.h, ground: her.ground }, dt, fresh); gl.bindBuffer(gl.ARRAY_BUFFER, m.live); gl.bufferSubData(gl.ARRAY_BUFFER, 0, D); } if (m.tail) m.tail.hang(M, { x: her.x / TALL, z: her.z / TALL, h: her.h, ground: her.ground, floor: FLOOR / TALL }, dt, fresh); H.t = time; H.key = key;
  const sun = Ld.map((v) => -v), lamp = S.lamps(mids[0]), to = [...S.view(sun), ...S.view(lamp.L)]; bind(0, m.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 3, m.joints, gl.RGBA, gl.FLOAT, M);
  gl.bindFramebuffer(gl.FRAMEBUFFER, S.f); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.disable(gl.BLEND); gl.depthMask(true); gl.clear(gl.DEPTH_BUFFER_BIT);
  const cast = (mid, rad, view, i) => { for (const p of [P.dark, P.darkSuit]) {
    gl.useProgram(p.p); if (p === P.dark) { gl.uniform1i(p.u.uPose, 0); gl.uniform3f(p.u.uAt, her.x, FLOOR, her.z); gl.uniform2f(p.u.uFit, TALL, her.ground); gl.uniform2f(p.u.uWay, c, s); gl.bindVertexArray(m.v); } else { gl.uniform1f(p.u.uFloor, FLOOR); gl.bindVertexArray(m.sv); }
    gl.uniform3fv(p.u.uMid, mid); gl.uniform1f(p.u.uRad, rad); gl.uniformMatrix3fv(p.u.uView, false, view); if (p === P.dark) { bind(0, m.t); gl.drawElements(gl.TRIANGLES, m.index, gl.UNSIGNED_INT, 0); } else gl.drawElements(gl.TRIANGLES, m.suit.index, gl.UNSIGNED_SHORT, 0); } };
  // no sunlight anywhere on her, nor behind her: the two pictures from the sun stay empty
  const sunny = [0, 1, 2].some((i) => Math.abs(her.x - her.z * sun[0] / sun[2] - 23.075 * i) < J.window[0] + 5) && FLOOR + 21 - her.z * sun[1] / sun[2] > -J.window[1] - 1.5; G.sunny = sunny;
  for (let i = 0; i < 4; i++) { if (!(i & 1) && !sunny) continue; const b = i >> 1, V = to.slice((i & 1) * 9, (i & 1) * 9 + 9); gl.viewport(S.size * i, 0, S.size, S.size); cast(mids[b], S.rad[b], V); if (m.tail) m.tail.cast(mids[b], V, S.rad[b], b ? .10 : .25); }
  // the sun matters most to her hair where it reaches her head, the lamps anywhere else
  const k = lamp.k, w = m.tail ? m.tail.middle() : mids[0], g = [0, 1].map((i) => w[i] - w[2] * sun[i] / sun[2]), from = [0, 1, 2].some((i) => Math.abs(g[0] - 23.075 * i) < J.window[0] + 3 && Math.abs(g[1]) < J.window[1] + 3) ? 0 : 1; if (m.tail) m.tail.shade(from ? lamp.L : sun, view.c, px, cast);
  return { to, mids: mids.flat(), sun, from, lamp: [.98 * k, .82 * k, .72 * k] };
}
// the light that skin, eyes and clothes share
const lightOf = (p, l) => { const S = G.her.shade; gl.uniform1i(p.u.uDark, 5); gl.uniform2f(p.u.uEdge, fine.taps, 1024 / S.size); if (p.u.uDepth) gl.uniform1i(p.u.uDepth, 6); gl.uniformMatrix3fv(p.u.uTo, false, l.to); gl.uniform3fv(p.u.uMid, l.mids); gl.uniform1fv(p.u.uRad, S.rad); gl.uniform3fv(p.u.uL, l.sun); gl.uniform3fv(p.u.uLampK, l.lamp); gl.uniform2fv(p.u.uWin, J.window); gl.uniform1f(p.u.uNight, clamp(sunK, .2, 1.1)); gl.uniform3fv(p.u.uGainE, exposure()); gl.uniform1f(p.u.uDeep, clamp((her.z - 11) / 17, 0, 1)); gl.uniform3fv(p.u.uAir, airAt(her.x, her.z)); };
// the light baked from the room, at the place where she stands (probes.py)
const airAt = (x, z) => { const { size: [nx, nz, ny], x: X, z: Z } = J.air, a = clamp((x - X[0]) / (X[1] - X[0]), 0, 1) * (nx - 1), b = clamp((z - Z[0]) / (Z[1] - Z[0]), 0, 1) * (nz - 1), i = Math.min(nx - 2, a | 0), j = Math.min(nz - 2, b | 0), o = new Float32Array(ny * 18), n = ny * 18; for (const [p, q, w] of [[i, j, (1 - a + i) * (1 - b + j)], [i + 1, j, (a - i) * (1 - b + j)], [i, j + 1, (1 - a + i) * (b - j)], [i + 1, j + 1, (a - i) * (b - j)]]) for (let k = 0; k < n; k++) { const v = G.air[(p * nz + q) * n + k] / 255; o[k] += w * v * v; } return o; };
function draw(w, h) {
  targets(w, h); const { r, U, F } = basis(view.yaw, view.pitch), C = view.c, R = new Float32Array([r[0], U[0], F[0], r[1], U[1], F[1], r[2], U[2], F[2]]);
  const asp = w / h, fy = zoom * (view.lens || 1) / Math.tan(FOV_Y * D2R / 2) * lens(asp), pr = [fy / asp, fy, 0, 0], sun = [J.sun[0] * D2R, J.sun[1] * D2R], Ld = [-Math.sin(sun[0]) * Math.cos(sun[1]), -Math.sin(sun[1]), Math.cos(sun[0]) * Math.cos(sun[1])];
  const live = on.sun ? 1 + .035 * Math.sin(time * .31) + .02 * Math.sin(time * .83 + 1) : .2; sunK += (live - sunK) * .08; const clay = on.clay ? 1 : 0;
  const cam = (p) => { gl.useProgram(p.p); gl.uniformMatrix3fv(p.u.uR, false, R); gl.uniform3fv(p.u.uC, C); gl.uniform4fv(p.u.uP, pr); if (p.u.uSun) gl.uniform1f(p.u.uSun, sunK); if (p.u.uClay) gl.uniform1f(p.u.uClay, clay); if (p.u.uT) gl.uniform1f(p.u.uT, time); };
  const bind = (n, t) => { gl.activeTexture(gl.TEXTURE0 + n); gl.bindTexture(gl.TEXTURE_2D, t); };
  const her_ = on.figure ? herLight(Ld, bind, h * fy * .5) : null;
  gl.bindFramebuffer(gl.FRAMEBUFFER, rt.f); gl.viewport(0, 0, w, h); gl.depthMask(true); gl.clearColor(...(on.probe ? [1, 0, 1, 1] : on.yard ? [.93 * sunK, .8 * sunK, .72 * sunK, 1] : [.05, .045, .06, 1])); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.disable(gl.BLEND);
  // what is in view: a ball at c with radius q against the four sides of the picture
  const sx = Math.hypot(1, pr[0]), sy = Math.hypot(1, pr[1]), seen = (c, q) => { const d = sub(c, C), z = dot(d, F); return z > -q && Math.abs(dot(d, r)) * pr[0] - z < q * sx && Math.abs(dot(d, U)) * pr[1] - z < q * sy; }, all = on.probe || on.whole;
  if (on.yard && (all || seen([0, 1, 0], 9))) { const p = P.yard; gl.useProgram(p.p); bind(0, G.yard.t); if (G.yard.live && G.yard.m.readyState > 1 && G.yard.m.currentTime !== G.yard.at) { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, G.yard.m); G.yard.at = G.yard.m.currentTime; } gl.uniformMatrix3fv(p.u.uR, false, R); gl.uniform3fv(p.u.uC, C); gl.uniform4fv(p.u.uP, pr); gl.uniform1f(p.u.uSun, sunK); gl.uniform1f(p.u.uClay, clay); gl.uniform1i(p.u.uT, 0); gl.uniform3fv(p.u.uEye0, J.yard.eye); gl.uniform3fv(p.u.uGain, yardGain(view.yaw)); gl.bindVertexArray(G.yard.v); gl.drawElements(gl.TRIANGLES, G.yard.n, gl.UNSIGNED_SHORT, 0); }
  if (on.cell) { const p = P.cell; gl.useProgram(p.p); bind(0, G.cell.sheet0); bind(1, G.cell.sheet1); bind(2, G.cell.sight); gl.uniformMatrix3fv(p.u.uR, false, R); gl.uniform3fv(p.u.uC, C); gl.uniform4fv(p.u.uP, pr); gl.uniform1f(p.u.uSun, sunK); gl.uniform1f(p.u.uClay, clay); gl.uniform1i(p.u.uT, 0); gl.uniform1i(p.u.uT1, 1); gl.uniform1i(p.u.uV, 2); gl.uniform4fv(p.u.uWall, G.cell.wall); gl.uniform2fv(p.u.uWallO, G.cell.size); gl.uniform4fv(p.u.uFar, J.far); gl.uniform1f(p.u.uRich, fine.rich); gl.uniform1i(p.u.uFig, 7); bind(7, G.her.shade.t); gl.bindSampler(7, G.her.shade.soft); gl.uniform1f(p.u.uFon, her_ && !clay ? 1 : 0); if (her_) { const V = her_.to; gl.uniform3f(p.u.uFx, V[0], V[1], V[2]); gl.uniform3f(p.u.uFy, V[3], V[4], V[5]); gl.uniform3f(p.u.uFz, -V[6], -V[7], -V[8]); gl.uniform3fv(p.u.uFo, her_.mids.slice(3)); gl.uniform1f(p.u.uFr, G.her.shade.rad[1]); } gl.activeTexture(gl.TEXTURE0); gl.uniform1f(p.u.uNear, clamp((21 - Math.hypot(C[0] - HEAD[0], C[2])) / 5, 0, 1)); gl.uniform3fv(p.u.uLo, J.cell.lo); gl.uniform3fv(p.u.uHi, J.cell.hi); gl.uniform4fv(p.u.uHang, hang.data); gl.bindVertexArray(G.cell.v);
    const some = (list) => { let a = -1, n = 0; const out = () => { if (n) gl.drawElements(gl.TRIANGLES, n, gl.UNSIGNED_INT, a * 4); }; for (const q of list) if (all || seen(q.c, q.r + .6)) { if (n && a + n === q.a) n += q.m; else { out(); a = q.a; n = q.m; } } out(); };      // neighbours in one go
    gl.uniform2f(p.u.uFuzz, 0, 0); some(G.cell.plain); gl.uniform2f(p.u.uFuzz, 0, 1); some(G.cell.wool); some(G.cell.terry);
    const pile = (list) => { const runs = []; for (const q of list) { const d = sub(q.c, C), n = Math.hypot(...d) - q.r, few = n > 17; if (n > 25 || !seen(q.c, q.r + .2)) continue; const l = runs[runs.length - 1]; if (l && l[0] + l[1] === q.a && l[2] === few) l[1] += q.m; else runs.push([q.a, q.m, few]); } return (all) => { for (const [a, m, few] of runs) if (all || !few) gl.drawElements(gl.TRIANGLES, m, gl.UNSIGNED_INT, a * 4); }; };   // from further off half the layers do
    if (on.fuzz !== false && !clay && fine.pile) { const towels = pile(G.cell.terry), blankets = pile(G.cell.wool); for (let i = 1, k = fine.pile; i <= k; i++) { gl.uniform2f(p.u.uFuzz, i / k, .095); towels(i % 2); if (i % 2) { gl.uniform2f(p.u.uFuzz, i / k, .06); blankets(i % 4 === 3); } } } }
  gl.bindSampler(7, null); const show = clamp((Math.hypot(C[0] - her.x, (C[1] - HEAD[1]) * .5, C[2] - her.z) - 2) / 1.2, 0, 1); G.show = show; // solid from every side; she only thins out if the camera is about to go through her 
  if (on.figure && !clay && show > .01) { const p = P.shade; cam(p); gl.enable(gl.BLEND); gl.blendFunc(gl.ZERO, gl.SRC_COLOR); gl.depthMask(false); gl.uniform3f(p.u.uO, her.x, FLOOR, her.z); gl.uniform3fv(p.u.uF, her.feet.flatMap((f) => [f.ball[0] * TALL, f.ball[1] * TALL, Math.max(0, f.low) * TALL])); gl.uniform2f(p.u.uHd, Math.cos(her.h), -Math.sin(her.h)); gl.uniform1f(p.u.uA, show); gl.bindVertexArray(null); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); gl.disable(gl.BLEND); gl.depthMask(true); }
  if (on.figure && show > .01) { const m = G.her, p = P.her; cam(p); bind(0, m.t); bind(1, m.face); bind(2, m.iris); bind(3, m.relief); bind(4, m.pores); bind(5, m.shade.t); bind(6, m.shade.t); gl.bindSampler(5, m.shade.soft);
    gl.uniform1i(p.u.uPose, 0); gl.uniform1i(p.u.uFace, 1); gl.uniform1i(p.u.uIris, 2); gl.uniform3f(p.u.uAt, her.x, FLOOR, her.z); gl.uniform2f(p.u.uFit, TALL, her.ground); gl.uniform2f(p.u.uWay, Math.cos(her.h), Math.sin(her.h)); gl.uniform3fv(p.u.uSkin, m.skin); gl.uniform1f(p.u.uA, show); gl.uniform3fv(p.u.uLid, m.hair.lid); gl.uniform2f(p.u.uAhead, Math.sin(her.h), -Math.cos(her.h)); gl.uniform1f(p.u.uWet, on.sweat === false ? 0 : sweat); gl.uniform1f(p.u.uFine, fine.skin);
    gl.uniform3fv(p.u.uLow, m.hair.low); gl.uniform3fv(p.u.uEye, m.hair.eye); gl.uniform1i(p.u.uRelief, 3); gl.uniform1i(p.u.uPores, 4); lightOf(p, her_);
    gl.bindVertexArray(m.v); gl.drawElements(gl.TRIANGLES, m.index, gl.UNSIGNED_INT, 0);
    const o = P.suit; cam(o); bind(1, m.words); gl.uniform1i(o.u.uWords, 1); gl.uniform2fv(o.u.uWide, m.suit.words); gl.uniform1f(o.u.uFloor, FLOOR); gl.uniform1f(o.u.uA, show); lightOf(o, her_); gl.bindVertexArray(m.sv); gl.drawElements(gl.TRIANGLES, m.suit.index, gl.UNSIGNED_SHORT, 0); gl.bindSampler(5, null); }
  gl.depthMask(false); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  if (on.figure && !clay && show > .01) { const m = G.her, p = P.hair; cam(p); bind(0, m.t); gl.uniform1i(p.u.uPose, 0); gl.uniform1i(p.u.uJoint, m.hair.joint); gl.uniform3f(p.u.uAt, her.x, FLOOR, her.z); gl.uniform2f(p.u.uFit, TALL, her.ground); gl.uniform2f(p.u.uWay, Math.cos(her.h), Math.sin(her.h)); gl.uniform3f(p.u.uL, .2357, .2828, -.9298); gl.uniform1f(p.u.uPx, h * fy * .5); gl.uniform1f(p.u.uDeep, clamp((her.z - 11) / 17, 0, 1)); gl.uniform1f(p.u.uA, show); gl.bindVertexArray(m.hv); gl.drawElements(gl.TRIANGLES, m.hair.index, gl.UNSIGNED_SHORT, 0);
    if (m.tail) { gl.bindSampler(5, m.shade.soft); m.tail.draw({ rt, R, C, P: pr, px: h * fy * .5, from: her_.from, A: show, lights: (q) => { bind(5, m.shade.t); gl.uniform1f(q.u.uSun, sunK); lightOf(q, her_); } }); gl.bindSampler(5, null); gl.depthMask(false); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); } }
  // the captured detail belongs to the corner at her window; further back it steps away and the model carries the room
  const h0 = clamp((17 - C[2]) / 4, 0, 1) * clamp((5.6 - C[0]) / 1.4, 0, 1) * clamp((C[1] + 5) / 2, 0, 1) * clamp((7 - C[1]) / 2, 0, 1); G.near = h0;
  if (on.detail && !clay && h0 > .01) {
    const d = G.detail, p = P.detail; if (!d.busy && dot(F, d.last) < .99985) { d.busy = true; d.last = F; const b = d.spare; d.spare = null; d.w.postMessage({ f: F, b }, b ? [b] : []); }
    if (d.n) { cam(p); gl.uniform2f(p.u.uV, w, h); gl.uniform1f(p.u.uFade, 1); gl.uniform3f(p.u.uSet, h0, 0, 0); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, d.t); gl.uniform1i(p.u.uD, 0); gl.bindVertexArray(d.v); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, d.n); }
  }
  const settled = () => { if (!rt.ms) return; gl.bindFramebuffer(gl.READ_FRAMEBUFFER, rt.f); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, rt.r); gl.blitFramebuffer(0, 0, w, h, 0, 0, w, h, gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT, gl.NEAREST); };
  if (!clay && sunK > .25) {
    const win = J.window; if (on.sun) { const p = P.dust; cam(p); gl.uniform3fv(p.u.uL, Ld); gl.uniform2fv(p.u.uWin, win); gl.uniform1f(p.u.uPx, h * fy * .5); gl.blendFunc(gl.ONE, gl.ONE); gl.bindVertexArray(null); gl.drawArrays(gl.POINTS, 0, 260); }
    settled(); gl.bindFramebuffer(gl.FRAMEBUFFER, rt.a); gl.disable(gl.DEPTH_TEST); const p = P.air; gl.useProgram(p.p); bind(0, rt.z); gl.uniform1i(p.u.uZ, 0); gl.uniformMatrix3fv(p.u.uR, false, R); gl.uniform3fv(p.u.uC, C); gl.uniform4fv(p.u.uP, pr); gl.uniform3fv(p.u.uL, Ld); gl.uniform2fv(p.u.uWin, win); gl.uniform1f(p.u.uT, time); gl.uniform1f(p.u.uSteps, fine.shafts); G.sky.use(p); gl.uniform1f(p.u.uOn, clamp((sunK - .25) / .7, 0, 1.1)); gl.blendFunc(gl.ONE, gl.ONE); gl.drawArrays(gl.TRIANGLES, 0, 3);
  } else settled();
  gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST); gl.bindFramebuffer(gl.FRAMEBUFFER, rt.n); gl.viewport(0, 0, w, h); bind(0, rt.c); gl.generateMipmap(gl.TEXTURE_2D); const p = P.post, small = cv.width > w || cv.height > h; gl.useProgram(p.p); gl.uniform1i(p.u.uS, 0); gl.uniform2f(p.u.uPix, 1 / w, 1 / h); gl.uniform2f(p.u.uCrisp, small ? .95 : .55, rt.ms > 2 ? .30 : .16); gl.uniform1f(p.u.uClay, clay); gl.uniform3fv(p.u.uGainE, exposure()); gl.bindVertexArray(null); gl.drawArrays(gl.TRIANGLES, 0, 3);
  const e = P.show; gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, cv.width, cv.height); gl.useProgram(e.p); bind(0, rt.o); gl.uniform1i(e.u.uS, 0); gl.uniform2f(e.u.uFrom, w, h); gl.uniform1f(e.u.uGrow, cv.width !== w || cv.height !== h ? 1 : 0); gl.uniform1f(e.u.uT, time); gl.drawArrays(gl.TRIANGLES, 0, 3);
}

// ------------------------------------------------------------------ controls: two sticks, mouse drag, keys
const st = { move: [0, 0], look: [0, 0] }, keys = {}, tapped = { down: -9, up: -9 }; let pushed = 0;            // LOOK: a tap, then held down, looks behind
for (const id of ['move', 'look']) {
  const el = $('#' + id), nub = el.querySelector('i'); let pid = null; const set = (x, y) => { st[id] = [x, y]; nub.style.transform = `translate(${x * 79}%,${y * 79}%)`; };
  const at = (e) => { const b = el.getBoundingClientRect(); const reach = b.width * .37; let x = (e.clientX - b.left - b.width / 2) / reach, y = (e.clientY - b.top - b.height / 2) / reach; const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; } set(x, y); };
  el.addEventListener('pointerdown', (e) => { pid = e.pointerId; try { el.setPointerCapture(pid); } catch {} if (id === 'move') press(e.timeStamp / 1000); else { const t = e.timeStamp / 1000; behind = t - tapped.up < .36 && tapped.up - tapped.down < .28 ? 1 : 0; tapped.down = t; } el.classList.add('on'); $('#hud').classList.remove('pad'); at(e); e.preventDefault(); }); el.addEventListener('pointermove', (e) => { if (e.pointerId === pid) at(e); }); for (const n of ['pointerup', 'pointercancel']) el.addEventListener(n, (e) => { if (e.pointerId === pid) { pid = null; if (id === 'move') lift(e.timeStamp / 1000); else { tapped.up = e.timeStamp / 1000; behind = 0; } el.classList.remove('on'); set(0, 0); } });
}
{ let pid = null, lx, ly; cv.addEventListener('pointerdown', (e) => { pid = e.pointerId; lx = e.clientX; ly = e.clientY; cv.setPointerCapture(pid); $('#layers').hidden = true; $('#layersBtn').setAttribute('aria-expanded', false); }); cv.addEventListener('pointermove', (e) => { if (e.pointerId !== pid) return; turn((e.clientX - lx) * .16, (e.clientY - ly) * .13); lx = e.clientX; ly = e.clientY; }); for (const n of ['pointerup', 'pointercancel']) cv.addEventListener(n, () => { pid = null; }); }
addEventListener('keydown', (e) => { keys[e.code] = 1; }); addEventListener('keyup', (e) => { keys[e.code] = 0; }); addEventListener('blur', () => { for (const k in keys) keys[k] = 0; });
document.addEventListener('contextmenu', (e) => e.preventDefault());
function turn(dx, dy) { if (view.free) { view.yaw += dx; view.pitch = clamp(view.pitch - dy, -70, 60); } else if (her.away) { want.az -= dx; aimed += dx; rested = 0; want.el = clamp(want.el + dy, UNDER, OVER); } else { want.az = clamp(want.az - dx, -30, 51); want.el = clamp(want.el + dy, -14, 13); } }
function setFree(f) { view.free = f; $('#mode').setAttribute('aria-pressed', f); if (!f && her.away) { const T = head(), d = sub(view.c, T); want.az = view.az = Math.atan2(d[0], d[2]) / D2R; swing = 0; want.el = view.el = clamp(Math.asin(d[1] / (Math.hypot(...d) || 1)) / D2R, UNDER, OVER); boom = Math.min(BACK, Math.hypot(...d)); rise = 0; } else if (!f) { const a = Math.atan2(view.c[0] - HEAD[0], view.c[2] - HEAD[2]) / D2R; want.az = view.az = clamp(a, -30, 51); want.el = view.el = clamp(Math.asin(clamp((view.c[1] - HEAD[1]) / 8.4, -1, 1)) / D2R, -14, 13); } }
$('#mode').onclick = () => setFree(!view.free); $('#layersBtn').onclick = () => { const l = $('#layers'); l.hidden = !l.hidden; $('#layersBtn').setAttribute('aria-expanded', !l.hidden); };
$('#back').onclick = () => { location.href = '../'; }; $('#reset').onclick = () => { her.reset(); follow = 0; held = null; click.n = 0; picked(); setFree(false); want.az = view.az = 23.6; want.el = view.el = -6.5; }; for (const c of document.querySelectorAll('[data-l]')) c.onchange = () => { on[c.dataset.l] = c.checked; };
// The stick as in the game: tilted a little she walks slowly, all the way she walks; a click of it (on glass: a tap, then push) and she runs, a second one and she sprints, for as long as it is pushed. A run held on becomes a sprint by itself
const click = { n: 0, since: 0, off: 0, down: -9, up: -9 };
const press = (t) => { click.n = t - click.up < .36 && click.up - click.down < .28 ? Math.min(2, click.n + 1) : 0; click.down = t; click.since = click.off = 0; }, lift = (t) => { click.up = t; };                      // t: when the thumb really touched, also on a phone that is busy
const gears = (dt, push, shift) => { if (push < .4) { click.off += dt; if (click.off > .34) click.n = 0; click.since = 0; } else { click.off = 0; click.since += dt; } const n = Math.max(click.n, shift ? 1 : 0); return push > .4 && n ? (n > 1 || click.since > 1.3 ? 2 : 1) : 0; };
// an Xbox or PlayStation controller works the same way: left stick, right stick, and a click of the left one
let wasL3 = false, wasR3 = false; const pad = () => { const p = navigator.getGamepads ? [...navigator.getGamepads()].find((q) => q && q.connected && q.mapping === 'standard') : null; if (!p) return [0, 0, 0, 0]; const two = (x, y) => { const l = Math.hypot(x, y); return l < .14 ? [0, 0] : [x, y].map((v) => v / l * Math.min(1, (l - .14) / .8)); }, l3 = !!p.buttons[10]?.pressed; if (l3 && !wasL3) click.n = Math.min(2, click.n + 1); wasL3 = l3; const r3 = !!p.buttons[11]?.pressed; if (r3 !== wasR3) behind = r3 ? 1 : 0; wasR3 = r3; const o = [...two(p.axes[0], p.axes[1]), ...two(p.axes[2], p.axes[3])]; if (o.some(Boolean)) $('#hud').classList.add('pad'); return o; };
// every movement she has, by name; picking one plays it on the spot until MOVE takes her on or it is picked again
const list = $('#movelist'), open = (o) => { list.hidden = !o; $('#moves').setAttribute('aria-expanded', o); }, picked = () => { for (const b of list.children) b.setAttribute('aria-pressed', her.move === +b.dataset.i); };
const fillMoves = () => { her.clips.forEach((c, i) => { const b = document.createElement('button'); b.textContent = c.name; b.dataset.i = i; b.setAttribute('aria-pressed', false); b.onclick = () => { if (her.move === i) { her.stop(); picked(); return; } if (view.free) setFree(false); b.classList.add('wait'); her.play(i).then(picked, () => { b.textContent = c.name + ' (no connection)'; }).finally(() => b.classList.remove('wait')); }; list.append(b); }); };
$('#moves').onclick = () => { open(list.hidden); $('#layers').hidden = true; $('#layersBtn').setAttribute('aria-expanded', false); }; $('#layersBtn').addEventListener('click', () => open(false)); cv.addEventListener('pointerdown', () => open(false));
let wasAway = false;
// the animation tree as it runs: what counts how much right now, and which shoe the floor holds
const showTree = () => { const t = $('#tree'); t.hidden = !on.tree; if (on.tree) t.innerHTML = Object.entries(her.weights).sort((a, b) => b[1] - a[1]).map(([n, w]) => `<span style="--w:${Math.round(w * 100)}%">${n}<b>${Math.round(w * 100)}</b></span>`).join('') + `<em>${['Left', 'Right'].map((n, i) => `${n} foot ${!her.ik ? 'free' : her.feet[i].step >= 0 ? 'stepping' : her.feet[i].on ? 'held' : 'moving'}`).join(' · ')}</em>`; };
function step(dt) {
  const g = pad(), k = (a, b) => (keys[a] ? 1 : 0) - (keys[b] ? 1 : 0), lx = st.look[0] + g[2] + k('ArrowRight', 'ArrowLeft'), ly = st.look[1] + g[3] + k('ArrowDown', 'ArrowUp'), mx = st.move[0] + g[0] + k('KeyD', 'KeyA'), my = -st.move[1] - g[1] + k('KeyW', 'KeyS'); const cu = (v) => v * Math.abs(v) ** .4, had = her.move, gear = gears(dt, Math.hypot(mx, my), keys.ShiftLeft || keys.ShiftRight);
  her.ik = on.ik !== false; const over = Math.hypot(lx, ly); pushed = over > .9 ? Math.min(1, pushed + dt / .45) : Math.max(0, pushed - dt / .12); if ((lx || ly) && !behind) turn(cu(lx) * (80 + 65 * pushed) * dt, cu(ly) * (52 + 14 * pushed) * dt);
  const was = [her.x, her.z]; her.step(dt, view.free ? 0 : mx, view.free ? 0 : my, view.free ? view.yaw : heading(mx, my), gear); settle(dt); if (her.move !== had) picked(); sweat += ((her.v / TALL > 2.1 ? 1 : HOT) - sweat) * (1 - Math.exp(-dt / (her.v / TALL > 2.1 ? 9 : 45))); hang.swing(dt, time, [her.x, her.z], dt > 0 ? [(her.x - was[0]) / dt, (her.z - was[1]) / dt] : [0, 0]);
  if (her.away && !wasAway) want.el = Math.max(want.el, RISE - 2); wasAway = her.away;
  if (view.free) { const { r, F } = basis(view.yaw, 0), s = 9.5 * dt, up = k('KeyE', 'KeyQ') * 6 * dt; if (mx || my || up) view.c = stand(view.c, [view.c[0] + (r[0] * mx + F[0] * my) * s, view.c[1] + up, view.c[2] + (r[2] * mx + F[2] * my) * s]); }
  else { const e = 1 - Math.exp(-dt * 11); view.az += (want.az - view.az) * e; view.el += (want.el - view.el) * e; const q = chase(dt); view.c = q.c; view.yaw = q.yaw + .12 * Math.sin(time * .5); view.pitch = q.pitch + .1 * Math.sin(time * .67 + 1); }
}

// ------------------------------------------------------------------ loop: the picture size follows what the phone manages
let last = 0, acc = 0, cnt = 0; const size = () => { const d = Math.min(devicePixelRatio || 1, fine.full ? 3 : 2), w = Math.round(innerWidth * d), h = Math.round(innerHeight * d); if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; } const m = Math.min(1, Math.sqrt(fine.dots * 1e6 / (w * h))) * quality.scale; return [Math.max(320, Math.round(w * m / 2) * 2), Math.max(180, Math.round(h * m / 2) * 2)]; };
const quality = makeQuality({ apply: setLevel, forced: Q.has('shot') ? Q.get('q') || 'high' : Q.get('q') }); let panel = null;
function frame(t) {
  requestAnimationFrame(frame); const dt = Math.min(.1, (t - last) / 1000 || .016); last = t; if (document.hidden) return; time += dt; step(dt); showTree(); draw(...size()); acc += dt; cnt++;
  if (acc > 1) { const f = cnt / acc; acc = cnt = 0; quality.pace(f); panel.show(f, `${rt.w}×${rt.h}`); $('#info').textContent = `${Math.round(f)} fps · ${rt.w}×${rt.h} · ${quality.level}`; }
}
if (!gl) fail('This browser cannot show the 3D scene (WebGL 2 is missing).');
else load().then(() => {
  quality.start(); panel = settingsPanel(quality, $); fillMoves(); $('#hud').classList.toggle('tools', Q.has('tools')); $('#hud').hidden = false; $('#load').classList.add('done'); $('#reset').click();
  window.__lab = { lens, look: (b) => { behind = b ? 1 : 0; }, hang, quality, her, poseAt: her.poseAt, room, within, head, st, click, go(x, y, seconds, each, gear = 0) { const seen = []; st.move = [x, -y]; click.n = gear; click.since = click.off = 0; for (let i = 0; i < Math.round(seconds * 30); i++) { time += 1 / 30; step(1 / 30); if (each) seen.push([her.x, her.z, her.h, ['idle', 'walk', 'run', 'sprint'].indexOf(her.state), ...view.c, boom, ...her.feet.flatMap((f) => [f.ball[0], f.ball[1], f.low, +f.down])]); } st.move = [0, 0]; return seen; }, film(x, y, frames, gear, look) { for (let i = 0; i < frames; i++) { view.free = false; if (look) view.yaw = look.yaw; this.go(x, y, 1 / 30, false, gear); if (look) Object.assign(view, look(her, view)); draw(cv.width, cv.height); } }, view, want, on, G, setFree, turn, still(o, w, h) { Object.assign(view, o); time = o.time ?? 0; sunK = on.sun ? 1 : .2; draw(w || cv.width, h || cv.height); }, ROOM, stand, project(p, w, h) { const { r, U, F } = basis(view.yaw, view.pitch), v = sub(p, view.c), z = dot(v, F), asp = w / h, fy = zoom * (view.lens || 1) / Math.tan(FOV_Y * D2R / 2) * lens(asp); return [(dot(v, r) * fy / asp / z * .5 + .5) * w, (.5 - dot(v, U) * fy / z * .5) * h, z]; }, follow(az, el) { Object.assign(view, followPose(az, el), { az, el }); }, fps: () => $('#info').textContent };
  if (Q.has('shot')) { size(); document.body.dataset.ready = 1; } else requestAnimationFrame(frame);
}).catch((e) => { console.error(e); fail('The scene could not be loaded. ' + e.message); });
cv.addEventListener('webglcontextlost', (e) => { e.preventDefault(); fail('The 3D view was closed by the phone. Reload the page to open it again.'); });
