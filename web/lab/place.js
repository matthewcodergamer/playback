// What moves in the cell and what lies behind its door: the door leaf, the curtain on its rope, a book and a running tap; the corridor with its strip lamps, other doors, and the barred gate at its end.
// Room axes as everywhere: x along the window wall, y up, z into the room; 1 unit is 9 cm. The cell's back wall stands at z 64.2, the corridor lies behind it.
import { AIR } from './people.js';
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t, soft = (t) => t * t * (3 - 2 * t);
const FLOOR = -16.4, HINGE = [14.2, 64.1], DOOR = [14.2, 28.3, 10.1];
export const HALL = { near: 66, far: 84, from: -10, to: 172, gate: 122, top: 12.8 };

// the leaf of the door and the old, fixed curtain are taken out of the room's triangles before those go to the graphics chip: the leaf is drawn by itself, the curtain is a new one that moves
export function takeOut(cell, J) {
  const vb = J.cell.verts * 16, P = new Uint16Array(cell, 0, vb / 2), I = new Uint32Array(cell, vb, J.cell.index), at = (i, k) => J.cell.lo[k] + P[i * 8 + k] / 65535 * (J.cell.hi[k] - J.cell.lo[k]), mat = (i) => (P[i * 8 + 3] / 65535 * 31.999 + .004) >> 1, inside = (i, b) => b.every(([lo, hi], k) => { const v = at(i, k); return v >= lo && v <= hi; });
  const leaf = [], D = [[14.1, 28.4], [-16.45, 10.2], [63.5, 64.205]], C = [[-16.6, -12.2], [-16, 6.9], [41.5, 43.6]];
  for (let t = 0; t < J.cell.fuzz[0]; t += 3) { const a = I[t]; if (at(a, 2) < 41.4) continue; const q = [I[t], I[t + 1], I[t + 2]], m = mat(a); if ((m === 3 || m === 7) && q.every((i) => inside(i, D))) { leaf.push(...q); I.fill(0, t, t + 3); } else if ((m === 6 || m === 0) && q.every((i) => inside(i, C))) I.fill(0, t, t + 3); }
  return new Uint32Array(leaf);
}

// ------------------------------------------------------------------ the corridor, made of plain faces; what they are made of is worked out dot by dot
const WALL = 0, GROUND = 1, ROOF = 2, LAMP = 3, STEEL = 4, BARS = 5, SIGN = 6, GLASS = 7, PANE = 8, PAGE = 9, COVER = 10, INNER = 11;
function faces() {
  const V = [], I = []; const quad = (a, b, c, d, n, m, uv = [[0, 1], [1, 1], [1, 0], [0, 0]]) => { const o = V.length / 9; [a, b, c, d].forEach((p, i) => V.push(...p, ...n, m, ...uv[i])); I.push(o, o + 1, o + 2, o, o + 2, o + 3); };
  const alongX = (x0, x1, y0, y1, z, n, m, uv) => quad([x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z], [0, 0, n], m, uv), alongZ = (z0, z1, y0, y1, x, n, m, uv) => quad([x, y0, z0], [x, y0, z1], [x, y1, z1], [x, y1, z0], [n, 0, 0], m, uv), flat = (x0, x1, z0, z1, y, n, m, uv) => quad([x0, y, z0], [x1, y, z0], [x1, y, z1], [x0, y, z1], [0, n, 0], m, uv);
  const box = (x0, x1, y0, y1, z0, z1, m) => { alongX(x0, x1, y0, y1, z0, -1, m); alongX(x0, x1, y0, y1, z1, 1, m); alongZ(z0, z1, y0, y1, x0, -1, m); alongZ(z0, z1, y0, y1, x1, 1, m); flat(x0, x1, z0, z1, y0, -1, m); flat(x0, x1, z0, z1, y1, 1, m); };
  const { near, far, from, to, gate, top } = HALL, wall = (z, n, holes) => { let x = from; for (const [a, b, lo, hi] of holes) { alongX(x, a, FLOOR, top, z, n, WALL); if (lo > FLOOR) alongX(a, b, FLOOR, lo, z, n, WALL); alongX(a, b, hi, top, z, n, WALL); x = b; } alongX(x, to, FLOOR, top, z, n, WALL); };
  // the wall of the cell with its door and its window, and the wall across
  const others = [[52, 65], [78, 91], [104, 117]], across = [[2, 15], [34, 47], [66, 79], [96, 109]]; wall(near, 1, [[DOOR[0], DOOR[1], FLOOR, DOOR[2]], [32, 42.8, -4.5, 9]]); wall(far, -1, []);
  const frame = (x0, x1, y1, z, n) => { const d = .5 * n, a = Math.min(z, z + d), b = Math.max(z, z + d); box(x0 - 1.1, x0, FLOOR, y1 + 1.1, a, b, STEEL); box(x1, x1 + 1.1, FLOOR, y1 + 1.1, a, b, STEEL); box(x0, x1, y1, y1 + 1.1, a, b, STEEL); };
  frame(DOOR[0], DOOR[1], DOOR[2], near, 1); for (const [a, b] of others) { frame(a, b, 10.1, near, 1); alongX(a, b, FLOOR, 10.1, near + .1, 1, STEEL); alongX(a + 5.6, a + 7.6, -2, 5.9, near + .16, 1, GLASS); box(b - 1.6, b - .7, -6.6, -5.4, near, near + .9, BARS); } for (const [a, b] of across) { frame(a, b, 10.1, far, -1); alongX(a, b, FLOOR, 10.1, far - .1, -1, STEEL); alongX(a + 5.4, a + 7.4, -2, 5.9, far - .16, -1, GLASS); box(a + .7, a + 1.6, -6.6, -5.4, far - .9, far, BARS); }
  // the opening: its two sides, its lintel, its sill; the pane beside it
  alongZ(64.2, near, FLOOR, DOOR[2], DOOR[0], 1, STEEL); alongZ(64.2, near, FLOOR, DOOR[2], DOOR[1], -1, STEEL); flat(DOOR[0], DOOR[1], 64.2, near, DOOR[2], -1, STEEL); flat(DOOR[0], DOOR[1], 62.9, near, FLOOR + .03, 1, GROUND); alongX(32, 42.8, -4.5, 9, near - .3, 1, GLASS); box(31, 43.8, 9, 10, near, near + .4, STEEL); box(31, 43.8, -5.5, -4.5, near, near + .4, STEEL); box(31, 32, -4.5, 9, near, near + .4, STEEL); box(42.8, 43.8, -4.5, 9, near, near + .4, STEEL);
  flat(from, to, near, far, FLOOR, 1, GROUND); flat(from, to, near, far, top, -1, ROOF); alongZ(near, far, FLOOR, top, from, 1, WALL); alongZ(near, far, FLOOR, top, to, -1, INNER);
  for (let x = -5; x < to; x += 30) { box(x - 4.2, x + 4.2, top - .75, top, 71, 74, STEEL); flat(x - 4, x + 4, 71.2, 73.8, top - .78, -1, LAMP); } box(from, to, top - 1.9, top - 1.3, near + 1.2, near + 1.8, BARS); box(from, to, top - 1.5, top - 1.1, far - 1.6, far - 1.2, STEEL);        // lamps, pipes
  alongX(99, 110, -2, 6.5, near + .06, 1, SIGN, [[0, .5], [1, .5], [1, 0], [0, 0]]); flat(106, 118, 70, 80, FLOOR + .02, 1, SIGN, [[0, 1], [0, .5], [.5, .5], [.5, 1]]); alongX(29.8, 31, 3.4, 5.4, near + .07, 1, SIGN, [[.5, .75], [.75, .75], [.75, .5], [.5, .5]]);
  // beyond the gate: a big dim room with evening in its windows
  for (const z of [68.5, 74, 79.5]) alongZ(z - 2, z + 2, -1, 8, to - .1, -1, PANE);
  const hall = I.length; { const g = gate; box(g - .4, g + .4, FLOOR, FLOOR + 1, near, far, BARS); box(g - .5, g + .5, top - 2.6, top, near, far, BARS); for (let z = near + .5; z < near + 5; z += .95) box(g - .2, g + .2, FLOOR, top - 2, z - .2, z + .2, BARS); for (let z = far - 4.2; z < far; z += .95) box(g - .2, g + .2, FLOOR, top - 2, z - .2, z + .2, BARS); }
  const fixed = I.length; { const g = gate + .75, a = near + 4.4, b = far - 3.8; for (let z = a + .2; z < b; z += .95) box(g - .2, g + .2, FLOOR + .3, top - 2.4, z - .2, z + .2, BARS); for (const y of [FLOOR + .3, -5.4, top - 3.1]) box(g - .32, g + .32, y, y + .8, a, b, BARS); box(g - .5, g + .5, -7.2, -3.8, a, a + 1.6, STEEL); }
  const slide = I.length;
  // an open book, held in two hands; and the pencil
  const book = V.length / 9; { const w = 1.25, h = 1.75, t = .10; for (const s of [-1, 1]) { const e = .42; quad([0, 0, -h / 2], [s * w, e, -h / 2], [s * w, e, h / 2], [0, 0, h / 2], [-s * .32, .95, 0], PAGE, [[0, 0], [1, 0], [1, 1], [0, 1]]); quad([0, -t, -h / 2 - .06], [s * (w + .05), e - t, -h / 2 - .06], [s * (w + .05), e - t, h / 2 + .06], [0, -t, h / 2 + .06], [s * .32, -.95, 0], COVER); quad([s * (w + .05), e - t, -h / 2], [s * w, e, -h / 2], [s * w, e, h / 2], [s * (w + .05), e - t, h / 2], [s, 0, 0], PAGE); } } const pages = I.length;
  return { V: new Float32Array(V), I: new Uint16Array(I), hall, fixed, slide, pages, book };
}
function signs(gl) { // words painted by the prison, drawn once
  const c = document.createElement('canvas'), S = c.width = c.height = 512, g = c.getContext('2d'); g.fillStyle = '#e4dcc8'; g.fillRect(0, 0, S, S / 2); g.strokeStyle = '#7e2a22'; g.lineWidth = 7; g.strokeRect(12, 12, S - 24, S / 2 - 24); g.fillStyle = '#8c2a20'; g.textAlign = 'center'; g.font = '600 118px "Barlow Condensed",sans-serif'; g.fillText('STOP', S / 2, 122); g.font = '600 42px "Barlow Condensed",sans-serif'; g.fillText('WAIT HERE UNTIL AN', S / 2, 176); g.fillText('OFFICER OPENS THE GATE', S / 2, 220);
  g.clearRect(0, S / 2, S, S / 2); g.fillStyle = '#d7cf9a'; g.font = '600 74px "Barlow Condensed",sans-serif'; g.save(); g.translate(64, S * .75); g.scale(1, 1); g.textAlign = 'left'; g.fillText('DAY', -40, -10); g.fillText('ROOM', -40, 62); g.restore(); g.fillStyle = '#e8e2d2'; g.fillRect(S / 2, S / 2, S / 4, S / 4); g.fillStyle = '#2b3a46'; g.textAlign = 'center'; g.font = '600 78px "Barlow Condensed",sans-serif'; g.fillText('C11', S * .625, S * .655);
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, c); gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE); return t;
}

export const PLACE = (CAM, LIGHT, LIT) => ({
  hall: [CAM + `layout(location=0)in vec3 aP;layout(location=1)in vec3 aN;layout(location=2)in float aM;layout(location=3)in vec2 aU;uniform mat3 uTurn;uniform vec3 uMove;out vec3 vW,vN,vO;out vec2 vU;flat out int vM;void main(){vO=aP;vW=uTurn*aP+uMove;vN=uTurn*aN;vU=aU;vM=int(aM+.5);gl_Position=proj(vW);}`,
    `in vec3 vW,vN,vO;in vec2 vU;flat in int vM;uniform sampler2D uSign;uniform vec3 uC;uniform float uSun,uSunny;out vec4 o;${LIGHT}${LIT}${AIR}
    float line(float d,float w,float px){return 1.-smoothstep(w-px,w+px,abs(d));}
    void main(){vec3 v=normalize(uC-vW),n=normalize(vN);if(!gl_FrontFacing)n=-n;vec3 c=vec3(.3),em=vec3(0);float g=.15;vec2 q=abs(n.z)>.5?vW.xy:abs(n.x)>.5?vW.zy:vW.xz;vec2 dx=dFdx(vU),dy=dFdy(vU);float px=length(fwidth(vW))*.7+.004,dirt=n3(vec3(q*.23,1.))*.6+n3(vec3(q*.9,4.))*.4;
      if(vM==0){vec2 b=vec2(q.x/4.4,(q.y+16.4)/2.2);b.x+=.5*mod(floor(b.y),2.);vec2 f=abs(fract(b)-.5);float joint=max(line((.5-f.x)*4.4,.05,px),line((.5-f.y)*2.2,.05,px))*clamp(.10/px,0.,1.);bool low=q.y<-3.6;c=low?vec3(.115,.205,.165):vec3(.52,.50,.40);c=mix(c,vec3(.075,.12,.105),line(q.y+3.6,.16,px)*.8);c*=1.-.28*joint;c*=.80+.35*dirt;c*=1.-.45*smoothstep(-14.6,-16.4,q.y);if(q.y<-15.2)c=vec3(.018,.019,.019);g=low?.35:.12;n=normalize(n+.05*clamp(1.-px*4.,0.,1.)*(vec3(n3(vec3(q*5.,1.)),n3(vec3(q*5.,7.)),n3(vec3(q*5.,13.)))-.5));}
      else if(vM==1){float t=n3(vec3(q*1.6,2.))*.5+n3(vec3(q*6.,9.))*.5;c=mix(vec3(.085,.095,.075),vec3(.17,.18,.145),dirt)*(.85+.3*t);float way=line(q.y-68.6,.22,px)+line(q.y-81.4,.22,px);if(vW.z>66.)c=mix(c,vec3(.42,.34,.08),clamp(way,0.,1.)*smoothstep(.25,.55,t+.25*dirt));g=.55-.3*t;}
      else if(vM==2){c=vec3(.10,.105,.095)*(.8+.4*dirt);}
      else if(vM==3){em=vec3(1.5,1.62,1.48);c=vec3(0);}
      else if(vM==4){c=vec3(.120,.235,.300)*(.80+.36*dirt);float chip=smoothstep(.80,.86,n3(vec3(q*3.1,3.))*.75+n3(vec3(q*9.,8.))*.30)*smoothstep(-6.,-15.,q.y+3.*dirt);c=mix(c,vec3(.05,.045,.04),chip*.7);g=.45;}
      else if(vM==5){c=vec3(.115,.125,.120)*(.8+.4*dirt);g=.6;}
      else if(vM==6){vec4 t=textureGrad(uSign,vU,dx,dy);if(t.a<.35)discard;c=pow(t.rgb,vec3(2.2))*(.7+.3*dirt);if(n.y>.5){if(n3(vec3(q*3.,5.))<.34)discard;c*=.55;}}
      else if(vM==7){c=vec3(.006,.008,.009);g=1.;float w=max(line(fract((q.x+q.y)/.55)-.5,.06,.12),line(fract((q.x-q.y)/.55)-.5,.06,.12));c+=.012*w;}
      else if(vM==8){vec2 k=abs(fract(vec2((vW.z-66.5)/2.75,(vW.y+1.)/3.))-.5);em=mix(vec3(2.1,1.15,.52),vec3(.03),step(.44,max(k.x,k.y)));c=vec3(0);}
      else if(vM==9){float l=fract(vU.y*17.),t=step(.35,l)*step(l,.62)*step(.12,vU.x)*step(vU.x,.86+.08*n3(vec3(floor(vU.y*17.),1.,2.)))*step(.10,vU.y)*step(vU.y,.92);c=vec3(.66,.62,.52)*(1.-.34*t);}
      else if(vM==10){c=vec3(.13,.035,.03);g=.35;}
      else c=vec3(.10,.09,.07)*(.6+.5*dirt);
      vec3 s,l=roomLit(vW,n,v,g,s);float side=min(vW.z-66.,84.-vW.z),level=min(vW.y+16.4,12.8-vW.y),corner=vM<3&&vW.z>65.9?mix(.62,1.,clamp((abs(n.y)>.5?side:abs(n.z)>.5?level:min(side,level))/2.6,0.,1.)):1.;
      o=vec4(show(c*l*corner+s*.9+em),1);}`],
  // the curtain: as much cloth as it has stays the same, so the further it is drawn the shallower its folds
  sheet: [CAM + `uniform vec4 uCloth;uniform vec4 uHer;uniform float uT;out vec3 vW,vN;out vec2 vU;const float LEN=23.,N=7.;
    float rope(float x){return x<-12.45?mix(6.5,5.46,clamp((x+17.25)/4.8,0.,1.)):mix(5.46,6.75,pow(clamp((x+12.45)/14.2,0.,1.),1.6))-.35*sin(3.1416*clamp((x+12.45)/14.2,0.,1.));}
    vec3 at(vec2 u){float W=uCloth.y,x=-17.05+u.x*W,top=rope(x)-.02,h=u.y,y=mix(top,-15.6,h),k=6.2832*N,A=sqrt(max((LEN/W)*(LEN/W)-1.,.02)*2.)/k*W;A=min(A,.98)*mix(.80,1.12,smoothstep(0.,.35,h));
      float p=k*u.x+.5*sin(u.x*9.+h*2.2)+.35*h*sin(u.x*21.);vec3 q=vec3(x+.22*A*cos(p*.5+h),y,42.85+A*sin(p)+.10*sin(h*7.+u.x*13.));float hang=h*h;q.x+=uCloth.z*hang*(.4+.6*u.x);q.z+=uCloth.w*hang+.10*hang*sin(uT*.9+u.x*5.);q.y+=.06*abs(uCloth.z)*hang;
      vec2 d=q.xz-uHer.xy;float r=length(vec2(d.x,d.y*.7)),in_=smoothstep(3.1,.6,r)*smoothstep(-.02,.25,h);q.z+=(uHer.z*2.4-d.y*.55)*in_;return q;}
    void main(){vec2 u=vec2(float(gl_VertexID&1)+float(gl_InstanceID%72),float(gl_VertexID>>1)+float(gl_InstanceID/72))/vec2(72.,15.);vU=u;vW=at(u);vec3 a=at(u+vec2(.004,0.))-vW,b=at(u+vec2(0.,.01))-vW;vN=normalize(cross(a,b));gl_Position=proj(vW);}`,
    `in vec3 vW,vN;in vec2 vU;uniform vec3 uC;uniform float uSun,uSunny;out vec4 o;${LIGHT}${LIT}${AIR}
    void main(){vec3 v=normalize(uC-vW),n=normalize(vN);if(dot(n,v)<0.)n=-n;float px=length(fwidth(vU*vec2(23.,22.))),weave=sin(vU.x*23.*46.)*sin(vU.y*22.*46.)*clamp(1.-px*18.,0.,1.),hem=smoothstep(.0035,.002,abs(vU.y-.972))+smoothstep(.0035,.002,abs(vU.y-.014));
      vec3 c=vec3(.245,.232,.236)*(.86+.28*n3(vec3(vU*vec2(30.,24.),2.))+.05*weave)*(1.-.18*hem),s,l=roomLit(vW,n,v,.04,s),s2,back=roomLit(vW,-n,v,.04,s2);o=vec4(show(c*(l+.30*back)+s*.3),1);}`],
  // a thread of water from the tap
  tap: [CAM + 'uniform vec3 uFrom;uniform float uT,uDrop;out vec2 vU;void main(){vec2 u=vec2(gl_VertexID&1,gl_VertexID>>1);vU=u;vec3 r=normalize(cross(vec3(0,1,0),uC-uFrom));vec3 w=uFrom-vec3(0.,u.y*uDrop,0.)+r*(u.x*2.-1.)*(.13-.05*u.y+.015*sin(u.y*14.-uT*30.));gl_Position=proj(w);}', 'in vec2 vU;uniform float uT,uA;out vec4 o;void main(){float x=vU.x*2.-1.,s=pow(1.-abs(x),.5),b=.5+.5*sin(vU.y*37.-uT*60.+x*4.);o=vec4(vec3(.62,.70,.72)*(.35+.5*b*s),1.)*uA*s*.7;}'],
});

export function makePlace({ gl, buffer, J, leaf, cell }) {
  const F = faces(), v = gl.createVertexArray(); gl.bindVertexArray(v); buffer(F.V); for (const [i, n, o] of [[0, 3, 0], [1, 3, 12], [2, 1, 24], [3, 2, 28]]) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, 36, o); } buffer(F.I, gl.ELEMENT_ARRAY_BUFFER); gl.bindVertexArray(null);
  const door = gl.createVertexArray(); gl.bindVertexArray(door); gl.bindBuffer(gl.ARRAY_BUFFER, cell.vbo); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.UNSIGNED_SHORT, true, 16, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.BYTE, true, 16, 8); gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 2, gl.UNSIGNED_SHORT, true, 16, 12); buffer(leaf, gl.ELEMENT_ARRAY_BUFFER); gl.bindVertexArray(null);
  const sign = signs(gl), sheet = gl.createVertexArray(), ONE = [1, 0, 0, 0, 1, 0, 0, 0, 1];
  const me = {
    door: 0, doorTo: 0, gate: 0, gateTo: 0, curtain: 0, curtainTo: 0, width: 4.6, sway: 0, lag: 0, pull: 0, water: 0, waterTo: 0, book: null, pushed: 0,             // 0 shut, 1 open; curtain: 0 pushed aside, 1 drawn
    get open() { return me.door > .72; }, get through() { return me.gate > .8; },
    reset() { Object.assign(me, { door: 0, doorTo: 0, gate: 0, gateTo: 0, curtain: 0, curtainTo: 0, width: 4.6, sway: 0, lag: 0, water: 0, waterTo: 0 }); },
    step(dt, who, speed) {
      me.door = clamp(me.door + clamp(me.doorTo - me.door, -dt / 1.5, dt / 1.7), 0, 1); me.gate = clamp(me.gate + clamp(me.gateTo - me.gate, -dt / 3, dt / 3.2), 0, 1); me.water += (me.waterTo - me.water) * (1 - Math.exp(-dt * 9));
      const was = me.width; me.curtain = clamp(me.curtain + clamp(me.curtainTo - me.curtain, -dt / 1.15, dt / 1.25), 0, 1); me.width = mix(4.6, 18.4, soft(me.curtain)); const v = dt ? (me.width - was) / dt : 0; me.pull += (-me.lag * 26 - me.pull * 3.2 - v * 2.6) * dt; me.lag = clamp(me.lag + me.pull * dt, -2.6, 2.6); // the hem is slower than the rings
      const d = who ? Math.hypot(clamp(who[0], -17, -17 + me.width) - who[0], 42.85 - who[1]) : 99; me.pushed += ((d < 3 ? clamp(speed / 14, 0, 1) : 0) - me.pushed) * (1 - Math.exp(-dt * 6)); me.sway += (Math.sin(performance.now() / 900) * .05 - me.sway) * Math.min(1, dt * 3); me.who = who;
    },
    // what a wall is, here: where she may walk and where the camera may not go, once the door stands open
    walk(x, z) { if (!me.open) return false; if (x > 15.7 && x < 26.8 && z > 61 && z < 68) return true; return z > 67.4 && z < 82.4 && x > 15.6 && x < (me.through ? HALL.to - 6 : HALL.gate - 2.4) && (!me.through || Math.abs(x - HALL.gate) > 2.4 || (z > 71.5 && z < 79)); },
    hides(x, y, z) { return me.width > 7 && Math.abs(z - 42.85) < 1.5 && x < me.width - 16.4 && y < 6.6; },                                          // the curtain, for the camera: she herself walks through it
    clear(x, y, z) { if (!me.open || y < -15.4) return false; if (z > 66.9 && z < 83.2 && y < 11.6 && x > -9 && x < HALL.to - 1) return !(x > 13.2 && x < 15.4 && z < 80.2 && y < 10.6) && (Math.abs(x - HALL.gate) > 1.2 || me.through); return z > 61.5 && z < 67.4 && x > 15.2 && x < 27.3 && y < 9.2; },
    drawDoor(p) { const a = me.door * 1.72, c = Math.cos(a), s = Math.sin(a); gl.uniform4f(p.u.uTurn, HINGE[0], HINGE[1], c, s); gl.bindVertexArray(door); gl.disable(gl.CULL_FACE); gl.drawElements(gl.TRIANGLES, leaf.length, gl.UNSIGNED_INT, 0); gl.uniform4f(p.u.uTurn, 0, 0, 1, 0); },
    draw({ P, cam, sky, common, seen, time, wide }) {
      let g = P.hall; const near = me.door > .001 || wide; cam(g); sky(g); common(g); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, sign); gl.uniform1i(g.u.uSign, 1); gl.uniform1f(g.u.uSunny, 0); gl.bindVertexArray(v); gl.uniformMatrix3fv(g.u.uTurn, false, ONE); gl.uniform3f(g.u.uMove, 0, 0, 0);
      if (near) { gl.drawElements(gl.TRIANGLES, F.fixed, gl.UNSIGNED_SHORT, 0); gl.uniform3f(g.u.uMove, 0, 0, 10.2 * soft(me.gate)); gl.drawElements(gl.TRIANGLES, F.slide - F.fixed, gl.UNSIGNED_SHORT, F.fixed * 2); }
      if (me.book) { const { at, turn } = me.book; gl.uniform1f(g.u.uSunny, 1); gl.uniformMatrix3fv(g.u.uTurn, false, turn); gl.uniform3fv(g.u.uMove, at); gl.drawElements(gl.TRIANGLES, F.pages - F.slide, gl.UNSIGNED_SHORT, F.slide * 2); }
      if (seen([-9, -4, 42.8], 14)) { g = P.sheet; cam(g); sky(g); common(g); gl.uniform1f(g.u.uSunny, 1); gl.uniform4f(g.u.uCloth, 0, me.width, me.lag, me.sway); const w = me.who || [99, 99]; gl.uniform4f(g.u.uHer, w[0], w[1], w[1] > 42.85 ? 1 : -1, 0); gl.uniform1f(g.u.uT, time); gl.bindVertexArray(sheet); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, 72 * 15); }
      gl.bindVertexArray(null); gl.activeTexture(gl.TEXTURE0);
    },
    drawWater({ P, cam, time }) { if (me.water < .02) return; const g = P.tap; cam(g); gl.uniform3f(g.u.uFrom, -7.35, -5.15, 60.6); gl.uniform1f(g.u.uDrop, 1.15); gl.uniform1f(g.u.uT, time); gl.uniform1f(g.u.uA, me.water); gl.bindVertexArray(sheet); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); gl.bindVertexArray(null); },
  };
  return me;
}
