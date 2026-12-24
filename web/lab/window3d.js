// The window scene as a real 3D place: a modelled room, captured detail, Lucia as her own layer, a living yard and one sun for all of them.
// Room axes: x right along the window wall, y up, z from the glass into the room. The main game does not load this file.
import * as sound from './sound.js';
import { who, walk, camera, toHer, wrap, free, rest, settle, AX, PSI } from './walk.js';
const $ = (q) => document.querySelector(q), Q = new URLSearchParams(location.search), D2R = Math.PI / 180;
const cv = $('#view'), DIR = new URL('w3d/', import.meta.url);
const fail = (m) => { const e = $('#err'); e.textContent = m; e.hidden = false; $('#load').classList.add('done'); };
const gl = cv.getContext('webgl2', { antialias: false, alpha: false, depth: false, powerPreference: 'high-performance', preserveDrawingBuffer: Q.has('shot') });
const on = { detail: true, cell: true, figure: true, yard: true, sun: true, clay: false };

// ------------------------------------------------------------------ small maths
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const norm = (a) => { const l = Math.hypot(...a) || 1; return a.map((v) => v / l); }, clamp = (v, a, b) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t;
const HEAD = [-1.32, 1.33, 4.81], FOV_Y = 49;            // where she stands; the recorded camera's opening angle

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
// her pose: sway of head, both shoulders and ponytail as followed in a recording; the head can turn on its own
const POSE = `const vec2 SPINE=vec2(-1.33,4.71);uniform float uTurn;
float turnAt(vec3 w){float k=clamp((w.y+2.5)/2.5,0.,1.);return uTurn*k*k*k*(k*(k*6.-15.)+10.);}
uniform sampler2D uMove;uniform vec4 uBox;uniform vec2 uRt;vec2 moved(vec3 w){vec2 g=vec2(textureSize(uMove,0))-1.,p=clamp(vec2((dot(w.xz-vec2(-1.32,4.81),uRt)-uBox.x)/(uBox.y-uBox.x),(w.y-uBox.z)/(uBox.w-uBox.z)),0.,.9999)*g;ivec2 i=ivec2(p);vec2 f=p-vec2(i);return mix(mix(texelFetch(uMove,i,0).xy,texelFetch(uMove,i+ivec2(1,0),0).xy,f.x),mix(texelFetch(uMove,i+ivec2(0,1),0).xy,texelFetch(uMove,i+ivec2(1,1),0).xy,f.x),f.y);}
vec3 pose(vec3 w){vec2 d=moved(w)*smoothstep(-16.2,-3.,w.y);float a=turnAt(w);vec2 q=w.xz-SPINE;w.xz=SPINE+vec2(cos(a)*q.x+sin(a)*q.y,-sin(a)*q.x+cos(a)*q.y)+uRt*d.x;w.y+=d.y;return w;}
`;
// her joints and the light where she stands. 'body' axes: x to her right, z out of her back, turned from the room's axes by the way she stands at the window
const RIG = `const vec3 AX=vec3(${AX[0]},0.,${AX[2]});const vec2 PS=vec2(${Math.cos(PSI * D2R)},${Math.sin(PSI * D2R)});uniform vec2 uHd;uniform vec3 uAt;uniform vec4 uGait,uHem;uniform vec2 uRoll;uniform float uRoom,uSunR;uniform sampler2D uLight;uniform vec4 uGrid;uniform vec3 uCells;uniform vec3 uEx;uniform vec3 uL;uniform vec2 uWin;
vec3 toBody(vec3 p){vec2 d=p.xz-AX.xz;return vec3(d.x*PS.x-d.y*PS.y,p.y,d.x*PS.y+d.y*PS.x);}vec3 fromBody(vec3 q){return vec3(q.x*PS.x+q.z*PS.y,q.y,-q.x*PS.y+q.z*PS.x)+AX;}
vec3 dirBody(vec3 d){return vec3(d.x*PS.x-d.z*PS.y,d.y,d.x*PS.y+d.z*PS.x);}vec3 dirRoom(vec3 q){vec2 d=vec2(q.x*PS.x+q.z*PS.y,-q.x*PS.y+q.z*PS.x);return vec3(d.x*uHd.x+d.y*uHd.y,q.y,-d.x*uHd.y+d.y*uHd.x);}
vec3 inRoom(vec3 p){vec2 d=p.xz-AX.xz;return vec3(AX.x+uAt.x+d.x*uHd.x+d.y*uHd.y,p.y,AX.z+uAt.z-d.x*uHd.y+d.y*uHd.x);}
vec3 rx(vec3 v,float a){float c=cos(a),s=sin(a);return vec3(v.x,v.y*c-v.z*s,v.y*s+v.z*c);}
vec3 rz(vec3 v,float b){float c=cos(b),s=sin(b);return vec3(v.x*c-v.y*s,v.x*s+v.y*c,v.z);}
void carry(inout vec3 q,inout vec3 n){float y=q.y,h=smoothstep(-.75,.1,y),up=smoothstep(-7.4,-2.2,y),a=mix(uGait.x,uGait.y,up)*(1.-h),c=cos(a),s=sin(a),b=-mix(uRoll.x,uRoll.y,up)*(1.-.6*h)*smoothstep(-8.3,-6.8,y);q.xz=vec2(q.x*c+q.z*s,-q.x*s+q.z*c);n.xz=vec2(n.x*c+n.z*s,-n.x*s+n.z*c);const vec3 P=vec3(0.,-7.4,0.);q=P+rz(q-P,b);n=rz(n,b);q.x+=uGait.z;q.z-=uGait.w*(y+8.)*step(-8.,y);q.y+=uAt.y+.032*uHem.w*smoothstep(-4.5,-1.2,y);}
// light on her: solved from the recordings (pipeline/recon3d/v3/solve.py). A grid over the room keeps how much comes from each of six sides; the sunbeams through the windows are added on top
vec3 roomLight(vec3 W,vec3 n){vec2 g0=clamp((W.xz-uGrid.xy)/uGrid.zw,vec2(0.),vec2(uCells.xy)-1.),f0=fract(g0);g0=floor(g0)+f0*f0*(3.-2.*f0)+.5;vec3 E=vec3(0.),q=n*n;
#define SIDE(k) (textureLod(uLight,vec2(g0.x/uCells.x,(g0.y+uCells.y*float(k))/(uCells.y*6.)),0.).rgb)
vec3 a0=n.x>0.?SIDE(0):SIDE(1),a1=n.y>0.?SIDE(2):SIDE(3),a2=n.z>0.?SIDE(4):SIDE(5);E=(a0*a0*q.x+a1*a1*q.y+a2*a2*q.z)*uCells.z;
// the sun reaches her through the upper half of each window only, as measured on her shirt (pipeline/recon3d/v3/sunwin.py)
for(int i=0;i<3;i++){vec2 e=W.xy-W.z*uL.xy/uL.z-vec2(23.*float(i),0.),g=abs(e);E+=uSunR*smoothstep(uWin.x+1.6,uWin.x-2.2,g.x)*smoothstep(uWin.y+.8,uWin.y-1.2,g.y)*smoothstep(-4.,1.4,e.y)*vec3(1.15,.61,.27)*max(dot(n,-uL),0.);}return E;}
vec3 lin(vec3 c){return mix(c/12.92,pow((c+.055)/1.055,vec3(2.4)),step(.04045,c));}vec3 srgb(vec3 c){c=max(c,0.);return mix(c*12.92,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c));}
`;
const S = {
  cell: [CAM + 'layout(location=0)in vec4 aP;layout(location=1)in vec3 aN;layout(location=2)in vec2 aU;uniform vec3 uLo,uHi;uniform vec2 uFuzz;out vec2 vU;out vec3 vN,vW;flat out float vM;void main(){vec3 w=mix(uLo,uHi,aP.xyz);vU=aU;vN=aN;vM=floor(aP.w*16.+.5);if(uFuzz.x>0.)w+=normalize(aN)*uFuzz.x*uFuzz.y;w.y-=uFuzz.x*uFuzz.x*uFuzz.y*.7;vW=w;gl_Position=proj(w);}',
    `in vec2 vU;in vec3 vN,vW;flat in float vM;uniform sampler2D uT,uShare;uniform float uSun,uClay;uniform vec3 uC;uniform vec2 uFuzz;out vec4 o;
    float h2(vec2 p){p=fract(p*vec2(.1031,.1030));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.y);}float n2(vec2 x){vec2 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
    void main(){vec3 n=normalize(vN);vec3 an=abs(n);vec2 q=an.z>an.x&&an.z>an.y?vW.xy:an.y>an.x?vW.xz:vW.zy;float far=length(uC-vW);
      if(uFuzz.x>0.){ // one layer of the pile: little tufts that thin out towards their tips
        float sz=vM<1.5?.056:.05;vec2 g=mat2(.92,.39,-.39,.92)*q/sz+vec2(n2(q*5.),n2(q*5.+7.))*3.2;vec2 c=floor(g);float r=h2(c);vec2 d=fract(g)-.5-(vec2(h2(c+3.),h2(c+9.))-.5)*.5;float len=(.35+.65*r)*(.45+.75*n2(q*1.7));if(len<uFuzz.x||length(d)>mix(.62*(1.-uFuzz.x*.75),.9,smoothstep(9.,24.,far))||uClay>.5)discard;if(far<4.&&r<(4.-far)*.6)discard;}
      if(uClay>.5){vec3 v=normalize(uC-vW);float k=.18+.62*max(dot(n,normalize(vec3(-.35,.75,.6))),0.)+.2*max(dot(n,v),0.);o=vec4(vec3(.86,.83,.8)*k,1);return;}
      vec3 c=texture(uT,vU).rgb;float s=texture(uShare,vU).r;
      // fine grain that a picture taken from across the room cannot hold; it fades in as you come close
      float near=clamp(1.-(far-5.)/20.,0.,1.);if(vM>.5&&near>0.){float a;if(vM<1.5)a=.34*(n2(q*13.)-.5)+.30*(n2(q*27.)-.5);else if(vM<2.5)a=.26*(n2(q*vec2(9.,30.))-.5)+.2*(n2(q*34.)-.5);else if(vM<3.5)a=.07*(n2(q*22.)-.5)+.06*(n2(q*4.)-.5);else if(vM<4.5)a=.10*(n2(q*17.)-.5)+.06*(n2(q*41.)-.5);else if(vM<5.5)a=.20*(n2(q*11.)-.5)+.16*(n2(q*29.)-.5);else a=.10*(sin(q.x*46.)*sin(q.y*46.))+.12*(n2(q*18.)-.5);c*=1.+a*near;}
      float ff=smoothstep(9.,24.,far);if(uFuzz.x>0.)c*=mix(.80+.42*uFuzz.x,.98,ff);else if(uFuzz.y>0.)c*=mix(.86,.97,ff);
      c*=mix(1.,uSun,s);o=vec4(c,1);}`],
  yard: [CAM + 'layout(location=0)in vec3 aP;layout(location=1)in vec2 aU;out vec2 vU;out vec3 vW;uniform vec3 uEye0;void main(){vU=aU;vec3 p=uC+normalize(aP-uEye0)*420.;vW=p;gl_Position=proj(p);}',
    `in vec2 vU;in vec3 vW;uniform sampler2D uT;uniform vec3 uC,uGain;uniform float uSun,uClay;out vec4 o;
    float h(vec2 p){p=fract(p*vec2(.3183,.3678)+.1);p*=17.;return fract(p.x*p.y*(p.x+p.y));}float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
    void main(){vec2 g=(uC+(vW-uC)*(uC.z/(uC.z-vW.z))).xy;if(uClay>.5){float k=clamp(-vW.z/170.,0.,1.);vec2 q=fract(vU*vec2(36.,28.));float l=step(.93,max(q.x,q.y));o=vec4(mix(vec3(.75,.55,.4),vec3(.3,.35,.5),k)*(1.-.35*l),1);return;}
    float a=ns(g*7.),b=ns(g*7.+31.);vec2 w=(vec2(a,b)-.5)*.0005;vec3 c=texture(uT,vU+w).rgb*uGain;
    vec2 d=vec2(g.x*1.02+g.y,g.x*1.02-g.y)/.335;vec2 e=abs(fract(d)-.5);float px=fwidth(d.x)+1e-4;vec2 l=1.-smoothstep(vec2(.010),vec2(.010+px*1.),.5-e);float m=max(l.x,l.y)*clamp(.07/px,0.,1.);float lum=dot(c,vec3(.3,.55,.15));vec3 wire=mix(vec3(.86,.6,.33),c*.82,smoothstep(.45,.8,lum));c=mix(c,wire,m*mix(.34,.42,smoothstep(.45,.8,lum)));
    c*=mix(.42,1.,uSun);o=vec4(c,1);}`],
  detail: ['uniform mat3 uR;uniform vec3 uC;uniform vec4 uP;uniform vec2 uV;uniform usampler2D uD;uniform vec3 uSet;layout(location=0)in vec2 aQ;layout(location=1)in uint aI;out vec4 vK;out vec2 vQ;' +
    'void main(){gl_Position=vec4(2.,2.,2.,1.);ivec2 c=ivec2(int(aI&1023u)<<1,int(aI>>10));uvec4 a=texelFetch(uD,c,0),b=texelFetch(uD,c+ivec2(1,0),0);vec3 v=uR*(uintBitsToFloat(a.xyz)-uC);float z=v.z;if(z<.6)return;vec2 ce=vec2(v.x*uP.x,v.y*uP.y)/z;if(abs(ce.x)>1.25||abs(ce.y)>1.3)return;' +
    'vec2 u1=unpackHalf2x16(b.x),u2=unpackHalf2x16(b.y),u3=unpackHalf2x16(b.z);mat3 S=mat3(u1.x,u1.y,u2.x,u1.y,u2.y,u3.x,u2.x,u3.x,u3.y)/64.;S=uR*S*transpose(uR);vec2 f=uP.xy*uV*.5;mat3x2 J=mat3x2(f.x/z,0.,0.,f.y/z,-f.x*v.x/(z*z),-f.y*v.y/(z*z));mat2 s=J*S*transpose(J);s[0][0]+=.22;s[1][1]+=.22;' +
    'float m=(s[0][0]+s[1][1])*.5,r=length(vec2((s[0][0]-s[1][1])*.5,s[0][1]));float l1=m+r,l2=max(m-r,.05);vec2 e=normalize(vec2(s[0][1],l1-s[0][0])+vec2(1e-6,0.));vec2 A=min(sqrt(l1),300.)*e,B=min(sqrt(l2),300.)*vec2(e.y,-e.x);uint k=a.w;vK=vec4(float(k&255u),float((k>>8)&255u),float((k>>16)&255u),float(k>>24))/255.;vK.a*=smoothstep(1.4,3.6,z)*(b.w==0u?uSet.x:b.w==1u?uSet.y:uSet.z);if(vK.a<.012)return;vQ=aQ*2.9;vec2 p=ce+(vQ.x*A+vQ.y*B)/(uV*.5);const float n=.1,F=700.;float q=max(z-2.2,.12);gl_Position=vec4(p,(F+n)/(F-n)-2.*F*n/(F-n)/q,1.);}',
    'in vec4 vK;in vec2 vQ;uniform float uSun,uFade;out vec4 o;void main(){float e=dot(vQ,vQ);if(e>8.4)discard;float a=vK.a*exp(-.5*e)*uFade;vec3 c=vK.rgb;float w=clamp((c.r-c.b)*2.6,0.,1.);c*=mix(1.,uSun,w*.8+.1);o=vec4(c*a,a);}'],
  // she is one surface that bends from each recorded angle into the next: every vertex knows its place in both, and how far it has turned decides where between the two it stands
  figure: [CAM + POSE + RIG + `layout(location=0)in vec3 aA;layout(location=1)in vec3 aB;layout(location=2)in vec2 aU;layout(location=3)in vec2 aW;uniform vec3 uLo,uHi;uniform vec3 uAz,uHair[6];uniform vec2 uEnd;out vec2 vU,vW;out float vT,vY;out vec3 vE,vQ,vN,vP,vA0,vB0;
    void main(){vec3 a=mix(uLo,uHi,aA),b=mix(uLo,uHi,aB);float t=(uAz.x-turnAt(a)*57.29578-uAz.y)/(uAz.z-uAz.y);vT=t;float k=clamp(t,uEnd.x>.5?0.:-.35,uEnd.y>.5?1.:1.35);vU=aU;vW=aW*1.5-.25;vec3 p=mix(a,b,k);vY=p.y;p=pose(p);vec3 q=toBody(p);vQ=q;vA0=dirRoom(vec3(1.,0.,0.));vB0=dirRoom(vec3(0.,0.,1.));
    vec3 n=mix(normalize(vec3(q.x*.8,.35,max(q.z,.2))),normalize((p-vec3(-1.3,1.15,4.85))*vec3(1.,.85,1.)*mat3(PS.x,0.,-PS.y,0.,1.,0.,PS.y,0.,PS.x)),smoothstep(-.9,.1,q.y));
    if(uRoom>0.){q.y-=max(-.05-q.y,0.)*uRoom*(.14+.34*smoothstep(12.,42.,uAz.x))*smoothstep(.25,.95,q.z);float hy=clamp((-.05-q.y)/.62,0.,4.999);int hi=int(hy);vec3 hd=mix(uHair[hi],uHair[hi+1],fract(hy))*smoothstep(.25,.95,q.z)*smoothstep(.1,-.3,q.y)*uRoom;carry(q,n);q+=hd;n=normalize(n+vec3(hd.x,0.,hd.z)*.35);p=fromBody(q);vec3 r=dirRoom(n);vN=r;vP=inRoom(p);vE=roomLight(vP,r);}else{vE=vec3(1.);vN=n;vP=p;}
    gl_Position=proj(p);const float N=.1,f=700.;float d=max(gl_Position.w-1.5,.12);gl_Position.z=((f+N)/(f-N)-2.*f*N/(f-N)/d)*gl_Position.w;}`,
    RIG + `in vec2 vU,vW;in float vT,vY;in vec3 vE,vQ,vN,vP,vA0,vB0;uniform sampler2D uT0,uT1,uG0,uG1;const float uHairK=2.1;uniform float uA,uSun,uClay,uSolid;uniform vec2 uEnd;uniform vec3 uEye;out vec4 o;
    float h2(vec2 p){p=fract(p*vec2(.3183,.3678)+.1);p*=17.;return fract(p.x*p.y*(p.x+p.y));}float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
    // single hairs: over the head they all run to the tie, below it they hang down in waves. x: light and dark strands, yzw: the way a hair runs, in the room
    vec4 strands(vec3 q){vec3 d=q-vec3(-.17,.05,.79);float s=length(d),tail=smoothstep(.12,-.35,d.y)*smoothstep(-.3,.25,d.z),wave=.10*sin(q.y*2.6+q.x*2.)+.05*sin(q.y*6.1+q.z*3.)+.30*(n2(vec2(q.x*2.2+4.,q.y*1.5))-.5)+.12*(n2(vec2(q.x*6.,q.y*3.2+8.))-.5);float a=atan(d.x,d.y+.02)+.05*sin(s*3.1)+.10*(n2(vec2(d.x*2.2+d.y*1.6,s*1.3))-.5),u0=a*15.,u1=(q.x+wave)*13.;
      vec2 p0=vec2(u0,s*.55),p1=vec2(u1,q.y*.35);float f=1.-smoothstep(.25,1.1,length(fwidth(q))*30.),g=1.-smoothstep(.25,1.1,length(fwidth(q))*12.);float k0=(n2(p0*vec2(1.1,1.))-.5)*.40+(n2(p0*vec2(4.,1.7)+9.)-.5)*.62*g+(n2(p0*vec2(11.,2.3)+31.)-.5)*.85*f,k1=(n2(p1*vec2(.8,1.)+3.)-.5)*.70+(n2(p1*vec2(3.,1.6)+17.)-.5)*.62*g+(n2(p1*vec2(9.,2.)+41.)-.5)*.85*f;
      vec3 t=normalize(mix(d,vec3(-.26*cos(q.y*2.6+q.x*2.)-.3*cos(q.y*6.1+q.z*3.)*.5,-1.,.18),tail));return vec4(mix(k0,k1,tail),t);}
    void main(){if((vT<-.07&&uEnd.x<.5)||(vT>=1.07&&uEnd.y<.5))discard;float w=smoothstep(.1,.9,vT);vec4 a=texture(uT0,vU),b=texture(uT1,vW);a.rgb*=a.a;b.rgb*=b.a;vec4 t=mix(a,b,w);
    vec3 c=t.a>0.?t.rgb/t.a:vec3(0.);if(uClay>.5)c=vec3(.8,.62,.5)*(.5+.5*dot(c,vec3(.4)));float s=clamp((c.r-c.b)*2.4,0.,1.);c*=mix(1.,uSun,s*.75+.1);t=vec4(c*t.a,t.a);
    {a=texture(uG0,vU);b=texture(uG1,vW);a.rgb*=a.a;b.rgb*=b.a;vec4 g=mix(a,b,w);{vec2 e=min(vU,1.-vU);g*=smoothstep(.002,.012,min(e.x,e.y));}t*=(1.-uRoom)*clamp(g.a/max(t.a,.02),0.,1.); // the shirt in the window picture gives way at once to the shirt she wears in the room, her hair and neck change over softly
      if(g.a>.004&&uRoom>0.){vec3 l=lin(g.rgb/g.a);float hh=1.-smoothstep(.075,.13,l.g),el=dot(vE,vec3(.3,.5,.2)),lit=smoothstep(.06,.24,el);vec4 h=strands(vQ);vec3 n=normalize(vN),v=normalize(uEye-vP),T=normalize(vA0*h.y+vec3(0.,h.z,0.)+vB0*h.w);T=normalize(T-n*dot(T,n)*.8+n*(h.x*.35-.05));
        vec3 L=normalize(vec3(0.,1.,0.)+v*.35),H=normalize(L+v);float c0=dot(T,H),s0=sqrt(max(0.,1.-c0*c0)),up=smoothstep(-.35,.8,n.y),thin=pow(1.-abs(dot(n,v)),2.);float sp=pow(s0,90.)*.55+pow(s0,14.)*.16;
        l=mix(l*vec3(1.12,1.2,1.22),mix(vec3(.046,.039,.032),l,mix(.80,1.05,lit))*mix(uHairK,.72,lit)*(1.+.95*h.x),hh);vec3 vE2=mix(vE,vec3(el)*vec3(.99,1.,1.02),mix(.35,.72,hh)*(1.-lit))*mix(vec3(1.),vec3(1.16,1.,.84),lit*hh);
        vec3 sh=vE2*(sp*(.35+.65*up)*(1.+1.4*h.x)+thin*.10)*vec3(.30,.275,.24)*mix(1.,.62,lit)*hh;t+=vec4(srgb(max(l*vE2+sh,0.))*uEx,1.)*g.a*uRoom;}}
    float al=t.a*uA;if(t.a<.004||al<uSolid)discard;o=vec4(t.rgb*uA,al);}`],
  // the rest of her: shirt with its print, seams and weave, the white undershirt, hands, trousers, shoes; bent at hip, knee, ankle, shoulder and elbow
  legs: [CAM + POSE + RIG + `layout(location=0)in vec4 aP;layout(location=1)in vec4 aN;layout(location=2)in vec4 aK;uniform vec3 uLo,uHi;uniform vec3 uLeg[2];uniform vec2 uArm[2],uLeg2[2];out vec3 vE,vK,vO,vW,vN;out float vA;out vec2 vF;flat out float vM;
    void bend(inout vec3 q,inout vec3 n,vec3 c,float a){q=c+rx(q-c,a);n=rx(n,a);}
    void main(){vM=floor(aK.a*255.+.5);vec3 p0=mix(uLo,uHi,aP.xyz),p=pose(p0),q=toBody(p),r=toBody(p0),n=dirBody(aN.xyz);vO=r;vA=aP.w;int s=r.x>0.?1:0;vec3 L=uLeg[s];vec2 A=uArm[s],Z=uLeg2[s];float x=abs(r.x),y=r.y,sd=float(s)*2.-1.;vF=vec2(-L.y,A.y);
    if(vM>2.5){float soft=vM>3.5?1.:mix(smoothstep(-.05,.30,x),1.,smoothstep(-8.6,-9.6,y));if(vM>3.5){float c=cos(Z.y),e=sin(Z.y);vec2 o=vec2(sd*.98,.1),d=q.xz-o;q.xz=o+vec2(d.x*c+d.y*e,-d.x*e+d.y*c);n.xz=vec2(n.x*c+n.z*e,-n.x*e+n.z*c);}bend(q,n,vec3(0.,-15.5,.1),L.z*(vM>3.5?1.:smoothstep(-15.,-15.9,y)));bend(q,n,vec3(0.,-11.6,-.1),L.y*(vM>3.5?1.:smoothstep(-10.5,-12.6,y)));bend(q,n,vec3(0.,-7.9,0.),L.x*(vM>3.5?1.:smoothstep(-6.8,-9.2,y)*soft));float b=Z.x*(vM>3.5?1.:smoothstep(-6.8,-9.2,y)*soft);vec3 H=vec3(sd*.86,-7.9,0.);q=H+rz(q-H,b);n=rz(n,b);q.y+=uHem.z*exp(-pow((y+8.2)/1.4,2.));}
    else if(vM>.5){bend(q,n,vec3(0.,-5.05,.24),A.y*(vM>1.5?1.:smoothstep(-4.55,-5.5,y)));bend(q,n,vec3(0.,-1.66,.34),A.x);}
    else{bend(q,n,vec3(0.,-1.66,.34),A.x*aN.w);bend(q,n,vec3(0.,-7.9,0.),mix(uLeg[0].x,uLeg[1].x,smoothstep(-1.1,1.1,r.x))*.40*smoothstep(-5.9,-7.7,y));float w=smoothstep(-3.4,-7.6,y);q.xz+=uHem.xy*w*sqrt(w);q.y+=uHem.z*(exp(-pow((y+2.6)/1.1,2.))+exp(-pow((y+6.8)/1.3,2.)))*(1.-aN.w);q+=n*.030*uHem.w*exp(-pow((y+2.4)/1.4,2.))*(1.-aN.w);}
    carry(q,n);p=fromBody(q);vec3 m=dirRoom(n);vN=m;vW=inRoom(p);vK=aK.rgb*aK.rgb*.5;vE=uRoom>0.?roomLight(vW,m)*mix(aP.w,1.,.12):vec3(0.);gl_Position=proj(p);}`,
    RIG + `in vec3 vE,vK,vO,vW,vN;in float vA;in vec2 vF;flat in float vM;uniform sampler2D uShirt,uWeave;uniform float uSun,uClay,uA;uniform vec3 uEye;out vec4 o;float h3(vec3 p){p=fract(p*.3183+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
    void main(){float d=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453);if(d>uA)discard;vec3 n=normalize(vN),v=normalize(uEye-vW);float far=length(uEye-vW);if(uClay>.5){o=vec4(vec3(.62,.5,.42)*(.4+.6*abs(dot(n,v))),1);return;}
    vec3 alb=vM<.5?vec3(.90,.156,.075):vM<1.5?vec3(.69,.70,.65):vM<2.5?vec3(.36,.20,.135):vM<3.5?vec3(.40,.066,.024):vec3(.60,.585,.54);float cloth=step(vM,1.5)+step(2.5,vM)*step(vM,3.5),fine=clamp(1.-(far-7.)/16.,0.,1.),k=1.;float ang=atan(vO.x,vO.z);vec2 cu=vec2(ang*1.7,vO.y)/.26;vec2 gx=dFdx(cu),gy=dFdy(cu);if(abs(gx.x)>8.)gx.x=0.;if(abs(gy.x)>8.)gy.x=0.;
    if(cloth>.5)k+=(textureGrad(uWeave,cu,gx,gy).r-.5)*(vM>.5&&vM<1.5?.07:.11)+.16*(n3(vO*vec3(1.6,.8,1.6))-.5)+.06*(n3(vO*vec3(9.,5.,9.))-.5);
    if(vM<.5){vec2 u=vec2(ang/6.2831853+.5,(vO.y+.5)/-7.6);vec2 ux=dFdx(u),uy=dFdy(u);if(abs(ux.x)>.5)ux.x=0.;if(abs(uy.x)>.5)uy.x=0.;vec3 t=textureGrad(uShirt,u,ux,uy).rgb;float back=step(0.,vO.z)*smoothstep(1.75,1.62,abs(vO.x));k+=(t.g-.502)*.30*mix(.35,1.,fine)+(t.b-.502)*1.75*step(0.,vO.z)*(1.-smoothstep(1.35,1.7,abs(vO.x))*step(-4.3,vO.y));alb*=mix(1.,.16,smoothstep(.36,.62,t.r)*back);k*=1.-.34*uRoom*exp(-pow(abs(vO.x-.1)/.95,2.)-pow((vO.y+2.1)/1.7,2.))*step(0.,vO.z);}
    if(vM>2.5&&vM<3.5)k+=clamp(vF.x,0.,1.2)*.34*exp(-pow((vO.y+11.7)/1.05,2.))*sin(vO.y*8.5+sin(ang*2.)*1.5+ang)+clamp(vF.x,0.,1.)*.16*exp(-pow((vO.y+14.6)/.9,2.))*sin(vO.y*7.+ang*2.); // creases come and go with the bend: knee, elbow, and the waist when hips and shoulders turn against each other
    if(vM>.5&&vM<1.5)k+=clamp(vF.y+.25,0.,1.)*.26*exp(-pow((vO.y+5.1)/.62,2.))*sin(vO.y*12.+ang*2.);
    if(vM<.5)k+=clamp((uGait.y-uGait.x)*2.6,-.3,.3)*exp(-pow((vO.y+5.1)/1.5,2.))*sin(vO.y*2.6+ang*3.5);
    if(vM>1.5&&vM<2.5)k+=.10*(n3(vO*vec3(6.,6.,6.))-.5);
    float rim=pow(1.-clamp(dot(n,v),0.,1.),3.)*cloth;vec3 wl=vK*mix(1.,uSun,.6)*(.45+.55*vA)*(1.+rim*.35*vec3(1.2,1.,.8)),rl=vE*(1.+rim*.05);vec3 c=alb*max(k,.1)*mix(wl*(vM<.5?vec3(.733,.91,.82):vec3(1.,.95,1.1)),rl,uRoom);c+=max(c.r-.36,0.)*vec3(-.12,.15,.075)*uRoom*(1.-step(.5,vM)*step(vM,1.5));o=vec4(srgb(c)*mix(vec3(1.),uEx,uRoom),1);}`],
  shade: [CAM + 'uniform vec3 uO;out vec2 vP;void main(){vP=(vec2(gl_VertexID&1,gl_VertexID>>1)*2.-1.)*5.5;gl_Position=proj(vec3(uO.x+vP.x,-16.31,uO.z+vP.y));}',
    'in vec2 vP;uniform vec3 uO,uF[2];uniform vec2 uHd;uniform float uA;out vec4 o;void main(){float s=.40*exp(-dot(vP,vP)/6.5);for(int i=0;i<2;i++){vec2 d=vP+uO.xz-uF[i].xy;d=vec2(d.x*uHd.x-d.y*uHd.y,d.x*uHd.y+d.y*uHd.x);float l=uF[i].z;s+=(.62*exp(-dot(d*vec2(1.25,.62),d*vec2(1.25,.62))/(.55+l*.9)))/(1.+l*1.6);}s*=smoothstep(5.4,3.2,length(vP));o=vec4(vec3(1.-min(s,.8)*uA*vec3(.92,.97,1.)),1);}'],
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
  J = await (await fetch(new URL('scene.json', DIR))).json(); total = 14 + J.figure.views.length * 2; Promise.all([get('sound.m4a', 'arrayBuffer'), get('room.m4a', 'arrayBuffer')]).then(([a, b]) => sound.prepare(J.sound, a, b)).catch(() => {});
  for (const k in S) P[k] = prog(...S[k], k);
  const [legs, cell, detail, fig, yard, atlas, share, still, ...faces] = await Promise.all([get('legs.bin', 'arrayBuffer'), get('cell.bin', 'arrayBuffer'), get('detail.bin', 'arrayBuffer'), get('figure.bin', 'arrayBuffer'), get('yard.bin', 'arrayBuffer'), image('atlas.webp', { mips: true }), image('share.webp'), image('yard.jpg'), ...J.figure.views.map((v) => image(v.f)), ...J.figure.views.map((v) => image(v.f.replace('f', 'g'))), image('shirt.webp', { mips: true }), image('weave.png', { mips: true })]);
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
  { const v = gl.createVertexArray(), n = J.legs.verts * 16; gl.bindVertexArray(v); buffer(new Uint8Array(legs, 0, n)); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.UNSIGNED_SHORT, true, 16, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.BYTE, true, 16, 8); gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 4, gl.UNSIGNED_BYTE, true, 16, 12); buffer(new Uint32Array(legs, n, J.legs.index), gl.ELEMENT_ARRAY_BUFFER); gl.bindVertexArray(null); G.legs = { v, n: J.legs.index }; }
  { // Lucia: for each pair of neighbouring angles one mesh with both places of every vertex
    const [nx, ny] = J.figure.grid, N = nx * ny, V = J.figure.views, P = new Uint16Array(fig, 0, V.length * N * 3), U = new Uint16Array(fig, V.length * N * 6, V.length * N * 2), uv = gridUV(nx, ny), idx = buffer(gridIndex(nx, ny), gl.ELEMENT_ARRAY_BUFFER), count = (nx - 1) * (ny - 1) * 6;
    G.figure = V.map((v, i) => ({ ...v, t: faces[i], g: faces[V.length + i] })); G.shirt = faces[V.length * 2]; G.weave = faces[V.length * 2 + 1]; { const l = J.light, d = new Uint8Array(l.nx * l.nz * 6 * 4); for (let i = 0; i < d.length / 4; i++) d.set([l.v[i * 3], l.v[i * 3 + 1], l.v[i * 3 + 2], 255], i * 4); G.light = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, G.light); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, l.nx, l.nz * 6, 0, gl.RGBA, gl.UNSIGNED_BYTE, d); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); } gl.bindTexture(gl.TEXTURE_2D, G.weave); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.REPEAT); gl.bindTexture(gl.TEXTURE_2D, G.shirt); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT); G.pairs = [];
    for (let i = 0; i < V.length - 1; i++) {
      const B = new Uint16Array(N * 3), at = (i + 1) * N * 3;
      for (let k = 0; k < N; k++) { const x = clamp((U[(i * N + k) * 2] / 65535 * 1.5 - .25) * (nx - 1), 0, nx - 1.001), y = clamp((U[(i * N + k) * 2 + 1] / 65535 * 1.5 - .25) * (ny - 1), 0, ny - 1.001), x0 = Math.floor(x), y0 = Math.floor(y), fx = x - x0, fy = y - y0, q = at + (y0 * nx + x0) * 3; for (let c = 0; c < 3; c++) B[k * 3 + c] = mix(mix(P[q + c], P[q + 3 + c], fx), mix(P[q + nx * 3 + c], P[q + nx * 3 + 3 + c], fx), fy); }
      const v = gl.createVertexArray(); gl.bindVertexArray(v); const put = (l, d, n, t, norm) => { buffer(d); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, n, t, norm, 0, 0); };
      put(0, P.slice(i * N * 3, (i + 1) * N * 3), 3, gl.UNSIGNED_SHORT, true); put(1, B, 3, gl.UNSIGNED_SHORT, true); put(2, uv, 2, gl.FLOAT, false); put(3, U.slice(i * N * 2, (i + 1) * N * 2), 2, gl.UNSIGNED_SHORT, true); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, idx); gl.bindVertexArray(null); G.pairs.push({ v, n: count });
    }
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
// Lucia's movement. sway: followed in a recording with a still camera, 5.4 s, closes on itself. turn: her head, in degrees, looking about now and then; kept to angles she was seen from.
const her = { turn: 0, fixed: null }, swayAt = (t) => { // the recorded movement of her whole back at this moment: a few shared shapes, each with its own curve through the recorded frames
  const m = J.move, K = m.k, f = ((t * m.fps) % m.n + m.n) % m.n, i = Math.floor(f), x = f - i, at = (q, k) => m.c[((q + m.n) % m.n) * K + k], N = m.grid[0] * m.grid[1] * 2, o = new Float32Array(N);
  for (let k = 0; k < K; k++) { const a = at(i - 1, k), b = at(i, k), c = at(i + 1, k), d = at(i + 2, k), v = (b + .5 * x * (c - a + x * (2 * a - 5 * b + 4 * c - d + x * (3 * (b - c) + d - a)))) / 127; for (let n = 0, s = k * N; n < N; n++) o[n] += v * m.b[s + n]; }
  return o; };
const GLANCE = [[0, 0], [3.2, 0], [4.1, 13], [6.4, 11], [7.5, 0], [10.5, 0], [11.3, -12], [13.2, -14], [14.4, 2], [17, 0], [18, 7], [19.6, 6], [20.8, 0], [23, 0]];
const glance = (t) => { t %= 23; let i = 0; while (GLANCE[i + 1][0] <= t) i++; const [a, x] = GLANCE[i], [b, y] = GLANCE[i + 1], k = (t - a) / (b - a); return mix(x, y, k * k * k * (k * (k * 6 - 15) + 10)); };
const posed = (p) => { gl.uniform1i(p.u.uMove, 7); gl.uniform4fv(p.u.uBox, J.move.box); gl.uniform2fv(p.u.uRt, J.move.right); gl.uniform1f(p.u.uTurn, her.turn * D2R); };
const moveHer = () => { const [w, h] = J.move.grid; gl.activeTexture(gl.TEXTURE7); if (!G.move) { G.move = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, G.move); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RG32F, w, h); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST); } gl.bindTexture(gl.TEXTURE_2D, G.move); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, w, h, gl.RG, gl.FLOAT, swayAt(time)); gl.activeTexture(gl.TEXTURE0); };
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
  if (on.yard) { const p = P.yard; gl.useProgram(p.p); bind(0, G.yard.t); if (G.yard.live && G.yard.m.readyState > 1 && G.yard.m.currentTime !== G.yard.at) { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, G.yard.m); G.yard.at = G.yard.m.currentTime; } gl.uniformMatrix3fv(p.u.uR, false, R); gl.uniform3fv(p.u.uC, C); gl.uniform4fv(p.u.uP, pr); gl.uniform1f(p.u.uSun, sunK); gl.uniform1f(p.u.uClay, clay); gl.uniform1i(p.u.uT, 0); gl.uniform3fv(p.u.uEye0, J.yard.eye); gl.uniform3fv(p.u.uGain, yardGain(view.yaw)); gl.bindVertexArray(G.yard.v); gl.drawElements(gl.TRIANGLES, G.yard.n, gl.UNSIGNED_SHORT, 0); }
  if (on.cell) { const p = P.cell; gl.useProgram(p.p); bind(0, G.cell.atlas); bind(1, G.cell.share); gl.uniformMatrix3fv(p.u.uR, false, R); gl.uniform3fv(p.u.uC, C); gl.uniform4fv(p.u.uP, pr); gl.uniform1f(p.u.uSun, sunK); gl.uniform1f(p.u.uClay, clay); gl.uniform1i(p.u.uT, 0); gl.uniform1i(p.u.uShare, 1); gl.uniform3fv(p.u.uLo, J.cell.lo); gl.uniform3fv(p.u.uHi, J.cell.hi); gl.bindVertexArray(G.cell.v);
    const [plain, wool, terry] = J.cell.fuzz; gl.uniform2f(p.u.uFuzz, 0, 0); gl.drawElements(gl.TRIANGLES, plain, gl.UNSIGNED_INT, 0); gl.uniform2f(p.u.uFuzz, 0, 1); gl.drawElements(gl.TRIANGLES, wool + terry, gl.UNSIGNED_INT, plain * 4);
    if (on.fuzz !== false && !clay) for (let i = 1, k = scale < .8 ? 4 : 7; i <= k; i++) { gl.uniform2f(p.u.uFuzz, i / k, .095); gl.drawElements(gl.TRIANGLES, terry, gl.UNSIGNED_INT, (plain + wool) * 4); if (i % 2) { gl.uniform2f(p.u.uFuzz, i / k, .06); gl.drawElements(gl.TRIANGLES, wool, gl.UNSIGNED_INT, plain * 4); } } }
  // everything of her is drawn from where the camera is as seen by her, so the same pictures serve wherever she walks
  const Cw = C, hc = Math.cos(who.h * D2R), hs = Math.sin(who.h * D2R), Rh = new Float32Array(9); for (let r = 0; r < 3; r++) { const x = R[r], y = R[3 + r], z = R[6 + r]; Rh[r] = x * hc - z * hs; Rh[3 + r] = y; Rh[6 + r] = x * hs + z * hc; } const Ch = toHer(C), room = who.room;
  const a = wrap(Math.atan2(Ch[0] - HEAD[0], Ch[2] - HEAD[2]) / D2R);
  const dist = Math.hypot(Ch[0] - HEAD[0], Ch[2] - HEAD[2]), show = clamp((a + 58) / 10, 0, 1) * clamp((88 - a) / 10, 0, 1) * clamp((dist - mix(4, 1.5, room)) / mix(1.2, .6, room), 0, 1) * clamp((75 - dist) / 5, 0, 1) * clamp((mix(7, 13, room) - Ch[1]) / 1.5, 0, 1) * clamp((Ch[1] + 5) / 2, 0, 1); G.show = show;
  const herCam = (p) => { cam(p); gl.uniformMatrix3fv(p.u.uR, false, Rh); gl.uniform3fv(p.u.uC, Ch); gl.uniform2f(p.u.uHd, hc, hs); gl.uniform3f(p.u.uAt, who.x, who.lift, who.z); gl.uniform4fv(p.u.uGait, who.gait); gl.uniform4fv(p.u.uHem, who.hem); gl.uniform2fv(p.u.uRoll, who.roll); gl.uniform1f(p.u.uRoom, room); { const g = exposure(), m = .3 * g[0] + .59 * g[1] + .11 * g[2]; gl.uniform3f(p.u.uEx, ...g.map((v) => (m / v) ** .6)); }   // the room's warmer tone deep inside is in its own colours already
    gl.uniform1f(p.u.uSunR, clamp((sunK - .2) / .8, 0, 1.1)); gl.uniform3fv(p.u.uL, Ld); gl.uniform2fv(p.u.uWin, J.window); { const l = J.light; bind(6, G.light); gl.uniform1i(p.u.uLight, 6); gl.uniform4f(p.u.uGrid, l.x[0], l.z[0], (l.x[1] - l.x[0]) / (l.nx - 1), (l.z[1] - l.z[0]) / (l.nz - 1)); gl.uniform3f(p.u.uCells, l.nx, l.nz, l.top); } if (p.u.uHair) gl.uniform3fv(p.u.uHair, who.hair); }; her.turn = clamp(her.fixed ?? glance(time), Math.max(-22, a - 50), Math.min(22, a + 26.5)); if (a > 50 || a < -26.5) her.turn = 0;
  if (on.figure && show > .01) moveHer();
  if (on.figure && on.body !== false && show > .01) { if (!clay) { const p = P.shade; gl.enable(gl.BLEND); gl.blendFunc(gl.ZERO, gl.SRC_COLOR); gl.depthMask(false); cam(p); gl.uniform3f(p.u.uO, AX[0] + who.x, 0, AX[2] + who.z); gl.uniform3fv(p.u.uF, who.feet.flat()); gl.uniform2f(p.u.uHd, Math.cos((who.h + PSI) * D2R), Math.sin((who.h + PSI) * D2R)); gl.uniform1f(p.u.uA, show); gl.bindVertexArray(null); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); gl.disable(gl.BLEND); gl.depthMask(true); }
    herCam(P.legs); posed(P.legs); bind(0, G.shirt); bind(1, G.weave); gl.uniform1i(P.legs.u.uShirt, 0); gl.uniform1i(P.legs.u.uWeave, 1); gl.uniform3fv(P.legs.u.uLeg, who.leg); gl.uniform2fv(P.legs.u.uArm, who.arm); gl.uniform2fv(P.legs.u.uLeg2, who.leg2); gl.uniform3fv(P.legs.u.uEye, Cw); gl.uniform1f(P.legs.u.uA, show); gl.uniform3fv(P.legs.u.uLo, J.legs.lo); gl.uniform3fv(P.legs.u.uHi, J.legs.hi); gl.bindVertexArray(G.legs.v); gl.drawElements(gl.TRIANGLES, G.legs.n, gl.UNSIGNED_INT, 0); }
  gl.depthMask(false); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  // the captured detail belongs to the corner at her window; further back it steps away and the model carries the room
  const h0 = clamp((17 - C[2]) / 4, 0, 1) * clamp((5.6 - C[0]) / 1.4, 0, 1) * clamp((C[1] + 5) / 2, 0, 1) * clamp((7 - C[1]) / 2, 0, 1); G.near = h0;
  if (on.detail && !clay && h0 > .01) {
    const d = G.detail, p = P.detail; if (!d.busy && dot(F, d.last) < .99985) { d.busy = true; d.last = F; const b = d.spare; d.spare = null; d.w.postMessage({ f: F, b }, b ? [b] : []); }
    if (d.n) { cam(p); gl.uniform2f(p.u.uV, w, h); gl.uniform1f(p.u.uFade, 1); gl.uniform3f(p.u.uSet, h0, 0, 0); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, d.t); gl.uniform1i(p.u.uD, 0); gl.bindVertexArray(d.v); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, d.n); }
  }
  if (on.figure && show > .01) {
    const V = G.figure, p = P.figure, m = V.length - 1, q = clamp(a, V[0].az - 6, V[m].az + 8), lo = Math.min(q, q - her.turn), hi = Math.max(q, q - her.turn); herCam(p); posed(p); gl.uniform3fv(p.u.uEye, C); gl.uniform1i(p.u.uG0, 2); gl.uniform1i(p.u.uG1, 3); gl.uniform1i(p.u.uT0, 0); gl.uniform1i(p.u.uT1, 1); gl.uniform1f(p.u.uA, show); gl.uniform3fv(p.u.uLo, J.figure.lo); gl.uniform3fv(p.u.uHi, J.figure.hi);
    // first her solid parts into the depth picture, so that the sunlit haze lies behind her and not over her
    for (const solid of [.55, 0]) { gl.uniform1f(p.u.uSolid, solid); gl.colorMask(!solid, !solid, !solid, !solid); gl.depthMask(!!solid);
      for (let i = 0; i < m; i++) if ((V[i + 1].az > lo || i === m - 1) && (V[i].az <= hi || i === 0)) { bind(3, V[i + 1].g); bind(2, V[i].g); bind(1, V[i + 1].t); bind(0, V[i].t); gl.uniform3f(p.u.uAz, q, V[i].az, V[i + 1].az); gl.uniform2f(p.u.uEnd, i === 0 ? 1 : 0, i === m - 1 ? 1 : 0); gl.bindVertexArray(G.pairs[i].v); gl.drawElements(gl.TRIANGLES, G.pairs[i].n, gl.UNSIGNED_SHORT, 0); } }
    gl.depthMask(false);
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
let looked = false;
function turn(dx, dy) { if (view.free) { view.yaw += dx; view.pitch = clamp(view.pitch - dy, -70, 60); } else { want.az -= dx; want.el = clamp(want.el + dy, -14, mix(13, 36, who.far)); looked = true; } }
// sound: the first touch switches it on. The bunk calls over to her at the window; the toilet is in use when she first walks off
const said = { window: false, toilet: false, t: 0 }; let steps = 0;
for (const n of ['pointerdown', 'keydown']) addEventListener(n, () => { sound.unlock(); $('#tap').hidden = true; }, { capture: true });
$('#sound').onclick = () => { sound.setMuted(!sound.muted); $('#sound').textContent = sound.muted ? 'Sound off' : 'Sound on'; }; $('#sound').textContent = sound.muted ? 'Sound off' : 'Sound on';
function soundscape(dt) {
  sound.listen(view.c, view.yaw, view.pitch); said.t += dt; const away = Math.hypot(who.x, who.z);
  if (who.steps !== steps) { steps = who.steps; const f = who.feet[who.landed]; sound.step([f[0], -16, f[1]], who.v / 9); }
  if (!said.window && away < 1 && !view.free && (sound.ready() ? said.t > 1.6 : said.t > 6)) { said.window = true; sound.talk('window'); }
  if (!said.toilet && away > 3) { said.window = said.toilet = true; sound.talk('toilet'); }
  const l = sound.line(), e = $('#say'); if (e.textContent !== l) e.textContent = l;
}
function setFree(f) { view.free = f; $('#mode').setAttribute('aria-pressed', f); if (!f) { want.az = view.az; want.el = view.el; who.ref = null; } }
$('#mode').onclick = () => setFree(!view.free); $('#layersBtn').onclick = () => { const l = $('#layers'); l.hidden = !l.hidden; $('#layersBtn').setAttribute('aria-expanded', !l.hidden); };
$('#back').onclick = () => { location.href = '../'; }; $('#reset').onclick = () => { setFree(false); sound.hush(); Object.assign(said, { window: false, toilet: false, t: 0 }); rest(); want.az = view.az = 23.6; want.el = view.el = -6.5; }; for (const c of document.querySelectorAll('[data-l]')) c.onchange = () => { on[c.dataset.l] = c.checked; };
function follow(dt, t, mx, my, lx = 0, ly = 0) {
  if (lx || ly) turn(lx * 75 * dt, ly * 52 * dt);
  walk(dt, t, mx, my, looked, view, want); looked = false; const e = 1 - Math.exp(-dt * 11), n = wrap(want.az - view.az); view.az += n * e; want.az = view.az + n * (1 - e); view.el += (want.el - view.el) * e; const rel = wrap(view.az - who.h); if (who.room > 0 && (rel < -20 || rel > 40)) view.az = who.h + clamp(rel, -20, 40);      // when she turns, the view goes with her
  const q = camera(view, reach(wrap(view.az - who.h), view.el), HEAD, dt), still = 1 - who.far; view.c = q.c; view.yaw = q.yaw + .12 * Math.sin(t * .5) * still; view.pitch = q.pitch + .1 * Math.sin(t * .67 + 1) * still;
}
function step(dt) {
  const k = (a, b) => (keys[a] ? 1 : 0) - (keys[b] ? 1 : 0), lx = st.look[0] + k('ArrowRight', 'ArrowLeft'), ly = st.look[1] + k('ArrowDown', 'ArrowUp'), mx = st.move[0] + k('KeyD', 'KeyA'), my = -st.move[1] + k('KeyW', 'KeyS'); const cu = (v) => v * Math.abs(v) ** .4;
  if (lx || ly) turn(cu(lx) * 75 * dt, cu(ly) * 52 * dt);
  if (view.free) { const { r, F } = basis(view.yaw, 0), s = 9.5 * dt, up = k('KeyE', 'KeyQ') * 6 * dt; if (mx || my || up) view.c = stand(view.c, [view.c[0] + (r[0] * mx + F[0] * my) * s, view.c[1] + up, view.c[2] + (r[2] * mx + F[2] * my) * s]); }
  else {
    follow(dt, time, mx, my);
  }
}

// ------------------------------------------------------------------ loop: the picture size follows what the phone manages
let scale = 1, last = 0, acc = 0, cnt = 0; const size = () => { const d = Math.min(devicePixelRatio || 1, 2), w = Math.round(innerWidth * d), h = Math.round(innerHeight * d); if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; } const m = Math.min(1, 1500 / w) * scale; return [Math.max(320, Math.round(w * m / 2) * 2), Math.max(180, Math.round(h * m / 2) * 2)]; };
function frame(t) {
  requestAnimationFrame(frame); const dt = Math.min(.1, (t - last) / 1000 || .016); last = t; if (document.hidden) return; time += dt; step(dt); soundscape(dt); draw(...size()); acc += dt; cnt++;
  if (acc > 1) { const f = cnt / acc; acc = cnt = 0; if (f < 40 && scale > .5) scale = Math.max(.5, scale * .88); else if (f > 57 && scale < 1) scale = Math.min(1, scale * 1.05); $('#info').textContent = `${Math.round(f)} fps · ${rt.w}×${rt.h}`; }
}
if (!gl) fail('This browser cannot show the 3D scene (WebGL 2 is missing).');
else load().then(() => {
  $('#hud').hidden = false; $('#load').classList.add('done'); $('#reset').click();
  window.__lab = { sound, her, swayAt, view, want, on, G, setFree, turn, who, free, camera, still(o, w, h) { Object.assign(view, o); time = o.time ?? 0; if (o.play) { rest(); setFree(false); Object.assign(want, { az: 23.6, el: -6.5 }); Object.assign(view, want, followPose(23.6, -6.5)); let t = 0; for (const [mx, my, sec, lx = 0, ly = 0] of o.play) for (let i = 0; i < sec * 60; i++) { t += 1 / 60; follow(1 / 60, t, mx, my, lx, ly); } }   // plays input through, for stills and tests
    if (o.tick) for (let i = 0; i < o.tick[5]; i++) follow(o.tick[4], time - (o.tick[5] - 1 - i) * o.tick[4], ...o.tick.slice(0, 4)); if (o.quiet) return;   // one more moment of play, for the film
    if (o.who) { rest(); Object.assign(who, o.who); settle(); walk(1 / 60, time, 0, 0, false, view, want); if (o.orbit) { const q = camera({ az: o.orbit[0], el: o.orbit[1] }, 8.5, HEAD, 9); Object.assign(view, q); } } sunK = on.sun ? 1 : .2; draw(w || cv.width, h || cv.height); }, ROOM, stand, project(p, w, h) { const { r, U, F } = basis(view.yaw, view.pitch), v = sub(p, view.c), z = dot(v, F), asp = w / h, fy = 1 / Math.tan(FOV_Y * D2R / 2) * (asp < 1.4 ? 1 : clamp(asp / 1.7778, 1, 1.12)); return [(dot(v, r) * fy / asp / z * .5 + .5) * w, (.5 - dot(v, U) * fy / z * .5) * h, z]; }, follow(az, el) { Object.assign(view, followPose(az, el), { az, el }); }, fps: () => $('#info').textContent };
  if (Q.has('shot')) { size(); document.body.dataset.ready = 1; } else requestAnimationFrame(frame);
}).catch((e) => { console.error(e); fail('The scene could not be loaded. ' + e.message); });
cv.addEventListener('webglcontextlost', (e) => { e.preventDefault(); fail('The 3D view was closed by the phone. Reload the page to open it again.'); });
