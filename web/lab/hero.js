// Draws her: one person, one skin over one skeleton. Skin that lets light through, eyes that mirror the windows, hair of single strands, cloth with the folds her steps make.
import { bones, out, M } from './body.js';
const VERT = `layout(location=0)in vec4 aP;layout(location=1)in vec3 aN;layout(location=2)in vec3 aT;layout(location=3)in vec2 aU;layout(location=4)in uvec4 aB;layout(location=5)in vec4 aW;layout(location=6)in vec4 aC;
uniform vec4 uB[99];uniform vec3 uLo,uHi,uAt;uniform vec2 uTurn;uniform vec4 uFold;uniform int uCloth,uFoldW;uniform sampler2D uFolds;
out vec3 vO,vW,vN,vT;out vec2 vU;out vec3 vC;flat out float vM;
mat3x4 bone(uint i){int k=int(i)*3;return mat3x4(uB[k],uB[k+1],uB[k+2]);}
vec3 fold(int k,int row){return texelFetch(uFolds,ivec2(((gl_VertexID*8+k)*2+row)%uFoldW,((gl_VertexID*8+k)*2+row)/uFoldW),0).xyz*2.0079-1.0079;}
void main(){vM=floor(aP.w*65535.+.5);vec3 p=mix(uLo,uHi,aP.xyz),n=aN;vO=p;vU=aU;vC=aC.xyz;
if(gl_VertexID<uCloth){int a=int(uFold.x)%8,b=(a+1)%8;float f=fract(uFold.x);p+=mix(fold(a,0),fold(b,0),f)*uFold.y*uFold.z;n=mix(n,mix(fold(a,1),fold(b,1),f),uFold.z);}
mat3x4 m=bone(aB.x)*aW.x+bone(aB.y)*aW.y+bone(aB.z)*aW.z+bone(aB.w)*aW.w;p=vec4(p,1.)*m;n=vec4(n,0.)*m;vec3 t=vec4(aT,0.)*m;
vec2 c=uTurn;vW=vec3(uAt.x+p.x*c.x+p.z*c.y,p.y,uAt.z-p.x*c.y+p.z*c.x);vN=vec3(n.x*c.x+n.z*c.y,n.y,-n.x*c.y+n.z*c.x);vT=vec3(t.x*c.x+t.z*c.y,t.y,-t.x*c.y+t.z*c.x);`;
const NOISE = `float h3(vec3 p){p=fract(p*.3183+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
float h2(vec2 p){p=fract(p*vec2(.3183,.3678)+.1);p*=17.;return fract(p.x*p.y*(p.x+p.y));}float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
`;
// how much of a strip of hair is there: single strands side by side that end at different lengths
const STRAND = `float strands(vec2 u,float s,float m){if(m>5.5)return 1.;if(m>3.5)return 1.;if(u.x>.74)return 1.;float x=fract(u.x*4.),e=smoothstep(0.,.16,x)*smoothstep(1.,.84,x),k=n2(vec2(x*15.+s*37.,u.y*.8+s*11.))*.55+n2(vec2(x*38.+s*71.,u.y*1.3))*.45;float id=h2(vec2(floor(x*16.),floor(s*97.))),root=smoothstep(0.,.05,u.y-.15*id*id),tip=1.-smoothstep(.72,1.02,u.y+.30*(id-.5));return smoothstep(.16,.42,k*1.05+.25*e-.12)*e*root*tip;}
`;
const FRAG = NOISE + STRAND + `in vec3 vO,vW,vN,vT;in vec2 vU;in vec3 vC;flat in float vM;uniform sampler2D uSkin,uWeave,uPrint,uLight;uniform highp sampler2DShadow uShadow,uShadowK;uniform vec3 uK,uKc,uKx,uKy;uniform vec3 uEye,uL,uEx,uCells,uSx,uSy,uSo;uniform vec4 uGrid;uniform vec2 uWin;uniform float uSunR,uClay,uSoft,uMs;uniform vec3 uGaze[2];uniform vec4 uB[99];uniform vec2 uTurn;out vec4 o;
vec3 lin(vec3 c){return mix(c/12.92,pow((c+.055)/1.055,vec3(2.4)),step(.04045,c));}vec3 srgb(vec3 c){c=max(c,0.);return mix(c*12.92,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c));}
#define SIDE(k) (textureLod(uLight,vec2(g0.x/uCells.x,(g0.y+uCells.y*float(k))/(uCells.y*6.)),0.).rgb)
vec3 S0,S1,S2,S3,S4,S5;void around(vec3 W){vec2 g0=clamp((W.xz-uGrid.xy)/uGrid.zw,vec2(0.),uCells.xy-1.),f0=fract(g0);g0=floor(g0)+f0*f0*(3.-2.*f0)+.5;S0=SIDE(0);S1=SIDE(1);S2=SIDE(2);S3=SIDE(3);S4=SIDE(4);S5=SIDE(5);S0*=S0;S1*=S1;S2*=S2;S3*=S3;S4*=S4;S5*=S5;}
vec3 amb(vec3 n){vec3 q=n*n;return((n.x>0.?S0:S1)*q.x+(n.y>0.?S2:S3)*q.y+(n.z>0.?S4:S5)*q.z)*uCells.z;}
float sunAt(vec3 W){float s=0.;for(int i=0;i<3;i++){vec2 e=W.xy-W.z*uL.xy/uL.z-vec2(23.*float(i),0.),g=abs(e);s+=smoothstep(uWin.x+.35,uWin.x-.55,g.x)*smoothstep(uWin.y+.35,uWin.y-.55,g.y)*smoothstep(-4.,1.4,e.y);}return s*uSunR;}
// two lights cast shadows: the sun through the windows, and the main direction the room's own light comes from where she stands
float taps(highp sampler2DShadow m,vec3 p,vec3 sx,vec3 sy,vec3 l,float rad,float bias){vec3 s=vec3(dot(p,sx),dot(p,sy),dot(p,l))/11.*.5+.5;s.z-=bias;float a=0.,t0=h2(gl_FragCoord.xy)*6.283;for(int i=0;i<10;i++){float t=float(i)*2.39996+t0,q=sqrt((float(i)+.5)/10.)*rad;a+=texture(m,s+vec3(cos(t)*q,sin(t)*q,0.));}return a/10.;}
float shade(vec3 W,vec3 n){return taps(uShadow,W+n*.05-uSo,uSx,uSy,uL,.0011,.0016);}
vec3 shadeSkin(vec3 W,vec3 n){vec3 p=W+n*.05-uSo;float a=taps(uShadow,p,uSx,uSy,uL,.0050,.0030),b=taps(uShadow,p,uSx,uSy,uL,.0015,.0016);return vec3(mix(a,b,.35),mix(a,b,.8),b);}
float key(vec3 W,vec3 n){return taps(uShadowK,W+n*.07-uSo,uKx,uKy,uK,.0085,.0045);}
vec3 keySkin(vec3 W,vec3 n){vec3 p=W+n*.07-uSo;float a=taps(uShadowK,p,uKx,uKy,uK,.0150,.0070),b=taps(uShadowK,p,uKx,uKy,uK,.0070,.0040);return vec3(mix(a,b,.35),mix(a,b,.8),b);}
vec3 rest(vec3 n){vec3 e=amb(n);return max(e-uKc*max(dot(n,-uK),0.),e*.34);}
const vec3 SUN=vec3(1.30,.70,.31);
// what a smooth wet thing mirrors: the bright windows and the lamps where they really are
vec3 mirror(vec3 W,vec3 r){vec3 c=amb(r)*.55;if(r.z<0.){vec3 h=W-r*(W.z/r.z);for(int i=0;i<3;i++){vec2 e=abs(h.xy-vec2(23.*float(i),0.));c+=vec3(3.2,1.9,.95)*smoothstep(uWin.x+.3,uWin.x-.3,e.x)*smoothstep(uWin.y+.3,uWin.y-.3,e.y)*(.25+.75*min(uSunR,1.));}}if(r.y>0.){vec3 h=W+r*((13.9-W.y)/r.y);for(int i=0;i<4;i++){vec2 e=abs(h.xz-vec2(4.35+19.8*float(i),38.));c+=vec3(2.6,2.7,2.75)*smoothstep(3.8,3.1,e.x)*smoothstep(9.2,8.5,e.y);}}return c;}
float ggx(float nh,float a){float d=nh*nh*(a*a-1.)+1.;return a*a/(3.1416*d*d);}
vec3 bump(vec3 n,float h){vec3 dx=dFdx(vW),dy=dFdy(vW),r1=cross(dy,n),r2=cross(n,dx);float k=dot(dx,r1);vec3 g=sign(k)*(dFdx(h)*r1+dFdy(h)*r2);return normalize(abs(k)*n-g);}
void main(){vec3 V=normalize(uEye-vW),n=normalize(vN);float far=length(uEye-vW),d0=h2(gl_FragCoord.xy);if(far<1.5+d0*.7)discard;float al=1.;
if(uSoft>.5){al=strands(vU,vC.y,vM);if(uMs>.5){al=clamp((al-.42)/max(fwidth(al),.12)+.5,0.,1.);if(al<.02)discard;}else if(al<.40+.2*d0)discard;}
if(uClay>.5){o=vec4(vec3(.62,.5,.42)*(.4+.6*abs(dot(n,V))),al);return;}
around(vW);float ao=vM<1.5?max(vC.x,.38):vC.x,sun=sunAt(vW);vec3 c;if(!gl_FrontFacing&&vM>6.5)n=-n;float nv=clamp(dot(n,V),0.,1.);
if(vM<1.5){                                             // ------------------------------------------------ skin
  vec3 a;float hair=0.;if(vM<.5){a=lin(texture(uSkin,vec2(vU.x,1.-vU.y)).rgb);hair=1.-smoothstep(.10,.17,a.r);}else{a=vec3(.60,.325,.215);float m=n3(vO*2.1)*.6+n3(vO*5.3)*.4;a*=1.+.16*(m-.5);a*=1.+.10*(n3(vO*34.)-.5);float f=n3(vO*31.+4.);a*=1.-.24*smoothstep(.80,.90,f)*vec3(.5,.8,1.);a*=mix(vec3(1.),vec3(1.05,.80,.74),smoothstep(-6.9,-7.6,vO.y)*.55);}
  float px=1.-smoothstep(5.,14.,far);if(px>0.&&hair<.5){float h=n3(vO*46.)*.6+n3(vO*92.)*.4;n=bump(n,h*.0065*px);}
  // the soft light and the shine are kept apart: only the soft light spreads under the skin, red about three times as far as green and blue; pores show in the shine
  vec3 g=normalize(vN);vec3 sh=sun>.003?sun*shadeSkin(vW,g):vec3(0.);float geo=dot(g,-uL),nl=dot(n,-uL);vec3 ld=vec3(mix(geo,nl,.25),mix(geo,nl,.65),mix(geo,nl,.85)),wrap=max((ld+vec3(.34,.12,.08))/vec3(1.34,1.12,1.08),0.);wrap*=wrap*vec3(.35,.12,.08)+vec3(.65,.88,.92);a*=vec3(1.16,1.24,1.30);float gk=dot(g,-uK),nk=dot(n,-uK);vec3 kd=vec3(mix(gk,nk,.25),mix(gk,nk,.65),mix(gk,nk,.85)),kw=max((kd+vec3(.26,.10,.06))/vec3(1.26,1.10,1.06),0.),ks=keySkin(vW,g);
  vec3 e=vec3(rest(normalize(g+V*.35)).r,mix(rest(g),rest(n),.6).g,rest(n).b)*mix(vec3(ao),vec3(1.),vec3(.18,.08,.05)*sqrt(ao))*1.05+uKc*kw*ks*1.35+SUN*sh*wrap*mix(vec3(.75,.6,.55),vec3(1.),ao);e*=vec3(.96,1.03,1.08);
  // light thrown back by the shirt onto the jaw and the neck
  float near=smoothstep(1.5,.2,vO.y)*step(vM,.5)+.35*step(.5,vM);vec3 shirt=vec3(.150,.255,.232);e+=shirt*(amb(vec3(0.,1.,0.))*1.1+SUN*sunAt(vW-vec3(0.,1.8,0.))*.9)*max(-n.y*.75+.25,0.)*near*(.4+.6*ao);
  // ears and nostrils are thin: with the sun behind them they glow red
  float thin=max(vC.y,step(vM,.5)*smoothstep(.16,.09,length((vec2(abs(vO.x),vO.y)-vec2(.125,.99))*vec2(1.,.9)))*smoothstep(-1.52,-1.62,vO.z)*.6);e+=SUN*sun*thin*max(dot(n,uL)*.6+.4,0.)*vec3(1.15,.17,.055);
  float oil=vM<.5?.75+.55*exp(-pow(vO.x/.13,2.))*smoothstep(-1.5,-1.65,vO.z)+.35*smoothstep(1.62,1.8,vO.y)*smoothstep(-1.1,-1.4,vO.z)+.9*smoothstep(.145,.10,abs(vO.y-.635))*smoothstep(.27,.2,abs(vO.x))*smoothstep(-1.4,-1.5,vO.z):.55,pore=1.-.45*px*smoothstep(.48,.30,n3(vO*46.)*.6+n3(vO*92.)*.4);
  vec3 H=normalize(V-uL);float nh=max(dot(n,H),0.),fr=.028+.972*pow(1.-max(dot(V,H),0.),5.),sp=(ggx(nh,.38)*.78+ggx(nh,.17)*.20)*fr*max(nl,0.)*.9;float fe=.030+.30*pow(1.-nv,5.);
  vec3 Hk=normalize(V-uK);float hk=max(dot(n,Hk),0.),fk=.028+.972*pow(1.-max(dot(V,Hk),0.),5.),spk=(ggx(hk,.42)*.8+ggx(hk,.22)*.2)*fk*max(nk,0.)*ks.b;
  c=a*e+(SUN*sh.b*sp*3.+uKc*spk*3.1+amb(reflect(-V,n))*fe*1.1*ao)*oil*pore*(1.-hair*.7);
}else if(vM<2.5){                                       // ------------------------------------------------ eyes
  float sd=vO.x>0.?1.:0.;vec3 q=vO-vec3(sd>.5?.3225:-.3225,1.365,-1.305),d=normalize(q);float ang=acos(clamp(-d.z,-1.,1.)),IR=.415;vec2 dir=normalize(d.xy+1e-5);
  // the coloured part lies behind the clear bulge: it shifts as you look past it
  vec3 vl=normalize(vec3(dot(V,vec3(uTurn.x,0.,-uTurn.y)),V.y,dot(V,vec3(uTurn.y,0.,uTurn.x))));vec2 pq=d.xy-vl.xy/max(-vl.z,.35)*.13*smoothstep(IR*1.05,0.,ang);float r=length(pq)/sin(IR),an=atan(pq.y,pq.x);
  float fib=n2(vec2(an*17.,r*2.2))*.55+n2(vec2(an*41.,r*3.5+7.))*.45,cr=n2(vec2(an*6.,r*5.+3.));vec3 iris=mix(vec3(.105,.135,.070),vec3(.030,.062,.050),smoothstep(.45,1.,r));iris=mix(iris,vec3(.19,.095,.028),smoothstep(.62,.34,r+.12*(cr-.5)));iris*=.45+1.25*fib;iris*=mix(1.,.16,smoothstep(.80,1.02,r));iris*=.55+.75*clamp(dot(normalize(pq+1e-5),normalize(vec2(vl.x,.8)))*-.5+.5,0.,1.);
  iris=mix(vec3(.004),iris,smoothstep(.34,.40,r+.02*fib));vec3 scl=vec3(.60,.545,.50)*(1.-.22*smoothstep(.55,1.05,abs(q.x)/.15));float ve=smoothstep(.60,.70,n2(vec2(an*9.,ang*7.)+3.*n2(d.xy*14.)))*smoothstep(.55,1.,ang);scl=mix(scl,vec3(.50,.16,.12),ve*.35);
  vec3 a=mix(iris,scl,smoothstep(IR-.035,IR+.035,ang+.02*(cr-.5)));float side=sd>.5?1.:-1.,duct=smoothstep(-.104,-.122,q.x*side);a=mix(a,vec3(.44,.13,.105),duct*.9);float lid=smoothstep(.075,-.055,q.y-.010)*.62+.30;lid*=smoothstep(-.085,-.02,q.y+.03)*.35+.65;float s=sun>.003?sun*shade(vW,n):0.;
  c=a*((rest(n)+uKc*max(dot(n,-uK),0.)*mix(.35,1.,key(vW,n))*1.2)*lid*1.2+SUN*s*max(dot(n,-uL)+.1,0.));vec3 cn=normalize(vN+vec3(0.));float bul=smoothstep(IR*1.12,IR*.7,ang);vec3 r0=reflect(-V,normalize(mix(cn,cn,bul)));float fr=.022+.55*pow(1.-nv,5.);c+=mirror(vW,r0)*fr*(.35+.65*lid);vec3 H=normalize(V-uL);c+=SUN*s*pow(max(dot(cn,H),0.),420.)*7.;float ex=q.x*side/.13,wet=smoothstep(.016,.004,abs(q.y+.050-.044*ex*ex-.006));c+=mirror(vW,reflect(-V,normalize(vec3(cn.x,cn.y+.9,cn.z))))*wet*.045+amb(vec3(0.,1.,0.))*wet*.07;
}else if(vM<6.5){                                       // ------------------------------------------------ hair, braid, band, lashes
  if(vM>4.5&&vM<5.5){c=vec3(.028,.030,.034)*(amb(n)*ao+SUN*sun*max(dot(n,-uL),0.));}
  else if(vM>5.5){c=mix(vec3(.030,.016,.010),vec3(.135,.062,.032),vC.z)*(amb(n)*1.1+SUN*sun*shade(vW,n)*.7);}
  else{vec3 T=normalize(vT);float br=step(3.5,vM),k0,k1;
    if(br>.5){k0=n2(vec2(vU.x*34.,vU.y*2.3));k1=n2(vec2(vU.x*110.,vU.y*3.1+9.));}else{k0=n2(vec2(vU.x*72.+vC.y*37.,vU.y*1.4));k1=n2(vec2(vU.x*250.+vC.y*71.,vU.y*2.2));}
    float fine=1.-smoothstep(9.,30.,far),k=mix(.5,k0*.5+k1*.5,mix(.35,.85,fine));n=normalize(n+cross(T,n)*(k-.5)*1.0);float sh=(k-.5)*.55;
    vec3 a=mix(vec3(.115,.046,.021),vec3(.29,.125,.058),k*k*1.35);if(br<.5&&vU.x>.74)a=vec3(.31,.145,.072);a=mix(a,a*vec3(1.45,1.55,1.6),smoothstep(.62,.80,n2(vec2(vC.y*31.+floor(vU.x*4.),1.))));a*=mix(1.,.82,br*smoothstep(.0,.2,1.-vC.z)*.4);
    float s=sun>.003?sun*shade(vW,n):0.;vec3 L=-uL;float tl=dot(T,L),tv=dot(T,V),sl=sqrt(max(1.-tl*tl,0.)),sv=sqrt(max(1.-tv*tv,0.));
    #define LOBE(q,p) pow(max(sl*sv-(tl+(q))*(tv+(q)),0.),p)
    float kk=key(vW,n);vec3 Lk=-uK;float tk=dot(T,Lk),sk=sqrt(max(1.-tk*tk,0.));vec3 dif=rest(normalize(n+vec3(0.,.25,0.)))*ao+uKc*kk*(.25+.95*max(dot(n,Lk)*.7+.3,0.))*sk*1.25+SUN*s*(.30+.70*max(dot(n,L)*.6+.4,0.))*sl;
    // light from above and from the windows runs along the strands as one soft band; the sun adds a sharp one and a coloured one from inside the hair
    vec3 A=normalize(vec3(0.,1.,0.)+V*.55);float ta=dot(normalize(T+n*sh),A),band=pow(sqrt(max(1.-ta*ta,0.)),46.)*smoothstep(-.3,.6,n.y+.35);
    #define KLOBE(q,p) pow(max(sk*sv-(tk+(q))*(tv+(q)),0.),p)
    c=a*dif+uKc*kk*(KLOBE(sh-.05,60.)*.17*vec3(1.,.93,.84)+a*KLOBE(sh+.10,14.)*1.5)*ao+amb(vec3(0.,1.,0.))*band*(.35+k)*vec3(.060,.046,.036)*ao+SUN*s*(LOBE(sh-.06,70.)*.11+a*LOBE(sh+.10,16.)*1.15);c+=a*SUN*sun*pow(max(dot(-V,L),0.),5.)*1.7*(1.-br*.45);c+=a*amb(-V)*pow(1.-nv,3.)*.55;
  }
}else{                                                  // ------------------------------------------------ clothes and shoes
  vec3 a;float shoe=step(8.5,vM),w=.5,fz=1.;vec3 an=abs(normalize(cross(dFdx(vO),dFdy(vO))));an/=an.x+an.y+an.z+1e-4;float px=1.-smoothstep(6.,20.,far);
  if(shoe<.5){w=texture(uWeave,vO.zy/.155).r*an.x+texture(uWeave,vO.xz/.155).r*an.y+texture(uWeave,vO.xy/.155).r*an.z;float cl=n3(vO*vec3(1.1,.7,1.1))*.6+n3(vO*3.7)*.4;a=(vM<7.5?vec3(.150,.255,.232):vec3(.132,.226,.208))*(1.+.24*(cl-.5))*(1.+(w-.5)*mix(.03,.30,px*smoothstep(.15,.5,nv)))*(1.+.10*(n3(vO*21.)-.5));
    float hem=vC.y*1.2,st=smoothstep(.030,.012,abs(hem-.19))*smoothstep(.40,.58,fract(dot(vO,vec3(5.1,5.3,4.7))*1.05))*px;a*=1.-.20*smoothstep(.024,.0,abs(hem-.215))*(.4+.6*px);a=mix(a,a*1.7+.02,st*.55);a*=1.+.07*step(hem,.20);
    if(vM<7.5&&vO.z>.15){vec2 q=vec2(vO.x/2.55+.5,(-1.62-vO.y)/1.36);if(q.x>0.&&q.x<1.&&q.y>0.&&q.y<1.){float p=texture(uPrint,q).r;a=mix(a,vec3(.56,.545,.47)*(.88+.24*w),smoothstep(.42,.58,p)*.88);}}
    n=bump(n,w*.010*px);
  }else{fz=.25;float sole=smoothstep(-16.17,-16.21,vO.y);a=mix(vec3(.40,.385,.35)*(1.+.12*(texture(uWeave,vO.xz/.12).r-.5)),vec3(.30,.27,.22),sole);a*=1.-.25*n3(vO*5.)*smoothstep(-15.9,-16.5,vO.y);}
  float s=sun>.003?sun*shade(vW,normalize(vN)):0.,nl=dot(n,-uL);nv=clamp(dot(n,V),0.,1.);float kn=dot(n,-uK);vec3 e=rest(n)*ao+uKc*max((kn+.08)/1.08,0.)*key(vW,normalize(vN))*1.25+SUN*s*max((nl+.10)/1.10,0.);if(shoe<.5)e+=SUN*sun*max(-nl,0.)*.10;
  c=a*e+(amb(reflect(-V,n))*ao*.35+SUN*s*.30)*pow(1.-nv,3.2)*fz*mix(vec3(.30),a*2.2,.5);
}
o=vec4(srgb(c)*uEx,al);}`;

export async function loadHero({ gl, prog, CAM, get, image, J, G }) {
  const [raw, skin, print] = await Promise.all([get('hero.bin', 'arrayBuffer'), image('skin.webp', { mips: true }), image('print.png', { mips: true })]), n = M.verts, vb = n * 32;
  const cam = CAM + 'uniform vec3 uEye;' + VERT + 'gl_Position=proj(vW);if(vM==8.&&vC.z>0.){vec4 q=proj(vW+normalize(vW-uEye)*.6*vC.z);gl_Position.z=q.z/q.w*gl_Position.w;}else if(vM<1.5){vec4 q=proj(vW+normalize(vW-uEye)*.17*smoothstep(-.15,-.6,vO.y));gl_Position.z=q.z/q.w*gl_Position.w;}}', dep = 'uniform vec3 uSx,uSy,uSo,uL;' + VERT + 'vec3 q=vW-uSo;gl_Position=vec4(dot(q,uSx)/11.,dot(q,uSy)/11.,dot(q,uL)/11.,1.);}';
  const P = prog(cam, FRAG, 'hero'), D = prog(dep, NOISE + STRAND + 'in vec3 vO,vW,vN,vT;in vec2 vU;in vec3 vC;flat in float vM;uniform float uSoft;void main(){if(uSoft>.5&&strands(vU,vC.y,vM)<.45)discard;}', 'shadow');
  const buf = (d, t) => { const b = gl.createBuffer(); gl.bindBuffer(t, b); gl.bufferData(t, d, gl.STATIC_DRAW); return b; }, v = gl.createVertexArray(); gl.bindVertexArray(v); buf(new Uint8Array(raw, 0, vb), gl.ARRAY_BUFFER);
  for (const [l, c, t, norm, o] of [[0, 4, gl.UNSIGNED_SHORT, true, 0], [1, 4, gl.BYTE, true, 8], [2, 4, gl.BYTE, true, 12], [3, 2, gl.HALF_FLOAT, false, 16], [5, 4, gl.UNSIGNED_BYTE, true, 24], [6, 4, gl.UNSIGNED_BYTE, true, 28]]) { gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, c, t, norm, 32, o); } gl.enableVertexAttribArray(4); gl.vertexAttribIPointer(4, 4, gl.UNSIGNED_BYTE, 32, 20);
  buf(new Uint32Array(raw, vb, M.solid + M.soft), gl.ELEMENT_ARRAY_BUFFER); gl.bindVertexArray(null);
  const tex = (f) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); f(); return t; }, par = (...a) => { for (let i = 0; i < a.length; i += 2) gl.texParameteri(gl.TEXTURE_2D, a[i], a[i + 1]); };
  gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); const folds = tex(() => { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB8, M.foldw, M.foldh, 0, gl.RGB, gl.UNSIGNED_BYTE, new Uint8Array(raw, vb + (M.solid + M.soft) * 4, M.foldw * M.foldh * 3)); par(gl.TEXTURE_MIN_FILTER, gl.NEAREST, gl.TEXTURE_MAG_FILTER, gl.NEAREST); }); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4);
  gl.bindTexture(gl.TEXTURE_2D, skin); par(gl.TEXTURE_WRAP_S, gl.REPEAT);
  const SZ = 1024, maps = [0, 1].map(() => { const sm = tex(() => { gl.texImage2D(gl.TEXTURE_2D, 0, gl.DEPTH_COMPONENT24, SZ, SZ, 0, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT, null); par(gl.TEXTURE_MIN_FILTER, gl.LINEAR, gl.TEXTURE_MAG_FILTER, gl.LINEAR, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE, gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); }), fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, sm, 0); gl.drawBuffers([gl.NONE]); gl.readBuffer(gl.NONE); gl.bindFramebuffer(gl.FRAMEBUFFER, null); return { sm, fb }; });
  const bind = (k, t) => { gl.activeTexture(gl.TEXTURE0 + k); gl.bindTexture(gl.TEXTURE_2D, t); };
  let so; const S = [{}, {}]; const common = (p, at, b, m) => { gl.useProgram(p.p); gl.uniform4fv(p.u.uB, bones); gl.uniform3fv(p.u.uLo, M.lo); gl.uniform3fv(p.u.uHi, M.hi); gl.uniform3f(p.u.uAt, at[0], 0, at[1]); gl.uniform2f(p.u.uTurn, Math.cos(b), Math.sin(b)); gl.uniform4f(p.u.uFold, out.phase * 8, M.foldmax, out.amp, 0); gl.uniform1i(p.u.uCloth, M.cloth); gl.uniform1i(p.u.uFoldW, M.foldw); bind(3, folds); gl.uniform1i(p.u.uFolds, 3); gl.uniform3fv(p.u.uSx, m.x); gl.uniform3fv(p.u.uSy, m.y); gl.uniform3fv(p.u.uSo, so); };
  const parts = (p) => { gl.bindVertexArray(v); gl.uniform1f(p.u.uSoft, 0); gl.drawElements(gl.TRIANGLES, M.solid, gl.UNSIGNED_INT, 0); gl.uniform1f(p.u.uSoft, 1); };
  return {
    shadow(at, b, L) {               // her own shadow as the sun sees her, and as the room's light does
      so = [at[0], -7, at[1]]; const l = J.light, gx = Math.min(l.nx - 1.001, Math.max(0, (at[0] - l.x[0]) / (l.x[1] - l.x[0]) * (l.nx - 1))), gz = Math.min(l.nz - 1.001, Math.max(0, (at[1] - l.z[0]) / (l.z[1] - l.z[0]) * (l.nz - 1))), ix = Math.floor(gx), iz = Math.floor(gz), fx = gx - ix, fz = gz - iz;
      const side = (d, c) => { let v = 0; for (const [a, e, w] of [[0, 0, (1 - fx) * (1 - fz)], [1, 0, fx * (1 - fz)], [0, 1, (1 - fx) * fz], [1, 1, fx * fz]]) v += w * (l.v[((d * l.nz + iz + e) * l.nx + ix + a) * 3 + c] / 255) ** 2 * l.top; return v; }, D3 = [0, 1, 2].map((c) => [side(0, c) - side(1, c), side(2, c) - side(3, c), side(4, c) - side(5, c)]), lum = [0, 1, 2].map((a) => D3[0][a] * .3 + D3[1][a] * .59 + D3[2][a] * .11); lum[1] = Math.max(lum[1], .02 + .7 * Math.hypot(lum[0], lum[2])); const n = Math.hypot(...lum), K = lum.map((v) => -v / n);
      if (!S[1].l) S[1].l = K; else { const m = S[1].l.map((v, i) => v + (K[i] - v) * .12), q = Math.hypot(...m); S[1].l = m.map((v) => v / q); } S[0].l = L; S[1].c = D3.map((v) => Math.max(0, -(v[0] * S[1].l[0] + v[1] * S[1].l[1] + v[2] * S[1].l[2])) * .92);
      for (const k of [0, 1]) { const m = S[k], L = m.l, q = Math.hypot(L[0], L[2]) || 1; m.x = q > .02 ? [L[2] / q, 0, -L[0] / q] : [1, 0, 0]; m.y = [m.x[1] * L[2] - m.x[2] * L[1], m.x[2] * L[0] - m.x[0] * L[2], m.x[0] * L[1] - m.x[1] * L[0]];
        gl.bindFramebuffer(gl.FRAMEBUFFER, maps[k].fb); gl.viewport(0, 0, SZ, SZ); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.disable(gl.BLEND); gl.clear(gl.DEPTH_BUFFER_BIT); common(D, at, b, m); gl.uniform3fv(D.u.uL, L); parts(D); gl.drawElements(gl.TRIANGLES, M.soft, gl.UNSIGNED_INT, M.solid * 4); } gl.bindVertexArray(null);
    },
    draw(cam, at, b, { eye, L, ex, sunR, clay, ms, win }) {
      const p = P, u = p.u, l = J.light; cam(p); common(p, at, b, S[0]); gl.uniform3fv(u.uK, S[1].l); gl.uniform3fv(u.uKc, S[1].c); gl.uniform3fv(u.uKx, S[1].x); gl.uniform3fv(u.uKy, S[1].y); bind(5, maps[1].sm); gl.uniform1i(u.uShadowK, 5); bind(0, skin); bind(1, G.weave); bind(2, print); bind(6, G.light); bind(4, maps[0].sm); gl.activeTexture(gl.TEXTURE0); gl.uniform1i(u.uSkin, 0); gl.uniform1i(u.uWeave, 1); gl.uniform1i(u.uPrint, 2); gl.uniform1i(u.uShadow, 4); gl.uniform1i(u.uLight, 6); gl.uniform4f(u.uGrid, l.x[0], l.z[0], (l.x[1] - l.x[0]) / (l.nx - 1), (l.z[1] - l.z[0]) / (l.nz - 1)); gl.uniform3f(u.uCells, l.nx, l.nz, l.top);
      gl.uniform3fv(u.uEye, eye); gl.uniform3fv(u.uL, L); gl.uniform3f(u.uEx, ...ex); gl.uniform1f(u.uSunR, sunR); gl.uniform1f(u.uClay, clay); gl.uniform2fv(u.uWin, win); gl.uniform1f(u.uMs, ms); parts(p); if (ms) gl.enable(gl.SAMPLE_ALPHA_TO_COVERAGE); gl.drawElements(gl.TRIANGLES, M.soft, gl.UNSIGNED_INT, M.solid * 4); if (ms) gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE); gl.bindVertexArray(null);
    },
  };
}
