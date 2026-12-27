// How light behaves on her skin and in her eyes, and the shadow pictures it needs (seen from the sun and from the ceiling lamps, close and whole).
// Colours in here are light, not screen values: they are turned into screen values at the very end by show().
//   skin: soft light goes in and comes out reddish a little further on, so red reaches past the edge of every shadow and glows through ears and nostrils; on top a broad dull
//         sheen and a tight oily one; pores, lines and lip creases from her relief picture, and a finer patch of pores from close by
//   eyes: a clear dome over a sunken iris, a wet film that mirrors the window and the lamps where they really are, the shade of the lid and its lashes, a bright tear line

// what skin, eyes and cloth share: the sun, the lamps, the glow of the window, and the shadows. Pictures 0 and 1 hold her head and shoulders, 2 and 3 all of her
export const LIGHT = `uniform highp sampler2DShadow uDark;uniform sampler2D uDepth;uniform mat3 uTo[2];uniform vec3 uMid[2],uL,uLampK,uGainE;uniform vec2 uWin,uEdge;uniform float uRad[2],uNight;uniform vec3 uAir[12];
const vec2 DISC[12]=vec2[](vec2(-.326,-.406),vec2(-.840,-.074),vec2(-.696,.457),vec2(-.203,.621),vec2(.962,-.195),vec2(.473,-.480),vec2(.519,.767),vec2(.185,-.893),vec2(.507,.064),vec2(.896,.412),vec2(-.322,-.933),vec2(-.092,-.030));
#define FALL(a,b,x) (1.-smoothstep(a,b,x))
vec3 lin(vec3 c){return pow(max(c,0.),vec3(2.2));}
// the page's last pass deepens the darks of the room and rounds off its brightest places. Her colours were measured as they appear, so that step is taken out of them beforehand
vec3 before(vec3 f){float y=dot(f,vec3(.3,.59,.11)),l=(y+.035)/1.09;for(int i=0;i<3;i++){float e=exp(-l/.04);l-=(1.09*l-.035*(1.-e)-y)/(1.09-.875*e);}l=max(l,1e-3);float k=.4*(1.09-.035*(1.-exp(-l/.04))/l)+.654;vec3 m=(f+.021)/k;
  for(int i=0;i<3;i++){vec3 e=exp(-m/.04);m-=(k*m-.021*(1.-e)-f)/(k-.525*e);}m=max(m,0.);return mix(m,.72-.33*log(max(1.-(m-.72)/.33,.12)),step(vec3(.72),m));}
vec3 show(vec3 c){const float k=.66;c=max(c,0.);c=mix(c,k+(1.-k)*(1.-exp(-(c-k)/(1.-k))),step(vec3(k),c));return before(pow(c,vec3(1./2.2)))/uGainE;}
vec3 spot(int i,int b,vec3 w){vec3 d=(w-uMid[b])*uTo[i]/uRad[b];return vec3((clamp(d.xy,-.98,.98)*.5+.5)*vec2(.25,1.)+vec2(.25*float(i+2*b),0.),.5-d.z*.25);}
// how much of a light reaches this place past her own head: 1 all of it. soft: how wide the edge of the shadow is, in room units
float lit(int i,vec3 w,vec3 n,float soft){int b=0;vec3 d=abs((w-uMid[0])*uTo[i]/uRad[0]);if(max(d.x,d.y)>.94){b=1;d=abs((w-uMid[1])*uTo[i]/uRad[1]);if(max(d.x,d.y)>.95)return 1.;soft=max(soft,.045);}
  int m=int(uEdge.x);
  // on the highest level the edge of the sun's shadow is worked out: sharp where the thing that throws it touches, softer the further away it is
  if(m>12&&i==0&&b==0){vec3 p=spot(0,0,w+n*.02);p.z-=.0014;float d=0.,c=0.;for(int k=0;k<10;k++){float z=texture(uDepth,p.xy+DISC[k]*vec2(.125,.5)*.13/uRad[0]).r;if(z<p.z){d+=p.z-z;c+=1.;}}if(c<.5)return 1.;soft=clamp(d/c*4.*uRad[0]*.13,.007,soft*1.6);}
  vec3 q=spot(i,b,w+n*((b==0?.016:.05)*mix(1.,uEdge.y,.7)+soft*.55));q.z-=(b==0?.0011:.0008)*uEdge.y;vec2 r=vec2(.125,.5)*soft/uRad[b];float s=0.;for(int k=0;k<m;k++){vec2 e=DISC[k%12];if(k>11)e=vec2(-e.y,e.x)*.62;s+=texture(uDark,vec3(q.xy+e*r,q.z));}return s/float(m);}
// the sunlight that comes through one of the three windows and reaches this place
float beam(vec3 w){vec2 g=w.xy-w.z*uL.xy/uL.z;g.x-=23.075*clamp(floor(g.x/23.075+.5),0.,2.);vec2 s=vec2(.12+w.z*.03),e=FALL(uWin-s,uWin+s,abs(g));return e.x*e.y;}
// the light of the cell itself round this place, as walls, bunks and floor throw it: baked by probes.py for six directions at two heights
vec3 fill(vec3 n,float y){vec3 s=n*n;int a=n.x>0.?0:1,b=n.y>0.?2:3,c=n.z>0.?4:5;return 4.4*mix(s.x*uAir[a]+s.y*uAir[b]+s.z*uAir[c],s.x*uAir[a+6]+s.y*uAir[b+6]+s.z*uAir[c+6],clamp((y+9.)/10.5,0.,1.));}
vec3 past(float s){return vec3(smoothstep(0.,.84,s),smoothstep(.05,.94,s),smoothstep(.13,1.,s));}                  // light seeps past the sharp edge of a shadow, red furthest
vec3 soak(float fine,float broad,vec3 w){vec3 x=vec3(mix(fine,broad,.72),mix(fine,broad,.34),mix(fine,broad,.18));return clamp((x+w)/(1.+w),0.,1.);} // and round a curve: far under a small hard light, hardly at all under wide lamps, whose own shadows are soft already
float gloss(vec3 n,vec3 v,vec3 l,float r){vec3 h=normalize(v+l);float a=r*r*r*r,nh=max(dot(n,h),0.),nl=max(dot(n,l),0.),nv=max(dot(n,v),.06),d=nh*nh*(a-1.)+1.,k=(r+1.)*(r+1.)*.125;return a/(d*d)*(.028+.972*pow(1.-max(dot(v,h),0.),5.))*nl/((nl*(1.-k)+k)*(nv*(1.-k)+k)*4.);}
float shine2(vec3 n,vec3 v,vec3 l,float oil){return gloss(n,v,l,mix(.68,.50,oil))*.66+gloss(n,v,l,mix(.44,.28,oil))*mix(.07,.38,oil);}
vec3 pane(vec3 w){return vec3(23.075*clamp(floor(w.x/23.075+.5),0.,2.),0.,0.);}
vec3 toPane(vec3 w,vec3 r){vec3 c=pane(w);if(r.z<-.03){vec2 g=w.xy+r.xy*(w.z/-r.z);c.xy+=clamp(g-c.xy,-uWin,uWin);}return normalize(c-w);}  // the point of the window that a surface would mirror
`;

export const FLESH = `uniform sampler2D uRelief,uPores;uniform vec3 uEye,uLow;uniform vec2 uAhead;uniform float uWet,uFine;
// low: how near the jaw and its shade; thin: ears and nostrils; under_: the throat, which the jaw keeps from the lamps
vec3 skinLight(vec3 base,vec3 n,vec3 ns,vec3 v,vec3 w,float sky,float oil,float low,float thin,float under_){
  float sun=beam(w)*uSun,edge=dot(ns,uL),a=lit(0,w,ns,mix(.022,.11,FALL(.0,.5,abs(edge)))),b=lit(1,w,ns,.27);vec3 lamp=vec3(uTo[1][2]),c=vec3(0),s=vec3(0);
  vec3 SUN=vec3(3.00,2.34,1.36)*sun;c+=SUN*soak(dot(n,uL),dot(ns,uL),vec3(.32,.13,.06))*past(a);s+=SUN*shine2(n,v,uL,oil)*a;                                                      // the sun
  c+=uLampK*vec3(1.30,1.17,1.05)*soak(dot(n,lamp),dot(ns,lamp),vec3(.15,.10,.08))*mix(vec3(b),past(b),.20)*mix(1.,.40,under_);s+=uLampK*shine2(n,v,lamp,oil)*b*1.5;                                                                    // the lamps
  vec3 q=pane(w)-w;float d2=dot(q,q),form=67.*max(-q.z,0.)/sqrt(d2)/(3.14*d2+67.);q/=sqrt(d2);vec3 GLOW=vec3(.62,.49,.37)*form*uNight;float aw=mix(1.,a,.55)*sky;
  c+=GLOW*soak(dot(n,q)*.8+.2,dot(ns,q)*.8+.2,vec3(.30,.14,.07))*mix(vec3(1),past(a),.55)*sky;s+=GLOW*vec3(1.,.88,.74)*shine2(n,v,toPane(w,reflect(-v,n)),oil)*aw*1.5;                                // the glow of the window itself
  float up=ns.y*.5+.5;vec3 air=mix(mix(vec3(.165,.108,.094),vec3(.205,.163,.156),up),mix(vec3(.465,.250,.155),vec3(.500,.325,.235),up),uDeep);air=mix(air,fill(ns,w.y)*mix(vec3(.80,.92,1.00),vec3(1.02,.78,.68),uDeep),.45);vec3 open=pow(vec3(sky),vec3(.85,1.1,1.2));c+=air*open; // light from walls, floor and ceiling
  float nv=clamp(dot(n,v),0.,1.);s+=air*(.032+.24*pow(1.-nv,4.))*sky*mix(.8,1.6,oil);
  {float under=low*clamp(.34-ns.y*1.05,0.,1.25)*sky;c+=vec3(3.6,.40,.115)*under*mix(1.,.30,under_)*mix(.10,1.,smoothstep(-.80,-.10,uAhead.x*q.x+uAhead.y*q.z))*(.20+.80*sun)*form*uNight+uLampK*vec3(.30,.100,.050)*(under+.30*under_);}                                                                              // thrown up by her clothes and chest, under the jaw
  if(thin>0.&&sun>.01&&uFine>.5){vec3 p=spot(0,0,w-ns*.012);float t=0.;for(int k=0;k<4;k++)t+=clamp((p.z-texture(uDepth,p.xy+DISC[k*3]*vec2(.125,.5)*.02/uRad[0]).r)*4.*uRad[0]/11.,0.,.05);t*=.25; // metres of flesh between here and the sun
    c+=SUN*exp(-t/vec3(.0052,.0017,.0010))*clamp(.55-dot(ns,uL),0.,1.)*1.1*thin;}                                                                               // glowing through ears and nostrils
  float rim=pow(1.-nv,3.5)*clamp(dot(-v,uL)*.8+.35,0.,1.);s+=vec3(.85,.46,.20)*rim*sun*mix(.12,1.,a);                                                         // fine down that catches a low sun
  return base*mix(vec3(1.00,.97,.90),vec3(1.00,1.00,.97),uDeep)*c+s*mix(.35,1.,sky);}                                                                                                        // light that has been inside flesh comes out warmer than it went in
// what a wet surface mirrors, looking this way: the window with its bright sky and darker yard, the four strips of lamps, else the dim room
vec3 mirror(vec3 w,vec3 r,float blur){vec3 c=mix(vec3(.02,.014,.012),vec3(.035,.034,.035),r.y*.5+.5);
  if(r.z<-.02){vec2 g=w.xy+r.xy*(max(w.z,12.)/-r.z);g.x-=23.075*clamp(floor(g.x/23.075+.5),0.,2.);vec2 e=FALL(uWin-blur,uWin+blur,abs(g));c+=e.x*e.y*mix(vec3(.24,.09,.035),vec3(2.0,1.35,.80),smoothstep(-2.6,3.4,g.y))*uNight;}
  if(r.y>.02){vec2 g=w.xz+r.xz*((14.5-w.y)/r.y);g.x-=2.8+19.83*clamp(floor((g.x-2.8)/19.83+.5),0.,3.);vec2 e=FALL(vec2(1.6,8.6)-blur,vec2(1.6,8.6)+blur,abs(g-vec2(0,38.1)));c+=e.x*e.y*vec3(13.,13.8,14.2);}
  return c;}
vec3 eyeLight(vec2 uv,vec3 at,vec3 v,vec3 w,mat3 B){float sg=sign(at.x);vec3 q=at-vec3(sg*uEye.x,uEye.yz);vec2 m=vec2(-sg*(uv.x-.5),.5-uv.y)/35.9;float r=length(m),dome=FALL(.0049,.0060,r);
  vec3 h=normalize(normalize(q)+vec3(m*54.*dome,0.)),vl=v*B,n=normalize(B*h),ns=normalize(B*normalize(q));                                                    // the cornea stands out from the ball
  vec3 bent=refract(-vl,h,.749);vec2 m2=m+bent.xy/max(-bent.z,.35)*.0025*clamp(1.-r*r/.0000314,0.,1.);vec3 base=lin(texture(uIris,vec2(.5-sg*m2.x*35.9,.5-m2.y*35.9)).rgb)*mix(vec3(.92,.90,.95),vec3(.44,.42,.44),dome);  // the iris lies behind it
  float ax=abs(at.x),lid=(uLid.x*ax+uLid.y)*ax+uLid.z,low=(uLow.x*ax+uLow.y)*ax+uLow.z,off=ax-uEye.x,top=smoothstep(lid-.0050,lid+.0002,at.y);
  float lashes=smoothstep(lid-.0040,lid-.0006,at.y)*smoothstep(.30,.75,n3(vec3(at.x*2300.+at.y*500.*sg,at.y*260.,1.)));                                         // each lash draws a faint line of shade
  float sky=(1.-.72*top*top-.20*top)*(1.-.45*smoothstep(.0058,.0128,abs(off)))*(1.-.35*FALL(low-.0002,low+.0016,at.y));
  float sun=beam(w)*uSun,a=lit(0,w,ns,.02),b=lit(1,w,ns,.06);vec3 lamp=vec3(uTo[1][2]),SUN=vec3(3.05,2.30,1.20)*sun*a,LAMP=uLampK*b,pq=pane(w)-w;float d2=dot(pq,pq),form=67.*max(-pq.z,0.)/sqrt(d2)/(3.14*d2+67.);pq=normalize(pq);vec3 GLOW=vec3(1.0,.70,.53)*form*uNight;
  vec3 air=mix(vec3(.36,.25,.225),vec3(.36,.35,.35),uDeep),c=air*sky+(1.-.34*lashes)*(1.-.75*top)*(SUN*clamp(dot(ns,uL)*.85+.15,0.,1.)+LAMP*clamp(dot(ns,lamp)*.8+.2,0.,1.))+GLOW*clamp(dot(ns,pq)*.8+.2,0.,1.)*sky;
  float ir=FALL(.0044,.0050,r);vec2 side=m/max(r,1e-5);vec3 key=normalize(uL*(sun*a+.02)+lamp*.25*b+pq*form)*B;                                             // the dome gathers light on the far side of the iris
  c*=mix(vec3(1.),vec3(1.12,1.05,1.)*(.95+1.5*pow(clamp(dot(side,-key.xy),0.,1.),1.5)*smoothstep(.0014,.0036,r)*FALL(.0036,.0050,r)+.35*FALL(-.004,.001,m.y)),ir);
  vec3 wet=normalize(n+(1.-dome)*.05*(vec3(n3(at*1500.),n3(at*1500.+9.),n3(at*1500.+21.))-.5)*2.),ro=reflect(-v,wet);float nv=clamp(dot(wet,v),0.,1.),F=.030+.97*pow(1.-nv,5.);          // the film of tears
  vec3 s=mirror(w,ro,1.1)*min(F,.30)*mix(1.,.10,top)*mix(.8,1.25,dome);float g=dot(ro,uL);s+=SUN*(smoothstep(.9975,.9992,g)*2.2+pow(max(g,0.),180.)*.10)*(1.-.8*top);
  vec3 cr=normalize(cross(vec3(0,1,0),v)),cu=cross(v,cr);float e=dot(wet,normalize(v+normalize(v+cr*.20+cu*.17))),f=dot(wet,normalize(v+normalize(v+cr*.62+cu*.26)));s+=vec3(1.,.96,.92)*dome*(smoothstep(.9988,.9995,e)*1.2*(1.-.7*clamp(sun*a,0.,1.))+smoothstep(.99962,.99990,f)*.16)*(1.-.7*top); // and, wherever she is, the small lamp that no eye on film goes without
  float line=at.y-low;s+=(vec3(.05,.04,.035)+.22*GLOW+.16*LAMP+.12*SUN)*exp(-pow((line-.00026)/.00013,2.))*(.35+.65*n3(vec3(at.x*2600.,0.,3.)))*(1.-smoothstep(.0085,.0125,abs(off)));   // the tear line along the lower lid
  return base*c+s;}
// the bump map bends the surface: which way the texture runs is worked out on the spot
vec3 bend(vec3 n,vec3 w,vec2 uv,vec2 t){vec3 a=dFdx(w),b=dFdy(w);vec2 da=dFdx(uv),db=dFdy(uv);vec3 p=cross(b,n),q=cross(n,a),T=p*da.x+q*db.x,B=p*da.y+q*db.y;float k=inversesqrt(max(max(dot(T,T),dot(B,B)),1e-20));return normalize(n+(T*t.x-B*t.y)*k);}
float tile(vec2 uv,float x,float y){return texture(uRelief,(clamp(uv,.002,.998)+vec2(x,y))*.5).r;}
// 1 on the throat right under the jaw, fading towards the collar bones and round the sides of the neck
float throat(vec3 at){return smoothstep(.372,.462,at.y)*FALL(.470,.500,at.y+at.z*.10)*smoothstep(-.055,.035,at.z)*step(abs(at.x),.085);}
// sweat: a thin film that breaks up into glints, and from close by small round beads that stand on it. p: place on the skin in millimetres; x, y: which way each bead slopes there; z: 1 on a bead
float h2s(vec2 p){p=fract(p*vec2(.1031,.1030));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.y);}
vec3 beads(vec2 p,float much){vec3 o=vec3(0);for(int k=0;k<2;k++){float s=k==0?.36:.62;vec2 q=p*s+float(k)*7.3,c=floor(q);float r=h2s(c);if(r<much*(k==0?.34:.42)){vec2 m=vec2(h2s(c+3.1),h2s(c+9.7))*.5+.25,d=fract(q)-m;float R=mix(.09,.23,h2s(c+5.)*h2s(c+1.7)),l=length(d*vec2(1.,.86));float in_=FALL(R*.82,R,l);o=mix(o,vec3(d/R*1.25,1.),in_);}}return o;}
// where she sweats: forehead, nose, upper lip, under the eyes, temples; the throat
float sweats(vec3 at){vec3 q=vec3(abs(at.x),at.yz);return clamp(exp(-dot((q-vec3(.012,.648,.11))*vec3(22.,42.,16.),(q-vec3(.012,.648,.11))*vec3(22.,42.,16.)))+.9*exp(-dot((q-vec3(0.,.566,.135))*vec3(75.,40.,22.),(q-vec3(0.,.566,.135))*vec3(75.,40.,22.)))+.8*exp(-dot((q-vec3(.0,.538,.125))*vec3(55.,150.,30.),(q-vec3(.0,.538,.125))*vec3(55.,150.,30.)))+.45*exp(-dot((q-vec3(.040,.578,.09))*vec3(50.,70.,20.),(q-vec3(.040,.578,.09))*vec3(50.,70.,20.)))+.5*exp(-dot((q-vec3(.0,.488,.11))*vec3(60.,90.,25.),(q-vec3(.0,.488,.11))*vec3(60.,90.,25.))),0.,1.);}
vec3 faceLight(vec2 uv,vec3 n,vec3 v,vec3 at,vec3 w,vec3 neck){float far=length(uC-w),near=uFine<1.5?0.:clamp(1.-(far-3.)/(uFine>2.5?15.:9.),0.,1.);vec2 t=(vec2(tile(uv,0.,0.),tile(uv,1.,0.))-.5)*2.;float sky=tile(uv,0.,1.),oil=tile(uv,1.,1.);vec2 px=dFdx(uv)*42.,py=dFdy(uv)*42.;
  if(near>0.){vec2 p=uv*42.;const float e=1./256.;float h=textureGrad(uPores,p,px,py).r;vec2 g=vec2(h-textureGrad(uPores,p+vec2(e,0),px,py).r,h-textureGrad(uPores,p+vec2(0,e),px,py).r);float where=near*clamp(1.2-oil*.6,0.,1.);t+=vec2(g.x,-g.y)*1.15*where;sky*=1.-.30*where*max(.62-h,0.);}
  if(uWet>0.&&uFine>.5){float wet=uWet*sweats(at),film=wet*(.45+.55*n3(at*330.))*(.6+.4*n3(at*1400.));oil=mix(oil,1.,film*.75);float wide=length(abs(px)+abs(py))*10.95,most=uFine>2.5?.85:.55;if(wide<most&&uFine>1.5){vec3 b=beads(uv*460.,wet*FALL(most*.35,most,wide));t+=b.xy*vec2(1.,-1.)*1.5;oil=max(oil,b.z);sky=mix(sky,1.,b.z*.5);}}
  vec3 base=mix(lin(texture(uFace,uv).rgb),neck,FALL(.464,.512,at.y)),f=bend(n,w,uv,t*1.15);
  float low=exp(-max(at.y-.462,0.)/.066)*smoothstep(-.01,.06,at.z+.03),thin=smoothstep(.060,.074,abs(at.x))*smoothstep(.512,.530,at.y)+FALL(.010,.022,abs(at.x))*smoothstep(.112,.122,at.z);
  float under=FALL(.036,.110,base.r)*max(smoothstep(.628,.640,at.y),FALL(.045,.070,at.z));float crown=smoothstep(.600,.655,at.y);base*=mix(vec3(1.),mix(vec3(1.15,1.02,.95),vec3(.42,.38,.36),crown),under);sky*=1.-mix(.10,.70,crown)*under;oil*=1.-under;   // the scalp: the hair over it keeps the light off, and nothing shines there
  float neck_=throat(at);sky*=1.-.24*neck_;return skinLight(base,f,n,v,w,sky,clamp(oil,0.,1.),low,clamp(thin,0.,1.),neck_);}
vec3 bodyLight(vec3 base,vec3 n,vec3 v,vec3 at,vec3 w,mat3 B){float far=length(uC-w),near=uFine<1.5?0.:clamp(1.-(far-4.)/12.,0.,1.);vec3 f=n;                                       // neck, arms and hands: one colour in the model, so its unevenness is made here
  float a=n3(at*95.)-.5,b=n3(at*260.+7.)-.5,c=n3(at*620.+3.)-.5;base*=1.+vec3(.06,-.04,-.045)*(a+b)+vec3(-.09,-.11,-.12)*(b*.6+c*.7);
  if(near>0.){const float e=.45;vec3 p=at*1150.;float h=n3(p)+.5*n3(p*2.1);vec3 g=vec3(n3(p+vec3(e,0,0))+.5*n3((p+vec3(e,0,0))*2.1),n3(p+vec3(0,e,0))+.5*n3((p+vec3(0,e,0))*2.1),n3(p+vec3(0,0,e))+.5*n3((p+vec3(0,0,e))*2.1))-h;f=normalize(n-B*(g-dot(g,n*B)*(n*B))*.24*near);}
  float neck_=throat(at),oil=.28;if(uWet>0.&&uFine>.5){float wet=uWet*(.75*smoothstep(.34,.40,at.y)*step(abs(at.x),.09)+.25);oil=mix(oil,.95,wet*(.35+.65*n3(at*210.))*(.5+.5*n3(at*1100.))*.75);}base*=1.-neck_*vec3(.04,.07,.08);return skinLight(base,f,n,v,w,.97*(1.-.24*neck_),oil,exp(-max(at.y-.462,0.)/.066)*smoothstep(-.01,.06,at.z+.03)*step(abs(at.x),.09),0.,neck_);}
`;

// her outline as a light sees it: the four pictures lie side by side in one
export const DARK = ['layout(location=0)in vec3 aP;layout(location=3)in uvec4 aJ;layout(location=4)in vec4 aW;uniform sampler2D uPose;uniform vec3 uAt,uMid;uniform vec2 uFit,uWay;uniform mat3 uView;uniform float uRad;' +
  'void main(){vec4 x=vec4(0),y=vec4(0),z=vec4(0);for(int i=0;i<4;i++){int j=int(aJ[i]);x+=aW[i]*texelFetch(uPose,ivec2(0,j),0);y+=aW[i]*texelFetch(uPose,ivec2(1,j),0);z+=aW[i]*texelFetch(uPose,ivec2(2,j),0);}vec4 h=vec4(aP,1);vec3 p=vec3(dot(x,h),dot(y,h),dot(z,h));' +
  'vec3 d=(uAt+mat3(uWay.x,0,uWay.y,0,1,0,-uWay.y,0,uWay.x)*vec3(p.x,p.y-uFit.y,p.z)*uFit.x-uMid)*uView/uRad;gl_Position=vec4(d.xy,-d.z*.5,1);}', 'void main(){}'];

export function makeShade(gl, SIZE = 1024) {
  const t = gl.createTexture(), f = gl.createFramebuffer(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, SIZE * 4, SIZE);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, t, 0); gl.drawBuffers([gl.NONE]); gl.readBuffer(gl.NONE); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  const soft = gl.createSampler(); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE], [gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL]]) gl.samplerParameteri(soft, k, v);
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], unit = (a) => { const l = Math.hypot(...a); return a.map((v) => v / l); };
  const view = (L) => { const x = unit(cross([0, 1, 0], L)), y = cross(L, x); return [...x, ...y, ...L]; };                       // columns: across, up, towards the light
  // the four strips of lamps under the ceiling, as one light: where it comes from and how strong it is at her head
  const lamps = (p) => { let s = [0, 0, 0], k = 0; for (let i = 0; i < 4; i++) for (const z of [32, 38, 44]) { const d = [2.8 + 19.83 * i - p[0], 14.5 - p[1], z - p[2]], l = Math.hypot(...d), w = (d[1] / l + .25) / (l * l); k += w; s = s.map((v, j) => v + d[j] / l * w); } return { L: unit(s), k: Math.min(1.1, .06 + k * 42) }; };
  return { t, f, soft, view, lamps, size: SIZE, rad: [3.1, 10.6], free() { gl.deleteTexture(t); gl.deleteFramebuffer(f); gl.deleteSampler(soft); } };
}
