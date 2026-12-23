// Pulls textures out of the solved frames onto a modelled mesh.   g++ -O3 -march=native -ffast-math -fopenmp -o atlas atlas.cpp
//   atlas mesh.bin frames.bin size out.raw
// mesh.bin  : int T | T x 3 x (pos 3f, normal 3f, uv 2f) | T x int part
// frames.bin: int K,W,H | K x (R 9f, t 3f, f, cx, cy, sharpness, gain 3f, offset 3f) | K*H*W*3 u8 | K*(H*W) u8 usable | K*(H*W) f32 inverse depth
// out.raw   : size*size x 9f : colour 3 (light evened out over the frames), confidence, position 3, part, facing (packed normal follows as 3f)
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <algorithm>
#include <omp.h>
using namespace std; typedef float F; struct V{F p[3],n[3],u[2];}; struct Cam{F R[9],t[3],f,cx,cy,sh,g[3],o[3];};
template<class T> static void rd(FILE*f,T*p,size_t n){ if(fread(p,sizeof(T),n,f)!=n){puts("short file");exit(1);} }
int main(int c,char**a){ vector<char> FREE(4096,0); for(int i=5;i<c;i++)FREE[atoi(a[i])]=1;   // further arguments: parts whose place is known better than the depth
  FILE*f=fopen(a[1],"rb"); int T; rd(f,&T,1); vector<V> v(T*3); rd(f,v.data(),T*3); vector<int> part(T); rd(f,part.data(),T); fclose(f); f=fopen(a[2],"rb"); int h[3]; rd(f,h,3); int K=h[0],W=h[1],H=h[2],N=atoi(a[3]); size_t np=(size_t)W*H; vector<Cam> cam(K); rd(f,cam.data(),K); vector<unsigned char> im(K*np*3),ok(K*np); vector<F> inv(K*np); rd(f,im.data(),im.size()); rd(f,ok.data(),ok.size()); rd(f,inv.data(),inv.size()); fclose(f);
  // depth of the model in every frame
  vector<F> zb(K*np,0);
  #pragma omp parallel for schedule(dynamic)
  for(int k=0;k<K;k++){ Cam&C=cam[k]; F*z=&zb[k*np]; for(int t=0;t<T;t++){ F q[3][3]; bool bad=false; for(int i=0;i<3;i++){ F*p=v[t*3+i].p; for(int r=0;r<3;r++)q[i][r]=C.R[r*3]*p[0]+C.R[r*3+1]*p[1]+C.R[r*3+2]*p[2]+C.t[r]; if(q[i][2]<.3f)bad=true; } if(bad)continue; F x[3],y[3],w[3]; for(int i=0;i<3;i++){w[i]=1/q[i][2];x[i]=q[i][0]*w[i]*C.f+C.cx;y[i]=q[i][1]*w[i]*C.f+C.cy;}
      F A=(x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0]); if(fabsf(A)<1e-6f)continue; int x0=max(0.f,floorf(min({x[0],x[1],x[2]}))),x1=min(W-1.f,ceilf(max({x[0],x[1],x[2]}))),y0=max(0.f,floorf(min({y[0],y[1],y[2]}))),y1=min(H-1.f,ceilf(max({y[0],y[1],y[2]})));
      for(int j=y0;j<=y1;j++)for(int i=x0;i<=x1;i++){ F px=i+.5f,py=j+.5f,b=((px-x[0])*(y[2]-y[0])-(x[2]-x[0])*(py-y[0]))/A,g=((x[1]-x[0])*(py-y[0])-(px-x[0])*(y[1]-y[0]))/A,e=1-b-g; if(b<-1e-3f||g<-1e-3f||e<-1e-3f)continue; F d=e*w[0]+b*w[1]+g*w[2]; F&o=z[(size_t)j*W+i]; if(d>o)o=d; } } }
  size_t NN=(size_t)N*N; vector<F> out(NN*12,0); 
  #pragma omp parallel for schedule(dynamic,64)
  for(int t=0;t<T;t++){ V*q=&v[t*3]; F x[3],y[3]; for(int i=0;i<3;i++){x[i]=q[i].u[0]*N;y[i]=(1-q[i].u[1])*N;} F A=(x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0]); if(fabsf(A)<1e-7f)continue; int x0=max(0.f,floorf(min({x[0],x[1],x[2]})-1)),x1=min(N-1.f,ceilf(max({x[0],x[1],x[2]})+1)),y0=max(0.f,floorf(min({y[0],y[1],y[2]})-1)),y1=min(N-1.f,ceilf(max({y[0],y[1],y[2]})+1)); F lim=-.6f*max({hypotf(x[1]-x[0],y[1]-y[0]),hypotf(x[2]-x[0],y[2]-y[0]),hypotf(x[2]-x[1],y[2]-y[1])})/fabsf(A);
    for(int j=y0;j<=y1;j++)for(int i=x0;i<=x1;i++){ F px=i+.5f,py=j+.5f,b=((px-x[0])*(y[2]-y[0])-(x[2]-x[0])*(py-y[0]))/A,g=((x[1]-x[0])*(py-y[0])-(px-x[0])*(y[1]-y[0]))/A,e=1-b-g; bool in=b>=0&&g>=0&&e>=0; if(!in&&(b<lim||g<lim||e<lim))continue; F*o=&out[((size_t)j*N+i)*12]; if(o[7]!=0&&!in)continue; F P[3],n[3],l=0; for(int r=0;r<3;r++){P[r]=e*q[0].p[r]+b*q[1].p[r]+g*q[2].p[r];n[r]=e*q[0].n[r]+b*q[1].n[r]+g*q[2].n[r];l+=n[r]*n[r];} l=1/sqrtf(l+1e-12f); for(int r=0;r<3;r++)n[r]*=l;
      struct S{F w,c[3];}; S s[160]; int m=0; for(int k=0;k<K&&m<160;k++){ Cam&C=cam[k]; F X[3]; for(int r=0;r<3;r++)X[r]=C.R[r*3]*P[0]+C.R[r*3+1]*P[1]+C.R[r*3+2]*P[2]+C.t[r]; if(X[2]<.5f)continue; F iz=1/X[2],u=X[0]*iz*C.f+C.cx-.5f,w=X[1]*iz*C.f+C.cy-.5f; if(u<4||w<4||u>W-6||w>H-6)continue; F nv=0,dl=sqrtf(X[0]*X[0]+X[1]*X[1]+X[2]*X[2]); for(int r=0;r<3;r++)nv-=(C.R[r*3]*n[0]+C.R[r*3+1]*n[1]+C.R[r*3+2]*n[2])*X[r]; nv/=dl; if(nv<.09f)continue; int ui=u+.5f,wi=w+.5f; size_t id=k*np+(size_t)wi*W+ui; if(!ok[id])continue; F zm=zb[id]; if(zm*X[2]>1.02f+.25f*iz)continue; F md=inv[id]*X[2]; if(!FREE[part[t]]&&(md>1.16f||md<.84f))continue;
        F q0=(u-C.cx)/C.cx,q1=(w-C.cy)/C.cy,r2=q0*q0*.76f+q1*q1*.24f,vg=expf(-.061f*r2+.439f*r2*r2); F fu=u-floorf(u),fw=w-floorf(w); const unsigned char*I=&im[(k*np+(size_t)w*W+(size_t)u)*3]; S&z=s[m++]; for(int r=0;r<3;r++){F cc=(1-fw)*((1-fu)*I[r]+fu*I[3+r])+fw*((1-fu)*I[W*3+r]+fu*I[W*3+3+r]); z.c[r]=(cc/255-C.o[r])/C.g[r]*vg;} F ed=min({u,w,W-u,H-w})/60; z.w=nv*nv*iz*iz*C.f*C.f*C.sh*min(1.f,ed)*(ok[id]/255.f)*(ok[id]/255.f)*(1-min(.9f,fabsf(md-1)*5)); }
      for(int r=0;r<3;r++){o[4+r]=P[r];o[9+r]=n[r];} o[7]=part[t]+1; o[8]=in; if(!m)continue; sort(s,s+m,[](const S&p,const S&q){return p.w>q.w;}); int u=min(m,15); // the best seven, without the ones that disagree with their middle
      F md[3]; for(int r=0;r<3;r++){F tt[15];for(int z=0;z<u;z++)tt[z]=s[z].c[r];nth_element(tt,tt+u/2,tt+u);md[r]=tt[u/2];} F sw=0,sc[3]={0}; for(int z=0;z<u;z++){F d=0;for(int r=0;r<3;r++)d+=fabsf(s[z].c[r]-md[r]);F w=powf(s[z].w,1.5f)*expf(-d*10);sw+=w;for(int r=0;r<3;r++)sc[r]+=w*s[z].c[r];} if(sw>0){for(int r=0;r<3;r++)o[r]=sc[r]/sw;o[3]=min(1.f,m/3.f)*min(1.f,sqrtf(s[0].w)/12);} } }
  f=fopen(a[4],"wb"); fwrite(out.data(),4,out.size(),f); fclose(f); }
