// tex4.c: lays triangles out on sheets and pulls their colours from recorded pictures.  gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC -o tex4.so tex4.c -lm
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
typedef float F; typedef unsigned char U8;
#define MIN(a,b) ((a)<(b)?(a):(b))
#define MAX(a,b) ((a)>(b)?(a):(b))
// which triangle covers each texel (with a gutter around it): tri[N*N] (-1 none), b1,b2 barycentric. uv in texels, y down
void raster(int T,const F*uv,const int*sheet,int S,int W,int H,F gut,int*tri,F*b1,F*b2,U8*in){
  for(long i=0;i<(long)W*H;i++){tri[i]=-1;in[i]=0;}
  for(int t=0;t<T;t++){ if(sheet[t]!=S)continue; const F*q=uv+t*6; F x0=q[0],y0=q[1],x1=q[2],y1=q[3],x2=q[4],y2=q[5]; F A=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0); if(fabsf(A)<1e-6f)continue;
    int xa=MAX(0,floorf(MIN(x0,MIN(x1,x2))-gut)),xb=MIN(W-1,ceilf(MAX(x0,MAX(x1,x2))+gut)),ya=MAX(0,floorf(MIN(y0,MIN(y1,y2))-gut)),yb=MIN(H-1,ceilf(MAX(y0,MAX(y1,y2))+gut)); F L=MAX(hypotf(x1-x0,y1-y0),MAX(hypotf(x2-x0,y2-y0),hypotf(x2-x1,y2-y1))),lim=-gut*L/fabsf(A);
    for(int j=ya;j<=yb;j++)for(int i=xa;i<=xb;i++){ F px=i+.5f,py=j+.5f,b=((px-x0)*(y2-y0)-(x2-x0)*(py-y0))/A,g=((x1-x0)*(py-y0)-(px-x0)*(y1-y0))/A,e=1-b-g; int o=b>=-1e-4f&&g>=-1e-4f&&e>=-1e-4f; if(!o&&(b<lim||g<lim||e<lim))continue; long id=(long)j*W+i; if(tri[id]>=0&&(!o||in[id]))continue; tri[id]=t;b1[id]=b;b2[id]=g;in[id]=o; } } }
// 1/z buffer; id buffer optional
void depth(int T,const F*pos,const F*cam,int W,int H,F*zb,int*ib){ // cam: R9 t3 f cx cy, in pixels of W x H
  for(long i=0;i<(long)W*H;i++){zb[i]=0;if(ib)ib[i]=-1;}
  #pragma omp parallel for schedule(static,1)
  for(int band=0;band<4;band++){ int b0=band*H/4,b1=(band+1)*H/4-1; for(int t=0;t<T;t++){ F q[3][3]; int bad=0; for(int i=0;i<3;i++){const F*p=pos+t*9+i*3; for(int r=0;r<3;r++)q[i][r]=cam[r*3]*p[0]+cam[r*3+1]*p[1]+cam[r*3+2]*p[2]+cam[9+r]; if(q[i][2]<.3f)bad++;} if(bad==3)continue;
    F P[4][3]; int n=0; for(int i=0;i<3;i++){F*A=q[i],*B=q[(i+1)%3]; if(A[2]>=.3f){memcpy(P[n],A,12);n++;} if((A[2]>=.3f)!=(B[2]>=.3f)){F s=(.3f-A[2])/(B[2]-A[2]);for(int r=0;r<3;r++)P[n][r]=A[r]+s*(B[r]-A[r]);n++;}}
    for(int m=1;m+1<n;m++){ F*I[3]={P[0],P[m],P[m+1]}; F x[3],y[3],w[3]; for(int i=0;i<3;i++){w[i]=1/I[i][2];x[i]=I[i][0]*w[i]*cam[12]+cam[13];y[i]=I[i][1]*w[i]*cam[12]+cam[14];}
      F A=(x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0]); if(fabsf(A)<1e-6f)continue; int xa=MAX(0,floorf(MIN(x[0],MIN(x[1],x[2])))),xb=MIN(W-1,ceilf(MAX(x[0],MAX(x[1],x[2])))),ya=MAX(b0,floorf(MIN(y[0],MIN(y[1],y[2])))),yb=MIN(b1,ceilf(MAX(y[0],MAX(y[1],y[2]))));
      for(int j=ya;j<=yb;j++)for(int i=xa;i<=xb;i++){ F px=i+.5f,py=j+.5f,b=((px-x[0])*(y[2]-y[0])-(x[2]-x[0])*(py-y[0]))/A,g=((x[1]-x[0])*(py-y[0])-(px-x[0])*(y[1]-y[0]))/A,e=1-b-g; if(b<-1e-3f||g<-1e-3f||e<-1e-3f)continue; F d=e*w[0]+b*w[1]+g*w[2]; long o=(long)j*W+i; if(d>zb[o]){zb[o]=d;if(ib)ib[o]=t;} } } } } }
static inline F smooth(F a,F b,F x){x=(x-a)/(b-a);x=x<0?0:x>1?1:x;return x*x*(3-2*x);}
// weight of one picture for every texel, and its colour. P,N: M x 3; sz: room units per texel. ok: 960x540 use mask. img W H rgb u8 pyramid built here
// out: w (0 = not seen), c u8x3
void look(long M,const F*P,const F*N,const F*sz,const F*cam,int W,int H,const U8*img,const U8*ok,const F*zb,int zw,int zh,const F*gain,const F*off,int step,F*w,U8*c){
  const U8*py[4]; U8*own[4]={0}; int pw[4]={W},ph[4]={H}; py[0]=img; for(int l=1;l<4;l++){pw[l]=pw[l-1]/2;ph[l]=ph[l-1]/2; own[l]=malloc((size_t)pw[l]*ph[l]*3); const U8*s=py[l-1]; U8*d=own[l]; int sw=pw[l-1],dw=pw[l];
    #pragma omp parallel for
    for(int y=0;y<ph[l];y++)for(int x=0;x<dw;x++)for(int r=0;r<3;r++)d[((size_t)y*dw+x)*3+r]=(s[((size_t)2*y*sw+2*x)*3+r]+s[((size_t)2*y*sw+2*x+1)*3+r]+s[((size_t)(2*y+1)*sw+2*x)*3+r]+s[((size_t)(2*y+1)*sw+2*x+1)*3+r]+2)/4; py[l]=d; }
  F f=cam[12],cx=cam[13],cy=cam[14],sf=(F)zw/W; static const int dx[12]={2,-2,0,0,5,-5,0,0,4,-4,4,-4},dy[12]={0,0,2,-2,0,0,5,-5,4,-4,-4,4};
  #pragma omp parallel for schedule(dynamic,20000)
  for(long m=0;m<M;m+=step){ w[m]=0; const F*p=P+m*3,*n=N+m*3; F q[3]; for(int r=0;r<3;r++)q[r]=cam[r*3]*p[0]+cam[r*3+1]*p[1]+cam[r*3+2]*p[2]+cam[9+r]; if(q[2]<.8f)continue; F iz=1/q[2],u=q[0]*iz*f+cx,v=q[1]*iz*f+cy; if(u<4||v<4||u>W-5||v>H-5)continue; F nv=0,dl=sqrtf(q[0]*q[0]+q[1]*q[1]+q[2]*q[2]); for(int r=0;r<3;r++)nv-=(cam[r*3]*n[0]+cam[r*3+1]*n[1]+cam[r*3+2]*n[2])*q[r]; nv=fabsf(nv/dl); if(nv<.12f)continue; int mk=ok[(int)(v*540/H)*960+(int)(u*960/W)]; if(!mk)continue;
    int zu=u*sf,zv=v*sf; F tol=1.010f+.10f*iz; if(zb[(long)zv*zw+zu]*q[2]>tol)continue; int edge=0; for(int d=0;d<12;d++){int xx=MIN(MAX(zu+dx[d],0),zw-1),yy=MIN(MAX(zv+dy[d],0),zh-1); if(zb[(long)yy*zw+xx]*q[2]>1.02f+.12f*iz)edge=1;}
    F ppt=f*iz*sz[m]*sqrtf(nv); int L=ppt>5.6f?3:ppt>2.8f?2:ppt>1.4f?1:0; int lw=pw[L]; F k=1.f/(1<<L),fu=u*k-.5f,fv=v*k-.5f; int iu=floorf(fu),iv=floorf(fv); if(iu<0||iv<0||iu>=lw-1||iv>=ph[L]-1)continue; fu-=iu;fv-=iv; const U8*I=py[L]+((size_t)iv*lw+iu)*3; F q0=(u-cx)/cx,q1=(v-cy)/cy,r2=q0*q0*.76f+q1*q1*.24f,vg=expf(-.061f*r2+.439f*r2*r2);
    for(int r=0;r<3;r++){F cc=(1-fv)*((1-fu)*I[r]+fu*I[3+r])+fv*((1-fu)*I[lw*3+r]+fu*I[lw*3+3+r]); cc=(cc/255-off[r])/gain[r]*vg*170+.5f; c[m*3+r]=cc<0?0:cc>255?255:cc;}
    F ed=MIN(MIN(u,v),MIN(W-u,H-v))/(W*.03f),res=MIN(ppt,1.5f); w[m]=sqrtf(nv)*res*res*MIN(1.f,ed)*(mk/255.f)*(edge?.02f:1.f); }
  for(int l=1;l<4;l++)free(own[l]); }
