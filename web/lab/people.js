// The other people of the cell: her cellmates and the guard. They share one light body (people.bin, made by pipeline/recon3d/people.mjs) and the movements that came with our own character;
// here each gets a build, a face, hair and colours of their own, and those who sit or lie are put there bone by bone. Lit by light.js like the room they are in.
import { makeHer, wrap } from './her.js';
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t, ss = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, ease = (dt, k) => 1 - Math.exp(-dt * k);
const FLOOR = -16.4, TALL = 11, PI = Math.PI;

// build: height, breadth of shoulders and of the waist; face: breadth, jaw, nose (broad, long), lips, brow. tone: her skin colour times this. hair: colour, how long (cm), kind 0 cropped 1 curls 2 combed back,
// bun: place and size of a knot. wear: top, trousers, sleeves (0: bare arms), shoes
export const CAST = {
  yolanda: { name: 'Yolanda', build: [.985, 1.03, 1.10], face: [1.07, 1.06, 1.24, .92, 1.45, .4], tone: [.60, .47, .40], hair: { c: [.020, .014, .011], long: 4.6, kind: 1 }, wear: { top: [.80, .235, .125], legs: [.66, .105, .035], arms: 0, shoes: [.55, .54, .5] } },
  zoey: { name: 'Zoey', build: [.95, .95, .94], face: [.965, .93, .92, .94, .90, -.2], tone: [1.08, 1.0, .95], hair: { c: [.028, .017, .012], long: .8, kind: 2, bun: [0, .640, -.088, .036] }, wear: { top: [.64, .088, .032], legs: [.62, .092, .031], arms: 0, shoes: [.55, .54, .5] } },
  dee: { name: 'Dee', build: [1.02, 1.02, 1.0], face: [1.02, 1.03, 1.10, 1.05, 1.18, .2], tone: [.80, .68, .60], hair: { c: [.017, .012, .010], long: .5, kind: 2, bun: [0, .585, -.112, .044] }, wear: { top: [.80, .235, .125], legs: [.70, .150, .070], arms: 1, shoes: [.55, .54, .5] } },
  rosa: { name: 'Rosa', build: [.96, 1.0, 1.05], face: [1.05, 1.0, 1.05, .95, 1.1, 0], tone: [.94, .84, .76], hair: { c: [.024, .016, .012], long: .7, kind: 2, bun: [.02, .662, -.062, .040] }, wear: { top: [.62, .085, .031], legs: [.64, .098, .034], arms: 1, shoes: [.55, .54, .5] } },
  kim: { name: 'Kim', build: [.94, .96, .94], face: [1.03, .96, .98, .90, .98, -.1], tone: [1.02, .93, .84], hair: { c: [.014, .011, .010], long: .6, kind: 2, bun: [0, .575, -.105, .034] }, wear: { top: [.80, .235, .125], legs: [.62, .092, .031], arms: 0, shoes: [.55, .54, .5] } },
  guard: { name: 'Officer Banks', guard: true, build: [1.085, 1.17, 1.16], face: [1.08, 1.17, 1.24, 1.10, 1.12, .9], tone: [.56, .45, .39], hair: { c: [.012, .010, .009], long: .38, kind: 0, beard: .8 }, wear: { top: [.205, .215, .180], legs: [.040, .046, .038], arms: 0, shoes: [.012, .011, .011] } },
};

// where each of them starts: place on the floor, which way they face, and for those who sit or lie the seat in metres: how high, how far they lean, ankles (out, ahead), hands (across, over the floor, ahead, pointing)
export const PLACES = {
  yolanda: { at: [46.6, 35.5], face: -2.33, pose: 'sit', seat: { high: .464, lean: .30, down: -.42, busy: true, legs: [[.05, .30], [.03, .36]], hands: [[-.13, .945, .40, [.85, -.15, -.45]], [.10, .955, .43, [-.45, -.45, -.75]]] } },
  zoey: { at: [28.3, 18.6], face: -PI / 2, pose: 'sit', seat: { high: .687, lean: .52, down: -.36, legs: [[.06, .30], [.05, .24]], hands: [[-.105, 1.02, .40, [.35, .10, -.9]], [.105, 1.02, .40, [-.35, .10, -.9]]] } },
  dee: { at: [11.5, 47], face: 2.4, pose: 'stand' },
  rosa: { at: [34.4, 11.4], face: 0, pose: 'lie', seat: { high: 1.651, knees: [1, 0], hands: [[.06, .11, .26], [.03, .13, .22]] } },
  kim: { at: [58.4, 11.2], face: 0, pose: 'lie', seat: { high: 1.651, side: 1.25, knees: [0, 0], hands: [[.02, .10, -.20], [-.02, .12, -.12]] } },
  guard: { at: [44, 70], face: -PI / 2, pose: 'stand' },
};

// ------------------------------------------------------------------ how they are drawn
const SKINNED = `layout(location=0)in vec3 aP;layout(location=1)in vec4 aN;layout(location=2)in vec2 aU;layout(location=3)in uvec4 aJ;layout(location=4)in vec4 aW;uniform sampler2D uPose;uniform vec3 uAt;uniform vec2 uFit,uWay;out vec3 vW,vN,vO;out vec2 vU;flat out int vM;
  vec3 place(vec3 b,out vec3 n){vec4 x=vec4(0),y=vec4(0),z=vec4(0);for(int k=0;k<4;k++){float w=aW[k];if(w<=0.)continue;int j=int(aJ[k]);x+=w*texelFetch(uPose,ivec2(0,j),0);y+=w*texelFetch(uPose,ivec2(1,j),0);z+=w*texelFetch(uPose,ivec2(2,j),0);}
    vec4 h=vec4(b,1);vec3 p=vec3(dot(x,h),dot(y,h),dot(z,h));mat3 way=mat3(uWay.x,0,uWay.y,0,1,0,-uWay.y,0,uWay.x);n=normalize(way*vec3(dot(x.xyz,aN.xyz),dot(y.xyz,aN.xyz),dot(z.xyz,aN.xyz)));return uAt+way*vec3(p.x,p.y-uFit.y,p.z)*uFit.x;}
`;
// what the people and the corridor share: the room's light from all sides, the sun through the windows, and the strip lamps of the corridor behind the door
export const AIR = `float h3(vec3 p){p=fract(p*.3183+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
  float strips(vec3 w,out vec3 l){float x=w.x-mod(w.x+200.,30.)+15.;vec3 d=vec3(clamp(w.x,x-4.,x+4.),12.6,72.5)-w;float r=dot(d,d);l=d/sqrt(r);return 215./(r+60.);}
  vec3 roomLit(vec3 w,vec3 n,vec3 v,float gloss_,out vec3 spec){spec=vec3(0);float nv=clamp(dot(n,v),0.,1.);
    if(w.z>64.4){vec3 l;float k=strips(w,l);vec3 K=vec3(1.02,1.16,.98);spec=K*k*pow(max(dot(n,normalize(v+l)),0.),mix(8.,60.,gloss_))*gloss_*.5;return K*(k*clamp(dot(n,l)*.8+.2,0.,1.)*.62+.135*(.80+.20*n.y));}
    vec3 a=roomAround(w,n)*2.15,h=normalize(v+vec3(0.,1.,0.));float s=uSunny>.5?roomSun(w+n*.12,1.)*uSun:0.;vec3 S=vec3(2.6,1.95,1.10)*s;spec=S*pow(max(dot(n,normalize(v+uL)),0.),mix(8.,60.,gloss_))*gloss_*.35+roomAround(w,vec3(0,1,0))*(pow(max(dot(n,h),0.),mix(6.,40.,gloss_))*gloss_*.30+.30*pow(1.-nv,4.)*(.3+gloss_));
    return a+S*clamp(dot(n,uL)*.92+.08,0.,1.);}
`;
export const FOLK = (CAM, LIGHT, LIT) => ({
  folk: [CAM + SKINNED + 'void main(){vM=int(aN.w*127.+.5);vU=aU;vO=aP;vec3 n;vW=place(aP,n);vN=n;gl_Position=proj(vW);}',
    `in vec3 vW,vN,vO;in vec2 vU;flat in int vM;uniform sampler2D uFace,uIris,uWords;uniform vec3 uC,uTone,uSkin,uTop,uLegs,uShoes,uHair;uniform vec4 uKind;uniform vec2 uWide;uniform float uSun,uSunny;out vec4 o;${LIGHT}${LIT}${AIR}
    void main(){vec3 v=normalize(uC-vW),n=normalize(vN);bool in_=!gl_FrontFacing;if(in_)n=-n;vec3 q=vO,c;float g=.25,wrap_=0.;vec2 dx=dFdx(vU),dy=dFdy(vU);float grain=n3(q*vec3(260.))*.5+n3(q*vec3(90.))*.5;
      vec2 wp=vec2(-q.x/(.0575*uWide.x),(q.y-.344)/.0575),wx=dFdx(wp),wy=dFdy(wp);
      bool shirt=uKind.y>.5&&abs(q.x)<.17&&(vM==3||(vM==2&&q.y<.40));int part=shirt?5:vM;
      if(part==0||part==2||(part==3&&uKind.x<.5&&(abs(q.x)>.205||uKind.y>.5))){ // skin
        vec3 t=vM==0?pow(textureGrad(uFace,vU,dx,dy).rgb,vec3(2.2)):uSkin*(.94+.12*grain);float y=dot(t,vec3(.3,.59,.11));
        if(vM==0){float scalp=smoothstep(.060,.026,y)*step(.50,q.y)*(1.-step(.058,q.z)*step(q.y,.640));vec3 s=t*uTone;s*=1.+.5*(1.-smoothstep(.0,.35,dot(s,vec3(.33))));s=mix(s,vec3(dot(s,vec3(.33))),.06);float lips=smoothstep(.30,.62,(t.r-t.g)/max(t.r,.01))*step(abs(q.x),.032)*step(q.y,.543)*step(.507,q.y)*step(.085,q.z);s=mix(s,s*vec3(.95,.72,.74),lips*.6);
          float mouth=smoothstep(1.,1.5,length((q.xy-vec2(0.,.5255))/vec2(.029,.0115))),jaw=smoothstep(.560,.530,q.y+.35*max(abs(q.x)-.045,0.)*-1.)*smoothstep(.440,.468,q.y)*smoothstep(.0,.035,q.z),lip2=smoothstep(.034,.022,abs(q.x))*smoothstep(.556,.549,q.y)*smoothstep(.525,.535,q.y)*smoothstep(.085,.095,q.z),beard=uKind.z*mouth*max(jaw,.9*lip2);s=mix(s,uHair*1.6+s*.10,clamp(beard*(.45+.75*grain),0.,.82));
          c=mix(s,uHair*1.4,scalp);g=mix(.42,.15,max(scalp,beard));}else c=t*uTone;wrap_=1.;}
      else if(part==1){c=pow(textureGrad(uIris,vU,dx,dy).rgb,vec3(2.2))*.75;g=1.;}
      else if(part==3){c=vec3(.60,.56,.50)*(.92+.16*grain);g=.05;}
      else if(part==4){c=uShoes*(.85+.3*grain);g=uKind.y>.5?.7:.3;}
      else if(part==8){c=uTop*.8;}
      else{bool leg=part==7;c=leg?uLegs:uTop;float tw=sin((q.x*.7+q.y)*2600.),near=clamp(1.-length(uC-vW)/9.,0.,1.);c*=.90+.20*n3(q*9.)+.06*tw*near;g=.08;
        if(uKind.y>.5){if(!leg&&part==5&&q.y<-.030){c=uLegs*(.90+.2*grain);if(q.y>-.066){c=vec3(.012,.011,.011);g=.5;if(q.z>.05&&abs(q.x)<.024){c=vec3(.42,.37,.24);g=.9;}}}
          if(part==5&&q.y>-.03){float b=step(abs(abs(q.x)-.070),.030)*step(abs(q.y-.262),.032)*step(0.,q.z);if(shirt){float e=smoothstep(.012,.0,abs(q.y-.418+abs(q.x)*.55))*step(0.,q.z);c*=1.-.35*e;}c*=1.-.16*b*step(.020,abs(q.y-.262))-.22*step(abs(q.x),.0035)*step(0.,q.z);vec2 s=vec2(q.x-.072,q.y-.300);float bd=length(s*vec2(1.,.80))*(1.+.10*cos(5.*atan(s.x,s.y)));if(q.z>0.&&bd<.0165){c=mix(vec3(.46,.33,.11),vec3(.20,.14,.05),smoothstep(.0085,.0095,bd)*smoothstep(.0135,.0125,bd));g=1.;}if(q.z>0.&&abs(q.x+.070)<.027&&abs(q.y-.303)<.006){c=vec3(.40,.38,.30);g=.8;}}
          if(part==6&&abs(q.x)>.20){float r=length(vec2(q.y-.335,q.z+.012));if(r<.028&&dot(vN,vec3(0,1,0))>-.6)c=mix(c,vec3(.36,.26,.08),.5*smoothstep(.028,.022,r));}}
        else if(part==5&&q.z<0.&&max(abs(wp.x),abs(wp.y))<.62){vec2 e=vec2(16.,768.)/1024.,uv=vec2(mix(e.x,e.y,wp.x+.5),.5-wp.y*.875),gg=vec2(e.y-e.x,-.875);float d=textureGrad(uWords,uv,wx*gg,wy*gg).r-.5;if(abs(wp.x)<.5&&abs(wp.y)<.56)c=mix(c,vec3(.022,.0075,.006),smoothstep(-.10,.10,d)*.93);}
        if(in_)c*=.5;}
      if(part>4&&part<8){vec3 k=q*vec3(15.,9.,15.);float e=.35,a=n3(k)+.45*n3(k*2.7);vec3 bend=vec3(n3(k+vec3(e,0,0))+.45*n3((k+vec3(e,0,0))*2.7),n3(k+vec3(0,e,0))+.45*n3((k+vec3(0,e,0))*2.7),n3(k+vec3(0,0,e))+.45*n3((k+vec3(0,0,e))*2.7))-a;n=normalize(n-(bend-n*dot(bend,n))*(uKind.y>.5?.20:part==5?.55:.85));}
      vec3 s,l=roomLit(vW,n,v,g,s);if(wrap_>.5){vec3 s2;l=mix(l,roomLit(vW,normalize(n+v*.35),v,g,s2),vec3(.45,.22,.15));}
      if(wrap_>.5)l*=1.45;float low=mix(.55,1.,smoothstep(-16.4,-9.,vW.y))*(vM==5||vM==6||vM==7?1.:mix(.80,1.,clamp(n.y*.5+.6,0.,1.)));o=vec4(show(c*l*low+(vM==1?min(s*.7,vec3(.35)):s*.55)),1);}`],
  // hair as many thin layers over the scalp, each with fewer strands than the one below it
  fur: [CAM + SKINNED + `uniform vec4 uCut;uniform float uLayers;uniform vec4 uKnot;out float vL;void main(){vM=int(aN.w*127.+.5);vU=aU;vO=aP;float l=(float(gl_InstanceID)+1.)/uLayers;vL=l;vec3 c=normalize(aP-vec3(0,.600,.012));
      float full=uCut.y<.5?1.:uCut.y<1.5?mix(.62,1.12,smoothstep(-.3,.9,c.y))*mix(1.,.80,smoothstep(.2,.9,c.z)):mix(.75,1.,smoothstep(-.1,.8,c.y));vec3 n,w=place(aP,n);vec3 k=n;if(vM==8)full=1.;w+=k*uCut.x*full*l*uFit.x+vec3(0.,-1.,0.)*(uCut.y>.5&&uCut.y<1.5?.004:0.)*l*l*uFit.x;vN=n;vW=w;gl_Position=proj(w);}`,
    `in vec3 vW,vN,vO;in vec2 vU;in float vL;flat in int vM;uniform sampler2D uFace;uniform vec3 uC,uHair;uniform vec4 uCut,uKnot;uniform float uSun,uSunny,uBeard;out vec4 o;${LIGHT}${LIT}${AIR}
    void main(){vec3 q=vO;float edge=1.;if(vM!=8){float y=dot(pow(textureLod(uFace,vU,2.).rgb,vec3(2.2)),vec3(.3,.59,.11));edge=smoothstep(.054,.028,y);if(y>.052+.022*(n3(q*420.)-.5)+.020*(n3(q*1150.)-.5)-.026*vL||(q.z>.052&&q.y<.640)||q.y<.47)discard;}
      vec3 t;float d;if(uCut.y>.5&&uCut.y<1.5){vec3 p=q*vec3(92.)+vec3(0.,vL*1.9,0.);p+=.9*(vec3(n3(p*.7),n3(p*.7+7.),n3(p*.7+13.))-.5);vec3 f=fract(p)-.5;float r=length(f.xz+.28*vec2(sin(vL*19.+f.y*6.),cos(vL*19.+f.y*6.)));d=.50-r-.30*vL+.22*(n3(q*55.+3.)-.5)-.22*(1.-edge);t=normalize(vec3(sin(vL*19.),.6,cos(vL*19.)));if(d<0.)discard;d=.35+.65*vL;}
      else if(uCut.y<.5){if(n3(q*900.)<.30+.6*vL+.25*(1.-edge))discard;t=vec3(0,1,0);d=.6+.4*vL;}
      else{vec3 k=uKnot.xyz,a=q-k;vec2 g;if(vM==8){float w=atan(a.y,a.x),e=atan(a.z,length(a.xy));g=vec2(w*3.+e*2.6,w*1.2-e);t=normalize(cross(a,vec3(.3,.2,1.)));}else{vec3 ax=normalize(k-vec3(0,.600,.012)),x=normalize(cross(ax,vec3(0,1,.01))),y_=cross(ax,x),b=q-vec3(0,.600,.012);float w=atan(dot(b,y_),dot(b,x));g=vec2(w*2.6,dot(b,ax)*9.);t=normalize(a);}
        float s=n3(vec3(g.x*26.,g.y*1.4,vL*1.5))*.6+n3(vec3(g.x*70.,g.y*2.,5.))*.4;if(s<.10+.42*vL+.40*(1.-edge))discard;d=.45+.55*s;}
      vec3 v=normalize(uC-vW),n=normalize(vN),sp,l=roomLit(vW,n,v,.2,sp);vec3 up=normalize(vec3(0,1,0)+v*.6);float sh=pow(max(1.-dot(t,up)*dot(t,up),0.),6.)*clamp(n.y*.6+.5,0.,1.);
      vec3 c=uHair*(.45+1.1*d)*l*1.5+roomAround(vW,vec3(0,1,0))*vec3(.085,.074,.062)*sh*d*step(vW.z,64.4)+sp*.10;o=vec4(show(c),1);}`],
});

// ------------------------------------------------------------------ putting them there
export async function makePeople({ gl, get, H, buffer, room }) {
  const [info, bin] = await Promise.all([get('people.json', 'json'), get('people.bin', 'arrayBuffer')]), N = info.verts, clips = new Map(), fetchClip = (f) => { if (!clips.has(f)) clips.set(f, get(f, 'arrayBuffer')); return clips.get(f); };
  const src = new Float32Array(bin, 0, N * 8), raw = new Uint8Array(bin, 0, N * 32), ibo = buffer(new Uint16Array(bin, N * 32, info.index), gl.ELEMENT_ARRAY_BUFFER), parts = new Int8Array(bin, 0, N * 32);
  const attrs = () => { for (let i = 0; i < 5; i++) gl.enableVertexAttribArray(i); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 32, 0); gl.vertexAttribPointer(1, 4, gl.BYTE, true, 32, 12); gl.vertexAttribPointer(2, 2, gl.UNSIGNED_SHORT, true, 32, 16); gl.vertexAttribIPointer(3, 4, gl.UNSIGNED_BYTE, 32, 20); gl.vertexAttribPointer(4, 4, gl.UNSIGNED_BYTE, true, 32, 24); };
  // the same body, another person: broader or slighter, and a face of its own
  const shape = (who) => {
    const { build: [, sh, wa], face: [fw, jaw, nb, nl, lip, brow], guard } = who, out = new Uint8Array(raw), P = new Float32Array(out.buffer);
    for (let i = 0; i < N; i++) {
      const o = i * 8, part = parts[i * 32 + 15]; let [x, y, z] = [src[o], src[o + 1], src[o + 2]];
      if (part <= 1) {
        const f = ss(.44, .50, y), low = ss(.560, .500, y) * ss(.0, .05, z + .03), a = Math.abs(x); x *= mix(1, fw, f) * mix(1, jaw, low * f); if (part === 0) {
          const nose = Math.exp(-((x / .016) ** 2 + ((y - .567) / .012) ** 2)) * ss(.085, .105, z), ridge = Math.exp(-((x / .012) ** 2 + ((y - .588) / .022) ** 2)) * ss(.08, .10, z); x *= 1 + (nb - 1) * nose * 1.1; z += (nl - 1) * .045 * ridge + (nb - 1) * .006 * nose;
          const mouth = Math.exp(-((x / .024) ** 2 + ((y - .526) / .009) ** 2)) * ss(.08, .10, z); z += (lip - 1) * .0060 * mouth; y += (lip - 1) * .10 * (y - .526) * mouth * 3; const br = Math.exp(-(((a - .022) / .022) ** 2 + ((y - .632) / .009) ** 2)) * ss(.07, .09, z); z += brow * .0045 * br; y -= brow * .002 * br;
          if (guard) { const chin = Math.exp(-((x / .024) ** 2 + ((y - .487) / .014) ** 2)) * ss(.05, .09, z); z += .005 * chin; y -= .005 * chin; const neck = ss(.50, .455, y); x *= 1 + .16 * neck; z = mix(z, z * 1.12, neck); } } }
      else if (part === 5 || part === 6 || part === 2 || part === 3 || part === 9) { const t = ss(.17, .10, Math.abs(x)), chest = ss(.12, .24, y) * ss(.40, .30, y); if (part === 5 || part === 9 || ((part === 2 || part === 3) && Math.abs(x) < .16)) { const seam = ss(.085, .160, Math.abs(x)) * ss(.22, .30, y); /* where the sleeve begins it is as wide as the sleeve */ if (guard && part === 5) { const a = Math.atan2(x, z + .023), rho = Math.hypot(x / .092, (z + .023) / .094), lim = .4475 - .0085 * Math.cos(2 * a) - .024 - .02 * Math.max(0, Math.cos(a)); y = Math.min(y, mix(lim, Math.max(lim, y), ss(1.10, 1.7, rho))); } if (guard && part === 3 && z > 0) z += .009 * ss(.10, .05, Math.abs(x)) * ss(.42, .38, y); x *= mix(mix(wa, sh, ss(.05, .30, y)), 1, seam); z *= mix(wa, mix(1, sh, .6), ss(.05, .30, y)); if (guard && z > 0) z -= .040 * chest * ss(.03, .10, z) * ss(.145, .09, Math.abs(Math.abs(x) - .05)); } else { const s = Math.sign(x), k = mix(1, sh, .8); /* arms keep their bones, only thicker */ const A = [.157, .376, -.015], B = Math.abs(x) < .361 ? [.361, .198, .013] : [.516, .046, .161], Q = Math.abs(x) < .361 ? A : [.361, .198, .013], d = B.map((v, k) => v - Q[k]), l2 = d.reduce((a, v) => a + v * v, 0), p = [Math.abs(x) - Q[0], y - Q[1], z - Q[2]], u = clamp((p[0] * d[0] + p[1] * d[1] + p[2] * d[2]) / l2, 0, 1.0); if (Math.abs(x) < .50) { const c = Q.map((v, e) => v + d[e] * u); const w = mix(k, 1, ss(.44, .50, Math.abs(x))); x = s * (c[0] + (Math.abs(x) - c[0]) * w); y = c[1] + (y - c[1]) * w; z = c[2] + (z - c[2]) * w; } } }
      else if (part === 7) { const s = Math.sign(x) * ss(.0, .03, Math.abs(x)), c = .105 + .045 * ss(-.1, -.9, y); x = s * c + (x - s * c) * mix(wa, 1.02, ss(-.2, -.8, y)); z *= mix(wa, 1.02, ss(-.1, -.7, y)); }
      P[o] = x; P[o + 1] = y; P[o + 2] = z;
    } return out;
  };
  const knot = ([kx, ky, kz, r]) => { // the bun: a slightly flattened ball on the head bone, drawn as hair
    const nu = 18, nv = 12, V = new ArrayBuffer(nu * nv * 32), f = new Float32Array(V), b = new Int8Array(V), u = new Uint8Array(V), I = []; for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = i / (nu - 1) * 2 * PI, e = (j / (nv - 1) - .5) * PI, n = [Math.cos(e) * Math.cos(a), Math.sin(e), Math.cos(e) * Math.sin(a)], o = j * nu + i; f.set([kx + n[0] * r, ky + n[1] * r * .88, kz + n[2] * r * .92], o * 8); b.set([...n.map((v) => Math.round(v * 127)), 8], o * 32 + 12); u[o * 32 + 20] = H.bones.head; u[o * 32 + 24] = 255; if (i < nu - 1 && j < nv - 1) I.push(o, o + nu, o + 1, o + 1, o + nu, o + nu + 1); }
    const v = gl.createVertexArray(); gl.bindVertexArray(v); buffer(new Uint8Array(V)); attrs(); buffer(new Uint16Array(I), gl.ELEMENT_ARRAY_BUFFER); gl.bindVertexArray(null); return { v, n: I.length }; };
  const list = {};
  for (const [id, who] of Object.entries(CAST)) {
    const v = gl.createVertexArray(); gl.bindVertexArray(v); buffer(shape(who)); attrs(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ibo); gl.bindVertexArray(null);
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA32F, 3, H.joints); for (const q of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, q, gl.NEAREST);
    const fig = makeHer(H, fetchClip, TALL * who.build[0], [0, 0], (x, z) => p.free(x, z)), p = list[id] = { id, ...who, v, t, fig, bun: who.hair.bun && knot(who.hair.bun), free: room, here: true, lift: 0, tall: TALL * who.build[0], soles: null, look: null, eye: [0, 0], nod: 0, mood: 0, seed: Object.keys(list).length * 7.3, goal: null }; const q = PLACES[id]; Object.assign(p, { pose: q.pose, seat: q.seat }); Object.assign(fig, { x: q.at[0], z: q.at[1], h: q.face });
  }
  await Promise.all([0, 1, 3, 16, 17].map((i) => list.dee.fig.load(i))); for (const p of Object.values(list)) for (const i of [0, 1]) await p.fig.load(i); for (const i of [2, 3, 4, 5, 16, 17]) for (const p of [list.dee, list.guard]) await p.fig.load(i);
  const rig = pose(H, list);
  return { list, info, ...rig,
    // everyone in view: cam sets the camera, sky the room's light, common what show() needs, seen(place, radius) says what the picture holds
    draw({ P, cam, sky, common, seen, time, eye, tex, layers }) {
      const busy = []; for (const p of Object.values(list)) { if (!p.here) continue; const at = [p.fig.x, FLOOR + (p.lift || 0) + (p.pose === 'stand' ? 9 : p.pose === 'sit' ? 10 : 20), p.fig.z]; p.seen = seen(at, 12); if (!p.seen) continue; p.far = Math.hypot(eye[0] - at[0], eye[1] - at[1], eye[2] - at[2]); const M = rig.bones(p, time); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, p.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 3, H.joints, gl.RGBA, gl.FLOAT, M); const j = H.bones.head * 12, c = Math.cos(p.fig.h), s = Math.sin(p.fig.h), q = [0, 4, 8].map((k) => M[j + k + 1] * .56 + M[j + k + 3]); p.head = [p.fig.x + (c * q[0] - s * q[2]) * TALL, FLOOR + (q[1] - p.fig.ground) * TALL, p.fig.z + (s * q[0] + c * q[2]) * TALL]; p.soles = p.pose === 'stand' ? p.fig.feet.flatMap((f) => [f.ball[0] * p.tall, f.ball[1] * p.tall, Math.max(0, f.low) * p.tall]) : p.pose === 'sit' ? [7, 8].flatMap((b) => { const a = p.fig.rig.joint(b), x = a[0], z = a[2] - .09; return [p.fig.x + (c * x - s * z) * p.tall, p.fig.z + (s * x + c * z) * p.tall, 0]; }) : null; busy.push(p); }
      const put = (g, p) => { gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, p.t); gl.uniform1i(g.u.uPose, 0); gl.uniform3f(g.u.uAt, p.fig.x, FLOOR, p.fig.z); gl.uniform2f(g.u.uFit, TALL * p.build[0], p.fig.ground); gl.uniform2f(g.u.uWay, Math.cos(p.fig.h), Math.sin(p.fig.h)); gl.uniform1f(g.u.uSunny, p.fig.z < 60 ? 1 : 0); gl.uniform3fv(g.u.uHair, p.hair.c); }, on = (n, t, u) => { if (!u) return; gl.activeTexture(gl.TEXTURE0 + n); gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform1i(u, n); };
      let g = P.folk; cam(g); sky(g); common(g); on(1, tex.face, g.u.uFace); on(2, tex.iris, g.u.uIris); on(3, tex.words, g.u.uWords); gl.uniform2fv(g.u.uWide, H.suit.words); gl.uniform3fv(g.u.uSkin, H.skin.map((v) => v ** 2.2));
      for (const p of busy) { put(g, p); gl.uniform3fv(g.u.uTone, p.tone); gl.uniform3fv(g.u.uTop, p.wear.top); gl.uniform3fv(g.u.uLegs, p.wear.legs); gl.uniform3fv(g.u.uShoes, p.wear.shoes); gl.uniform4f(g.u.uKind, p.wear.arms, p.guard ? 1 : 0, p.hair.beard || 0, 0); gl.bindVertexArray(p.v); gl.drawElements(gl.TRIANGLES, p.guard ? info.index : info.parts[9][0], gl.UNSIGNED_SHORT, 0); if (p.bun) { gl.uniform3fv(g.u.uTop, p.hair.c); gl.bindVertexArray(p.bun.v); gl.drawElements(gl.TRIANGLES, p.bun.n, gl.UNSIGNED_SHORT, 0); } }
      g = P.fur; cam(g); sky(g); common(g); on(1, tex.face, g.u.uFace); for (const p of busy) { const n = Math.max(3, Math.round(layers * (p.hair.kind === 1 ? 1.4 : p.hair.kind ? 1 : .35) * clamp(1.25 - p.far / 45, .3, 1))); put(g, p); gl.uniform4f(g.u.uCut, p.hair.long / 100, p.hair.kind, 0, 0); gl.uniform4f(g.u.uKnot, ...(p.hair.bun || [0, .60, -.10, .04])); gl.uniform1f(g.u.uLayers, n); gl.bindVertexArray(p.v); gl.drawElementsInstanced(gl.TRIANGLES, info.parts[0][1], gl.UNSIGNED_SHORT, info.parts[0][0] * 2, n); if (p.bun) { gl.bindVertexArray(p.bun.v); gl.drawElementsInstanced(gl.TRIANGLES, p.bun.n, gl.UNSIGNED_SHORT, 0, Math.ceil(n * .7)); } }
      gl.bindVertexArray(null); gl.activeTexture(gl.TEXTURE0); return busy;
    } };
}

// ------------------------------------------------------------------ sitting, lying, looking
function pose(H, list) {
  const len = (a) => Math.hypot(...a), sub = (a, b) => a.map((v, i) => v - b[i]), add = (a, b, k = 1) => a.map((v, i) => v + b[i] * k), dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const ARM = [[17, 20, 23], [19, 22, 25]], FINGER = [28, 33];
  // the end of a limb goes to `to`; the middle joint points towards `pole`
  const limb = (R, [a, b, c], to, pole) => { const h = R.joint(a), k = R.joint(b), e = R.joint(c), l1 = len(sub(k, h)), l2 = len(sub(e, k)); let d = sub(to, h), far = clamp(len(d), Math.abs(l1 - l2) + .01, (l1 + l2) * .999); const n = d.map((v) => v / len(d)), side = add(pole, n, -dot(pole, n)), sl = len(side) || 1, cos = clamp((l1 * l1 + far * far - l2 * l2) / (2 * l1 * far), -1, 1), K = add(add(h, n, l1 * cos), side.map((v) => v / sl), l1 * Math.sqrt(1 - cos * cos)), E = add(h, n, far);
    const below = R.below(a), low = R.below(b), R1 = R.between(sub(k, h), sub(K, h)); R.carry(below, R1, h, h); const k2 = R.joint(b), e2 = R.joint(c); R.carry(low, R.between(sub(e2, k2), sub(E, k2)), k2, k2); };
  const turn = (R, bone, rot) => { const p = R.joint(bone); R.carry(R.below(bone), rot, p, p); };
  const about = (ax, a) => { const c = Math.cos(a), s = Math.sin(a), k = 1 - c, [x, y, z] = ax; return [c + x * x * k, x * y * k - z * s, x * z * k + y * s, y * x * k + z * s, c + y * y * k, y * z * k - x * s, z * x * k - y * s, z * y * k + x * s, c + z * z * k]; };
  const X = [1, 0, 0], Y = [0, 1, 0];
  const all = (R) => R.below(0);
  // eyes and head follow someone: neck and head share the turn
  const heads = (p, R, yaw, pitch) => { for (const [b, k] of [[13, .25], [18, .3], [24, .45]]) { turn(R, b, R.turnY(yaw * k)); const c = Math.cos(yaw), s = Math.sin(yaw); turn(R, b, about([c, 0, s], pitch * k)); } };
  const hold = (R, end, fn) => { const m = R.below(end), keep = m.map((b) => R.now.slice(b * 12, b * 12 + 12)), from = R.joint(end); fn(); const to = R.joint(end); m.forEach((b, i) => { R.now.set(keep[i], b * 12); }); R.carry(m, [1, 0, 0, 0, 1, 0, 0, 0, 1], from, to); };
  const sit = (p, time) => { // seat: how high over the floor (metres), lean, how the legs stand, where the hands are (across, over the floor, ahead)
    const F = p.fig, R = (F.poseAt(time + p.seed), F.rig), g = F.ground, s = p.seat, hip = R.joint(1); R.carry(all(R), [1, 0, 0, 0, 1, 0, 0, 0, 1], [0, 0, 0], [0, g + s.high + .098 - hip[1], 0]);
    turn(R, 0, about(X, .10)); const breath = Math.sin(time * 1.5 + p.seed) * .008, l = (s.lean + .10 * p.mood + breath) / 3; for (const b of [6, 9, 10]) turn(R, b, about(X, -l * 1.15));
    [[1, 4, 7], [2, 5, 8]].forEach((L, i) => { const w = i ? -1 : 1, h = R.joint(L[0]), q = s.legs[i]; hold(R, L[2], () => limb(R, L, [h[0] + w * q[0], g + .088 + (q[2] || 0), h[2] - q[1]], [w * .18, 1, -.75])); });
    ARM.forEach((L, i) => { const w = i ? -1 : 1, q = s.hands[i], t = [q[0] + (i ? .004 : .010) * Math.sin(time * (s.busy ? 5.2 : .7) + i + p.seed) * (s.busy && !i ? 0 : 1), g + q[1] + .004 * Math.sin(time * .9 + i * 2), -q[2] + (s.busy && i ? .008 * Math.sin(time * 7.3) * Math.max(0, Math.sin(time * .6)) : 0)]; limb(R, L, t, [w * .75, -.75, .35]);
      const a = R.joint(L[2]), f = R.joint(FINGER[i]); turn(R, L[2], R.between(sub(f, a), q[3] ? q[3] : [-w * .45, -.35, -.85])); });
    heads(p, R, p.eye[0], p.eye[1] + (s.down || 0) * (1 - p.mood) + .03 * Math.sin(time * .43 + p.seed)); return R.now; };
  const lie = (p, time) => { // on her back, head towards the window; one knee up
    const F = p.fig, R = (F.poseAt(time * .8 + p.seed), F.rig), s = p.seat, side = s.side || 0; const h0 = R.joint(0); R.carry(all(R), [-1, 0, 0, 0, 0, -1, 0, -1, 0], h0, [0, F.ground + s.high + .125, 0]); if (side) { const m = R.joint(0); R.carry(all(R), about([0, 0, 1], side), m, [m[0], F.ground + s.high + .165, m[2]]); }
    [[1, 4, 7], [2, 5, 8]].forEach((L, i) => { const h = R.joint(L[0]), up = s.knees[i]; limb(R, L, [h[0] + (i ? .05 : -.05) * 1, F.ground + s.high + (up ? .09 : .07), h[2] + (up ? .50 : .80)], [side ? -Math.sin(side) : 0, 1, .1]); if (up) turn(R, L[2], about(X, 1.1)); });
    ARM.forEach((L, i) => { const w = i ? 1 : -1, c = R.joint(11), t = s.hands[i], b = .010 * Math.sin(time * 1.2 + p.seed); limb(R, L, [c[0] + w * t[0], c[1] + t[1] + b, c[2] + t[2]], [w, -.1, .2]); });
    return R.now; };
  return { limb, turn, about,
    // the bones of one person for this moment, and where the head is
    bones(p, time) {
      let M; if (p.pose === 'sit') M = sit(p, time); else if (p.pose === 'lie') M = lie(p, time); else { M = p.fig.pose(time); if (Math.abs(p.eye[0]) + Math.abs(p.eye[1]) > .01) { const R = p.fig.rig, keep = [...R.below(13)].map((b) => [b, R.now.slice(b * 12, b * 12 + 12)]); heads(p, R, p.eye[0], p.eye[1]); M = R.now.slice(); for (const [b, k] of keep) R.now.set(k, b * 12); } }
      return M; },
    // where they look: towards `who` when near enough to notice, else back to what they were doing
    gaze(p, dt, at) { const F = p.fig, T = TALL * p.build[0]; let y = 0, e = 0; if (at) { const d = [at[0] - F.x, at[1] - (FLOOR + p.lift + (p.pose === 'sit' ? (p.seat.high + .72) : 1.56) * T), at[2] - F.z], a = wrap(Math.atan2(d[0], -d[2]) - F.h), flat = Math.hypot(d[0], d[2]); if (Math.abs(a) < 1.9) { y = clamp(a, -1.05, 1.05); e = clamp(Math.atan2(d[1], flat), -.5, .5); } }
      const k = ease(dt, at ? 5 : 2.6); p.eye[0] += (y - p.eye[0]) * k; p.eye[1] += (e - p.eye[1]) * k; p.mood += ((at ? 1 : 0) - p.mood) * k; },
  };
}
