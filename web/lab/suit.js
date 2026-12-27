// The inmate suit, drawn from its pattern: every dot of cloth knows its place on the garment (vO, metres), and from that place alone come the twill, the seams, both rows of
// stitching thread by thread, the pocket and the stencilled words. Nothing is a picture of cloth, so it stays sharp at any distance. The cuts are those of suit.py.
export const CLOTH = `const vec3 SH=vec3(.1572,.3760,-.0151),AL=vec3(.74869,-.65456,.10334),DN=vec3(-.65820,-.75285,0.);const float HEM=-.195,SLEEVE=.226,VENT=.075;
float H,S,G,R;                                                                                                       // height of the cloth, thread, the dark of a seam, wear
float sq(float x){return x*x;}
float hump(float x,float w){return exp(-sq(x/w));}
void row(float d,float along){float px=max(fwidth(d),1e-6),u=fract(along/.0034),q=fwidth(along)/.0034,dash=mix(smoothstep(.02,.16,u)*FALL(.70,.86,u),.70,smoothstep(.3,1.,q)); // a row of stitches: dashes of thread, each a little proud, the cloth drawn in round them
  float c=clamp((.00036+.5*px-abs(d))/px,0.,1.)*min(1.,.0009/px);S=max(S,c*dash);float fine=FALL(.0004,.0016,px);H+=fine*(.00022*hump(d,.0005)*dash-.00020*hump(d,.0015));}
void seam(float d,float along){float px=fwidth(d),fine=FALL(.0006,.0030,px);G=max(G,.45*hump(d,.0008+px*.7)*min(1.,.0011/max(px,1e-6)));                       // two pieces meet: a fine groove, and on one side the cloth lies double
  H+=fine*(-.0004*hump(d,.0011)+.0004*smoothstep(-.0008,.0012,d)*FALL(.0082,.0104,d));R=max(R,.35*hump(d-.0045,.0050)*(.55+.6*n3(vec3(along*120.,d*300.,5.))));}
float armhole(vec3 o,out float s){vec3 q=vec3(abs(o.x),o.yz)-SH;float l=dot(q,AL);s=dot(q,DN);float m=max(s,0.),k=max(s-.115,0.);return(l-.044-3.6*m*m-40.*k*k)/sqrt(1.+sq(7.2*m+80.*k));}
// bends the surface by a height, and by a second one that counts so much (which changes from triangle to triangle, and so must not be sloped itself)
vec3 bump(vec3 n,vec3 w,float h,float f,float much){vec3 a=dFdx(w),b=dFdy(w),p=cross(b,n),q=cross(n,a);float d=dot(a,p);vec3 g=sign(d)*11.*((dFdx(h)+much*dFdx(f))*p+(dFdy(h)+much*dFdy(f))*q);return normalize(max(abs(d),1e-9)*n-g);}
vec3 clothLight(vec3 base,vec3 n,vec3 ns,vec3 v,vec3 w,float open,float fuzz){
  float sun=beam(w)*uSun,a=lit(0,w,ns,.05),b=lit(1,w,ns,.10);vec3 lamp=vec3(uTo[1][2]),SUN=vec3(2.60,2.10,1.25)*sun,c=SUN*clamp(dot(n,uL)*.92+.08,0.,1.)*a+uLampK*vec3(.62,.60,.58)*clamp(dot(n,lamp)*.80+.20,0.,1.)*b;
  vec3 q=pane(w)-w;float d2=dot(q,q),form=67.*max(-q.z,0.)/sqrt(d2)/(3.14*d2+67.);q/=sqrt(d2);vec3 GLOW=vec3(.92,.80,.55)*form*uNight;c+=GLOW*clamp(dot(n,q)*.75+.25,0.,1.)*mix(.55,1.,a)*open;
  float nv=clamp(dot(n,v),0.,1.);c+=fill(n,w.y)*mix(vec3(.50,1.02,1.25),vec3(1.12,.95,.92),uDeep)*open;
  vec3 s=(SUN*mix(.10,1.,a)*(clamp(dot(-v,uL)*.75+.35,0.,1.)*.90+.12)+uLampK*b*.10+GLOW*.16*open)*pow(1.-nv,3.2)*fuzz;                                           // loose fibres along the edge catch the light
  return base*c+(base*.75+.12)*s;}
`;

export const SUIT = (CAM, LIGHT) => [CAM + `layout(location=0)in vec3 aW;layout(location=1)in vec3 aN;layout(location=2)in float aC;layout(location=3)in vec3 aO;layout(location=4)in float aK;uniform float uFloor;out vec3 vW,vN,vO;out float vC;flat out int vK;
  void main(){vW=vec3(0,uFloor,0)+aW*11.;vN=aN;vO=aO;vC=aC;vK=int(aK+.5);gl_Position=proj(vW);const float nr=.1,f=700.;float q=max(gl_Position.w-1.5,.12);gl_Position.z=((f+nr)/(f-nr)-2.*f*nr/(f-nr)/q)*gl_Position.w;}`,
`in vec3 vW,vN,vO;in float vC;flat in int vK;uniform vec3 uC;uniform sampler2D uWords;uniform vec2 uWide;uniform float uSun,uClay,uA,uDeep;out vec4 o;
  float h3(vec3 p){p=fract(p*.3183+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
  ${LIGHT}${CLOTH}
  // p: -.5 to .5 across the word; gx, gy: how p changes from one dot of the screen to the next, worked out where every dot of the cloth takes part
  float print(vec2 p,vec2 gx,vec2 gy,float x0,float x1){if(max(abs(p.x),abs(p.y))>.62)return 0.;vec2 k=vec2(x1-x0,-.875),uv=vec2(mix(x0,x1,p.x+.5),.5-p.y*.875);gx*=k;gy*=k;float d=textureGrad(uWords,uv,gx,gy).r-.5,px=max(abs(textureGrad(uWords,uv+gx,gx,gy).r-.5-d)+abs(textureGrad(uWords,uv+gy,gx,gy).r-.5-d),.004);return smoothstep(-px,px,d)*step(abs(p.x),.5)*step(abs(p.y),.56);}
  void main(){if(fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)>uA)discard;vec3 n=normalize(vN),v=normalize(uC-vW);bool inside=!gl_FrontFacing;if(inside)n=-n;
    if(uClay>.5){vec3 c=vec3(.66,.56,.49);o=vec4(c*(.45+.45*max(dot(n,normalize(vec3(.25,.6,-.7))),0.)+.16*n.y),1);return;}
    if(vK==2&&vO.y>-.176)discard; // under the top: left out, so that it cannot come through
    H=S=G=R=0.;vec3 q=vO;vec2 word=q.z<.0?vec2(-1./(.0575*uWide.x),1./.0575):vec2(1./(.0265*uWide.y),1./.0265),wx=dFdx(q.xy)*word,wy=dFdy(q.xy)*word;float ax=abs(q.x),ink=0.,open=1.,pocket=0.;vec2 weave;
    if(vK==2){ // trousers: outer and inner seam, front and back seam, the stitched hem over the gathered ankle
      float mx=mix(.1485,.0916,clamp((q.y+.92)/.827,0.,1.)),mz=mix(-.045,.004,clamp((q.y+.92)/.827,0.,1.));vec2 r=vec2(ax-mx,q.z-mz);weave=vec2(atan(r.x,r.y)*.085,q.y);float leg=smoothstep(-.10,-.17,q.y);
      if(r.x>0.||q.y>-.13)if(ax>.03){seam(r.y+.004,q.y);row(r.y+.0065,q.y);}if(r.x<0.&&q.y<-.14)seam(r.y,q.y);if(q.y>-.19&&ax<.03){seam(q.x*sign(q.z),q.y);row(q.x*sign(q.z)-.0035,q.y);}
      row(q.y+.931,weave.x);seam(q.y+.9335,weave.x);float bunch=FALL(-.955,-.880,q.y);H+=bunch*.0030*sin(weave.x*420.+4.*n3(vec3(weave.x*30.,q.y*40.,1.)))*(.5+.7*n3(vec3(weave.x*55.,q.y*22.,4.)));
      open*=mix(1.,.80,FALL(.020,.075,ax)*FALL(-.62,-.16,q.y)); // between the legs
      float knee=hump(q.y+.52,.075);H+=(.0003+.0018*knee)*(n3(vec3(q.x*22.,q.y*52.+weave.x*18.,q.z*22.))-.5);
    }else{
      float s,arm=armhole(q,s);vec3 p=vec3(ax,q.yz)-SH;float l=dot(p,AL);
      if(vK==1){vec3 e2=cross(AL,DN);weave=vec2(atan(dot(p,e2),dot(p,DN))*.088,l);seam(-arm,s*1.02+weave.x);row(l-(SLEEVE-.0215),weave.x);H+=.0008*smoothstep(-.0010,.0010,l-(SLEEVE-.0235));G=max(G,.5*hump(l-SLEEVE+.0006,.0014));}
      else{ // body of the top
        bool back=q.z<.0;weave=vec2(atan(q.x,q.z)*.165,q.y);float d=-arm;seam(d,s);float was=S;row(d-.0016,s);row(d-.0062,s);S=mix(was,S,.42);
        if(back){ink=print(vec2(q.x,q.y-.344)*word,wx,wy,16./1024.,768./1024.);}
        else{float f=(.284+1.62*ax-q.y)/1.904,t=(ax+(q.y-.284)*1.62)/1.904;if(q.y>.165){row(f-.0335,t);row(f-.0385,t);H+=.0003*FALL(.0395,.0415,f);}G=max(G,.6*hump(f,.0016));
          float y=.186+.026*sq(ax/.15);d=q.y-y;if(arm<0.){seam(d,q.x);row(d-.0018,q.x);}
          vec2 c=vec2(q.x-.0930,q.y-.1080),b=abs(c)-vec2(.0560,.0660);float e=max(b.x,b.y)+length(max(b+.004,0.))*0.;if(q.y<y-.001&&q.x>.02){pocket=FALL(-.0004,.0006,e);H+=.0011*pocket;G=max(G,.7*hump(e,.0011+fwidth(e)*.5));if(e<0.&&c.y<.064){float along=b.x>b.y?q.y:q.x;row(e+.0022,along);row(e+.0084,along);}if(abs(c.x)<.0535)row(c.y-.0480,q.x);
            ink=print(vec2(q.x-.0925,q.y-.1330)*word,wx,wy,800./1024.,1008./1024.);}}
        if(ax>.11&&q.y<.24){float z=q.z-.004;if(q.y>HEM+VENT)seam(z,q.y);else{row(abs(z)-.0125,q.y);H+=.0008*FALL(.0135,.0150,abs(z));}if(abs(z)<.014)row(q.y-(HEM+VENT+.003),z);}
        row(q.y-(HEM+.0215),weave.x);H+=.0008*FALL(HEM+.0225,HEM+.0240,q.y);G=max(G,.5*hump(q.y-HEM-.0006,.0014));
      }
    }
    // soft creases of worn cotton: always a few, more where the cloth is pushed together; they run down the garment and lean where it is pulled
    float push=clamp(vC*7.,0.,1.);vec3 r=vec3(q.x*19.,q.y*5.5,q.z*19.)+vec3(0.,0.,q.y*6.);float big=n3(r)+.5*n3(r*2.1+3.),small=n3(vec3(q.x*61.+q.y*25.,q.y*34.,q.z*61.));float drape=0.;
    if(vK==0){vec2 c=vec2(ax-.170,q.y-.225);float r=length(c),a=atan(c.y,c.x),m=n3(vec3(q.xy*14.,q.z*14.));drape+=.0030*sin(a*10.+r*26.+3.2*m)*exp(-r/.075)*smoothstep(.008,.045,r);
      float low=FALL(.10,.22,q.y);drape+=.0019*low*sin(q.x*88.+q.y*(q.x>0.?16.:-16.)+3.6*n3(vec3(q.x*7.,q.y*4.5,q.z<0.?1.:6.)))*n3(vec3(q.x*9.,q.y*5.,3.));
      drape+=.0024*hump(q.y-.050-.02*m,.065)*sin(q.y*132.+q.x*(q.z<0.?26.:-19.)+6.5*n3(vec3(q.x*10.,q.y*11.,q.z*10.)))*smoothstep(.22,.80,n3(vec3(q.x*13.,q.y*9.,9.+q.z*6.)));drape+=.0016*smoothstep(-.05,-.17,q.y)*0.;}
    else if(vK==1){float l=dot(vec3(ax,q.yz)-SH,AL);drape+=.0022*sin(l*120.+weave.x*42.+4.*n3(vec3(weave.x*16.,l*13.,2.)))*hump(l-.095,.055)*(.3+n3(vec3(weave.x*20.,l*9.,5.)));drape+=.0016*sin(weave.x*92.+3.*n3(vec3(weave.x*10.,l*8.,1.)))*smoothstep(.10,.20,l);}
    else{float u=clamp((-.19-q.y)/.72,0.,1.);drape+=.0021*sin(weave.x*74.+3.4*n3(vec3(weave.x*9.,q.y*4.,sign(q.x))))*(.3+.9*n3(vec3(weave.x*13.,q.y*5.,7.)));drape+=.0021*(hump(q.y+.53,.09)*.8+hump(q.y+.25,.06)*.7+1.4*hump(q.y+.86,.055))*sin(q.y*104.+weave.x*(q.x>0.?30.:-24.)+7.*n3(vec3(weave.x*20.,q.y*9.,q.x>0.?4.:8.)))*smoothstep(.25,.75,n3(vec3(weave.x*26.,q.y*11.,q.x>0.?2.:5.)));}
    H+=drape;float loose=vK==2?.7:mix(1.,.35,smoothstep(.12,.26,q.y));H+=.0017*loose*big+.00010*small;float more=.0046*big+.0009*small;
    float far=length(uC-vW),px=length(vec2(fwidth(weave.x),fwidth(weave.y))),t=(weave.x*.64-weave.y*.77)/.00215,rib=sin(6.2832*t),yarn=sin(6.2832*(weave.x*.77+weave.y*.64)/.00105+3.1416*floor(t)),near=FALL(.00035,.00120,px);
    if(inside)ink=0.;H+=near*(.000042*rib+.000018*yarn);vec3 ns=n;n=bump(n,vW,H,more,push);
    float wash=n3(q*7.+1.)*.75+n3(q*17.)*.25;vec3 base=mix(vec3(.600,.074,.028),vec3(.700,.098,.039),wash);base*=1.+near*(.055*rib+.03*yarn)+.10*(n3(vec3(weave*900.,1.))-.5)*FALL(.0008,.0030,px);
    base=mix(base,vec3(.95,.26,.10),clamp(R,0.,1.)*.12);base*=1.-.32*clamp(G,0.,1.);base*=1.-.10*push;                                                             // washed out along the seams, dark in them
    float worn=n3(vec3(weave*420.,7.))*.5+n3(vec3(weave*1500.,3.))*.5;ink*=1.-.55*smoothstep(.60,.86,worn);base=mix(base,vec3(.022,.0075,.006),ink*.96);base=mix(base,vec3(.96,.26,.115),S*.62*(1.-.3*ink));
    float deep=vK==2?1.:vK==1?FALL(.0,.10,SLEEVE-dot(vec3(ax,q.yz)-SH,AL)):max(FALL(HEM+.05,HEM+.13,q.y),smoothstep(.27,.34,q.y));if(inside){base*=mix(1.,.62,deep);open*=mix(1.,.45,deep);} // seen from within at the openings; in the crook of the arm a fold may simply turn over
    open*=mix(.50,1.,smoothstep(-15.5,-1.5,vW.y));vec3 c=clothLight(base,n,ns,v,vW,open*(1.-.18*push),1.-.6*ink);o=vec4(show(c),1);}`];

// the white things that move with her bones alone: the long-sleeved tee (knitted, a ribbed collar, stitched cuffs) and the foam clogs
export const LINEN = `vec3 teeLight(vec2 uv,vec3 o,vec3 n,vec3 v,vec3 w,bool inside){H=S=G=R=0.;vec3 q=vec3(abs(o.x),o.yz);vec2 k;float open=1.,rib=0.;float px;
  if(q.x<.155&&q.y>.20){float r=uv.x*.25,a=atan(o.x,o.z+.020)*.074;k=vec2(a,o.y);px=fwidth(a);float band=FALL(.0208,.0218,r);rib=band*sin(6.2832*a/.0015)*FALL(.0003,.0008,px);H+=.00004*rib;open=mix(1.,.92,band);}
  else{vec3 E=vec3(.3608,.1980,.0130),L=normalize(vec3(.5161,.0457,.1613)-E),c=q-E;float l=dot(c,L);vec3 e=normalize(cross(L,vec3(0,0,1))),f=cross(L,e);k=vec2(atan(dot(c,f),dot(c,e))*.045,l);px=length(vec2(fwidth(k.x),fwidth(k.y)));
    row(l-.2185,k.x);H+=.0006*FALL(.2160,.2175,l);G=max(G,.5*hump(l-.2365,.0014));float bend=hump(l+.005,.05);H+=(.0013+.0034*bend)*(n3(vec3(q.xy*38.,q.z*38.)+vec3(0.,l*40.,0.))+.4*n3(q*95.))+.0012*n3(vec3(k.x*120.,l*26.,2.))*smoothstep(.10,.22,l);}
  float fine=FALL(.0003,.0009,px),knit=sin(6.2832*k.x/.0011)*(.6+.4*sin(6.2832*k.y/.0009));H+=fine*.00003*knit;vec3 m=bump(n,w,H,0.,0.),base=vec3(.600,.560,.500)*(1.+.05*fine*knit+.05*(n3(q*40.)-.5))*(1.-.55*G)*(1.+.04*rib);base=mix(base,vec3(.68,.67,.63),S*.6);if(inside){base*=.6;open*=.4;}
  return clothLight(base,m,n,v,w,open,.55);}
vec3 clogLight(vec3 o,vec3 n,vec3 v,vec3 w,bool inside){H=S=G=R=0.;vec2 c=vec2(abs(o.x)-.1665,o.z);float hole=0.;if(o.y>-.985){vec2 g=vec2(c.x/.0150,(c.y-.052)/.0135);float line=floor(g.y+.5);g.x+=.5*mod(line,2.);vec2 d=(fract(g+.5)-.5)*vec2(.0150,.0135);if(line>-.5&&line<5.5&&abs(c.x)<.036-.004*max(line-3.,0.)){float r=length(d),q=fwidth(r)+1e-5;hole=FALL(.0032-q,.0032+q,r);H-=.0010*FALL(.0030,.0042,r);}}
  G=hump(o.y+.9880,.0014)*.6;H-=.0008*hump(o.y+.9880,.0016);float low=FALL(-.9880,-.9870,o.y);H+=low*.0004*sin(o.y*2600.);vec3 base=vec3(.585,.570,.530)*(1.-.6*G)*(.94+.10*n3(o*60.))*(1.-.12*n3(o*18.));base=mix(base,vec3(.020,.017,.015),hole);if(inside)base*=.35;
  vec3 m=bump(n,w,H,0.,0.),lamp=vec3(uTo[1][2]);return clothLight(base,m,n,v,w,1.,.15)+(1.-hole)*uLampK*pow(max(dot(m,normalize(v+lamp)),0.),40.)*.10;}
`;
