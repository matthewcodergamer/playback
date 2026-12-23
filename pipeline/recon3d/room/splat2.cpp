// 3D Gaussian splat trainer and renderer for the CPU (no GPU, no libraries).
//   g++ -O3 -march=native -ffast-math -fopenmp -o splat splat.cpp
//   splat train  data.bin init.bin out.bin iterations max_splats [depth_weight] [seed]
//   splat render model.bin cams.bin out.raw W H
// data.bin : int K,W,H | K x (R 9f, t 3f, f, cx, cy, test) | K*H*W*3 u8 colour | K*H*W u8 mask (0 ignore, 1 colour, 2 must be empty) | K*H*W f32 inverse depth
// model    : int N,K | N x 14f (position 3, log scale 3, quaternion wxyz 4, opacity logit, colour 3) | K x 6f (gain 3, offset 3)
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <vector>
#include <algorithm>
#include <random>
#include <omp.h>
using namespace std; typedef float F; const int P=14, TS=16, NC=5;
struct Cam{ F R[9],t[3],f,cx,cy,test; };
struct Model{ int n; vector<F> v,m1,m2; vector<F> ex,e1,e2; };   // v: n*P parameters; ex: per-frame exposure
struct S2{ int id; F x,y,a,b,c,o,rx,ry,z,col[NC],px,py,pz,sxx,sxy,syy; };  // projected splat: mean, inverse covariance a b c
static void quat(const F*q,F*R){ F n=1/sqrtf(q[0]*q[0]+q[1]*q[1]+q[2]*q[2]+q[3]*q[3]+1e-20f),w=q[0]*n,x=q[1]*n,y=q[2]*n,z=q[3]*n;
  R[0]=1-2*(y*y+z*z);R[1]=2*(x*y-w*z);R[2]=2*(x*z+w*y);R[3]=2*(x*y+w*z);R[4]=1-2*(x*x+z*z);R[5]=2*(y*z-w*x);R[6]=2*(x*z-w*y);R[7]=2*(y*z+w*x);R[8]=1-2*(x*x+y*y); }
static inline F sig(F x){ return 1/(1+expf(-x)); }
struct Tile{ vector<int> l; };
struct Raster{ int W,H,tw,th; vector<S2> s; vector<Tile> tl; vector<F> out; // out: H*W*NC (rgb, inverse depth, alpha)
  void init(int w,int h){W=w;H=h;tw=(w+TS-1)/TS;th=(h+TS-1)/TS;tl.assign(tw*th,Tile());out.assign((size_t)w*h*NC,0);}
  void project(const Model&M,const Cam&c){ vector<S2> a(M.n); vector<char> ok(M.n,0);
    #pragma omp parallel for schedule(static)
    for(int i=0;i<M.n;i++){ const F*v=&M.v[(size_t)i*P]; F X=c.R[0]*v[0]+c.R[1]*v[1]+c.R[2]*v[2]+c.t[0],Y=c.R[3]*v[0]+c.R[4]*v[1]+c.R[5]*v[2]+c.t[1],Z=c.R[6]*v[0]+c.R[7]*v[1]+c.R[8]*v[2]+c.t[2];
      if(Z<.25f)continue; F o=sig(v[10]); if(o<.004f)continue; F iz=1/Z,x=c.f*X*iz+c.cx,y=c.f*Y*iz+c.cy; if(x<-W*.4f||x>W*1.4f||y<-H*.4f||y>H*1.4f)continue;
      F Q[9]; quat(v+6,Q); F A0[3],A1[3]; for(int k=0;k<3;k++){ A0[k]=c.f*iz*(c.R[k]-X*iz*c.R[6+k]); A1[k]=c.f*iz*(c.R[3+k]-Y*iz*c.R[6+k]); }
      F xx=.09f,xy=0,yy=.09f; for(int j=0;j<3;j++){ F s=expf(v[3+j]),u=(A0[0]*Q[j]+A0[1]*Q[3+j]+A0[2]*Q[6+j])*s,w=(A1[0]*Q[j]+A1[1]*Q[3+j]+A1[2]*Q[6+j])*s; xx+=u*u;xy+=u*w;yy+=w*w; }
      F det=xx*yy-xy*xy; if(!(det>1e-9f))continue; S2&q=a[i]; q.id=i;q.x=x;q.y=y;q.a=yy/det;q.b=-xy/det;q.c=xx/det;q.o=o;q.rx=3*sqrtf(xx);q.ry=3*sqrtf(yy);q.z=Z;q.px=X;q.py=Y;q.pz=Z;q.sxx=xx;q.sxy=xy;q.syy=yy; if(x+q.rx<0||x-q.rx>W||y+q.ry<0||y-q.ry>H)continue;
      q.col[0]=v[11];q.col[1]=v[12];q.col[2]=v[13];q.col[3]=iz;q.col[4]=1; ok[i]=1; }
    vector<pair<F,int>> k; k.reserve(M.n); for(int i=0;i<M.n;i++)if(ok[i])k.push_back({a[i].z,i}); sort(k.begin(),k.end()); s.resize(k.size()); for(size_t i=0;i<k.size();i++)s[i]=a[k[i].second];
    for(auto&t:tl)t.l.clear(); for(int i=0;i<(int)s.size();i++){ S2&q=s[i]; int x0=max(0,(int)((q.x-q.rx)/TS)),x1=min(tw-1,(int)((q.x+q.rx)/TS)),y0=max(0,(int)((q.y-q.ry)/TS)),y1=min(th-1,(int)((q.y+q.ry)/TS)); for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++)tl[y*tw+x].l.push_back(i); } }
  // one tile, front to back. keep: alphas and the transmittance in front, for the way back
  int fwd(int t,F*__restrict C,F*__restrict T,vector<F>*AL,vector<F>*TR){ int bx=(t%tw)*TS,by=(t/tw)*TS; auto&l=tl[t].l; for(int i=0;i<TS*TS*NC;i++)C[i]=0; for(int i=0;i<TS*TS;i++)T[i]=1; if(AL){AL->resize(l.size()*TS*TS);TR->resize(l.size()*TS*TS);} int n=0;
    for(int li=0;li<(int)l.size();li++){ const S2&q=s[l[li]]; F*al=AL?&(*AL)[(size_t)li*TS*TS]:0,*tr=AL?&(*TR)[(size_t)li*TS*TS]:0; F tmp[TS]; int r0=max(0,(int)floorf(q.y-q.ry-by)),r1=min(TS-1,(int)ceilf(q.y+q.ry-by)); if(AL)memset(al,0,sizeof(F)*TS*TS);
      for(int r=r0;r<=r1;r++){ F dy=by+r+.5f-q.y,cy=q.c*dy*dy,b2=2*q.b*dy; 
        #pragma omp simd
        for(int x=0;x<TS;x++){ F dx=bx+x+.5f-q.x; F e=q.a*dx*dx+b2*dx+cy; tmp[x]=e<9.f?q.o*expf(-.5f*e):0.f; }
        F*t_=T+r*TS; if(AL){ F*a_=al+r*TS,*r_=tr+r*TS; for(int x=0;x<TS;x++){a_[x]=tmp[x];r_[x]=t_[x];} }
        for(int c=0;c<NC;c++){ F*o_=C+c*TS*TS+r*TS; F k=q.col[c]; 
          #pragma omp simd
          for(int x=0;x<TS;x++)o_[x]+=t_[x]*tmp[x]*k; }
        #pragma omp simd
        for(int x=0;x<TS;x++)t_[x]*=1-tmp[x]; }
      n=li+1; if((li&15)==15){ F m=0; for(int i=0;i<TS*TS;i++)m=max(m,T[i]); if(m<.002f)break; } }
    return n; }
  void render(){
    #pragma omp parallel for schedule(dynamic,8)
    for(int t=0;t<tw*th;t++){ F C[TS*TS*NC],T[TS*TS]; fwd(t,C,T,0,0); put(t,C); } }
  void put(int t,F*C){ int bx=(t%tw)*TS,by=(t/tw)*TS; for(int r=0;r<TS&&by+r<H;r++)for(int x=0;x<TS&&bx+x<W;x++){ F*o=&out[((size_t)(by+r)*W+bx+x)*NC]; for(int c=0;c<NC;c++)o[c]=C[c*TS*TS+r*TS+x]; } }
};
static void readmodel(const char*fn,Model&M,int K){ FILE*f=fopen(fn,"rb"); int h[2]; if(!f||fread(h,4,2,f)!=2){puts("no model");exit(1);} M.n=h[0]; M.v.resize((size_t)M.n*P); if(!fread(M.v.data(),4,M.v.size(),f))exit(1); M.ex.assign(6*max(K,h[1]),0); for(size_t k=0;k<M.ex.size()/6;k++)for(int c=0;c<3;c++)M.ex[k*6+c]=1; if(h[1]&&!fread(M.ex.data(),4,6*h[1],f))exit(1); fclose(f); M.m1.assign(M.v.size(),0);M.m2=M.m1;M.e1.assign(M.ex.size(),0);M.e2=M.e1; }
static void writemodel(const char*fn,Model&M,int K){ FILE*f=fopen(fn,"wb"); int h[2]={M.n,K}; fwrite(h,4,2,f); fwrite(M.v.data(),4,(size_t)M.n*P,f); fwrite(M.ex.data(),4,6*K,f); fclose(f); }
int main(int ac,char**av){
  if(ac>6&&!strcmp(av[1],"render")){ Model M; readmodel(av[2],M,0); FILE*f=fopen(av[3],"rb"); int K; if(!fread(&K,4,1,f))return 1; vector<Cam> c(K); if(!fread(c.data(),sizeof(Cam),K,f))return 1; fclose(f); Raster r; r.init(atoi(av[5]),atoi(av[6])); FILE*o=fopen(av[4],"wb"); for(auto&k:c){ r.project(M,k); r.render(); fwrite(r.out.data(),4,r.out.size(),o);} fclose(o); return 0; }
  if(ac<7||strcmp(av[1],"train")){puts("see the head of splat.cpp");return 1;}
  FILE*f=fopen(av[2],"rb"); int h[3]; if(!f||fread(h,4,3,f)!=3)return 1; int K=h[0],W=h[1],H=h[2]; vector<Cam> cam(K); size_t np=(size_t)W*H; vector<unsigned char> im(K*np*3),mk(K*np); vector<F> inv(K*np); if(!fread(cam.data(),sizeof(Cam),K,f)||!fread(im.data(),1,im.size(),f)||!fread(mk.data(),1,mk.size(),f)||!fread(inv.data(),4,inv.size(),f))return 1; fclose(f);
  Model M; readmodel(av[3],M,K); int IT=atoi(av[5]),CAP=atoi(av[6]); F WD=ac>7?atof(av[7]):.5f; mt19937 rng(ac>8?atoi(av[8]):1); F LRS=getenv("LRS")?atof(getenv("LRS")):1; vector<int> tr; for(int k=0;k<K;k++)if(cam[k].test<.5f)tr.push_back(k);
  vector<F> X0=M.ex; int NT=omp_get_max_threads(); Raster r; r.init(W,H); vector<F> ga(M.n,0); vector<int> gn(M.n,0); vector<int> ord; double t0=omp_get_wtime(),ls=0; int lc=0; vector<vector<F>> G2(NT); vector<F> dC(np*NC);
  for(int it=1;it<=IT;it++){ if(ord.empty()){ord=tr;shuffle(ord.begin(),ord.end(),rng);} int k=ord.back(); ord.pop_back(); r.project(M,cam[k]); int n=r.s.size(); const int GS=11; // gradient per projected splat: mean 2, covariance 3, opacity, colour 5
    for(auto&g:G2)g.assign((size_t)n*GS,0); const unsigned char*I=&im[k*np*3],*mm=&mk[k*np]; const F*iv=&inv[k*np]; F*E=&M.ex[k*6]; double L=0,gE[6]={0}; F nn=1.f/np;
    vector<vector<F>> AL(r.tw*r.th),TR(r.tw*r.th); vector<int> cnt(r.tw*r.th);
    #pragma omp parallel for schedule(dynamic,8)
    for(int t=0;t<r.tw*r.th;t++){ F C[TS*TS*NC],T[TS*TS]; cnt[t]=r.fwd(t,C,T,&AL[t],&TR[t]); r.put(t,C); }
    #pragma omp parallel for schedule(static) reduction(+:L,gE[:6])
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){ size_t i=(size_t)y*W+x; F*o=&r.out[i*NC],*g=&dC[i*NC]; for(int c=0;c<NC;c++)g[c]=0; int m=mm[i]; if(!m)continue; if(m==2){ g[4]+=.6f*nn; L+=.6f*o[4]*nn; continue; }
      for(int c=0;c<3;c++){ F d=o[c]*E[c]+E[3+c]-I[i*3+c]/255.f,q=1/sqrtf(d*d+1e-4f),gg=d*q*nn; L+=fabsf(d)*nn; 
        // detail: the same for the difference to the pixel on the right and below
        F ex=0; if(x+1<W&&mm[i+1]==1){ F d2=r.out[(i+1)*NC+c]*E[c]+E[3+c]-I[(i+1)*3+c]/255.f,u=d-d2; ex+=u/sqrtf(u*u+1e-4f); } if(x>0&&mm[i-1]==1){ F d2=r.out[(i-1)*NC+c]*E[c]+E[3+c]-I[(i-1)*3+c]/255.f,u=d-d2; ex+=u/sqrtf(u*u+1e-4f); }
        if(y+1<H&&mm[i+W]==1){ F d2=r.out[(i+W)*NC+c]*E[c]+E[3+c]-I[(i+W)*3+c]/255.f,u=d-d2; ex+=u/sqrtf(u*u+1e-4f); } if(y>0&&mm[i-W]==1){ F d2=r.out[(i-W)*NC+c]*E[c]+E[3+c]-I[(i-W)*3+c]/255.f,u=d-d2; ex+=u/sqrtf(u*u+1e-4f); }
        gg+=.35f*ex*nn; g[c]=gg*E[c]; gE[c]+=gg*o[c]; gE[3+c]+=gg; }
      F d=o[3]-iv[i]*o[4],q=WD*10*nn*d/sqrtf(d*d+1e-6f); g[3]+=q; g[4]-=q*iv[i]; F e=1-o[4]; g[4]-=.5f*e/sqrtf(e*e+1e-3f)*nn; }
    #pragma omp parallel
    { F*G=G2[omp_get_thread_num()].data(); 
      #pragma omp for schedule(dynamic,8)
      for(int t=0;t<r.tw*r.th;t++){ int bx=(t%r.tw)*TS,by=(t/r.tw)*TS; F B[NC][TS*TS],D[NC][TS*TS]; memset(B,0,sizeof B); memset(D,0,sizeof D); bool any=false; for(int y=0;y<TS&&by+y<H;y++)for(int x=0;x<TS&&bx+x<W;x++){ F*g=&dC[((size_t)(by+y)*W+bx+x)*NC]; for(int c=0;c<NC;c++){D[c][y*TS+x]=g[c]; if(g[c]!=0)any=true;} } if(!any)continue;
        for(int li=cnt[t]-1;li>=0;li--){ int si=r.tl[t].l[li]; const S2&q=r.s[si]; F*g=G+(size_t)si*GS; const F*al=&AL[t][(size_t)li*TS*TS],*tr_=&TR[t][(size_t)li*TS*TS]; int r0=max(0,(int)floorf(q.y-q.ry-by)),r1=min(TS-1,(int)ceilf(q.y+q.ry-by));
          for(int y=r0;y<=r1;y++){ const F*a=al+y*TS,*T=tr_+y*TS; F dy=by+y+.5f-q.y; F s0=0,s1=0,s2=0,s3=0,s4=0,s5=0,cc[NC]={0}; F ga_[TS]; 
            #pragma omp simd
            for(int x=0;x<TS;x++){ F v=0; int i=y*TS+x; for(int c=0;c<NC;c++)v+=D[c][i]*(q.col[c]-B[c][i]); ga_[x]=v*T[x]; }
            for(int c=0;c<NC;c++){ F s=0; F*d=D[c]+y*TS,*b=B[c]+y*TS; F kc=q.col[c];
              #pragma omp simd reduction(+:s)
              for(int x=0;x<TS;x++){ s+=d[x]*T[x]*a[x]; b[x]=a[x]*kc+(1-a[x])*b[x]; } cc[c]=s; }
            #pragma omp simd reduction(+:s0,s1,s2,s3,s4,s5)
            for(int x=0;x<TS;x++){ F dx=bx+x+.5f-q.x,u=q.a*dx+q.b*dy,w=q.b*dx+q.c*dy,v=ga_[x]*a[x]; s0+=v*u;s1+=v*w;s2+=v*u*u;s3+=v*u*w;s4+=v*w*w;s5+=v; }
            g[0]+=s0;g[1]+=s1;g[2]+=.5f*s2;g[3]+=.5f*s3;g[4]+=.5f*s4;g[5]+=s5;for(int c=0;c<NC;c++)g[6+c]+=cc[c]; } } } }
    // back to the 3D parameters, then one Adam step
    F fr=(F)it/IT,lp=LRS*.0024f*powf(.02f,fr),b1=.9f,b2=.999f; const Cam&c=cam[k]; F lr[13]={lp,lp,lp,.005f,.005f,.005f,.002f,.002f,.002f,0,.04f,.0025f,.0025f}; 
    #pragma omp parallel for schedule(static)
    for(int si=0;si<n;si++){ F g[GS]; for(int j=0;j<GS;j++){g[j]=0;for(int q=0;q<NT;q++)g[j]+=G2[q][(size_t)si*GS+j];} const S2&q=r.s[si]; int i=q.id; F*v=&M.v[(size_t)i*P],iz=1/q.pz; F A0[3],A1[3]; for(int j=0;j<3;j++){A0[j]=c.f*iz*(c.R[j]-q.px*iz*c.R[6+j]);A1[j]=c.f*iz*(c.R[3+j]-q.py*iz*c.R[6+j]);}
      ga[i]+=sqrtf(g[0]*g[0]+g[1]*g[1])*np; gn[i]++; F d[P]; for(int j=0;j<3;j++)d[j]=g[0]*A0[j]+g[1]*A1[j]-g[6+3]*iz*iz*c.R[6+j];
      F Q[9],Gm[9],Hh[9]; quat(v+6,Q); for(int a=0;a<3;a++)for(int b=0;b<3;b++)Gm[a*3+b]=g[2]*A0[a]*A0[b]+g[3]*(A0[a]*A1[b]+A1[a]*A0[b])+g[4]*A1[a]*A1[b];
      for(int a=0;a<3;a++)for(int b=0;b<3;b++){ F s=0; for(int p=0;p<3;p++)for(int u=0;u<3;u++)s+=Q[p*3+a]*Gm[p*3+u]*Q[u*3+b]; Hh[a*3+b]=s; }
      F S[3]; for(int j=0;j<3;j++){S[j]=expf(2*v[3+j]);d[3+j]=2*S[j]*Hh[j*3+j];} 
      auto Kk=[&](int a,int b){return (S[a]-S[b])*Hh[a*3+b];}; d[6]=Kk(1,2)-Kk(2,1); d[7]=Kk(2,0)-Kk(0,2); d[8]=Kk(0,1)-Kk(1,0); F o=q.o; d[9]=0; d[10]=g[5]*(1-o); d[11]=g[6];d[12]=g[7];d[13]=g[8];
      F*m1=&M.m1[(size_t)i*P],*m2=&M.m2[(size_t)i*P],st[P]; for(int j=0;j<P;j++){ F gg=d[j]*1e3f; m1[j]=b1*m1[j]+(1-b1)*gg; m2[j]=b2*m2[j]+(1-b2)*gg*gg; st[j]=m1[j]/(sqrtf(m2[j])+1e-9f)*(j<12?lr[j]:.0025f)*.33f*(it<20?.3f:1); }  // .33: Adam without bias correction starts about three times too fast
      for(int j=0;j<6;j++)v[j]-=st[j]; F w[3]={-st[6]*.5f,-st[7]*.5f,-st[8]*.5f},a=v[6],b=v[7],cc=v[8],dd=v[9]; v[6]=a-b*w[0]-cc*w[1]-dd*w[2];v[7]=b+a*w[0]+cc*w[2]-dd*w[1];v[8]=cc+a*w[1]-b*w[2]+dd*w[0];v[9]=dd+a*w[2]+b*w[1]-cc*w[0]; F nq=1/sqrtf(v[6]*v[6]+v[7]*v[7]+v[8]*v[8]+v[9]*v[9]); for(int j=6;j<10;j++)v[j]*=nq;
      for(int j=10;j<14;j++)v[j]-=st[j]; if(v[10]>7)v[10]=7; F hi=max(v[3],max(v[4],v[5])),lo=min(v[3],min(v[4],v[5])),mid=v[3]+v[4]+v[5]-hi-lo,cap=min(-.36f,mid+1.6f); for(int j=3;j<6;j++){if(v[j]>cap)v[j]=cap;if(v[j]<-6.2f)v[j]=-6.2f;} }
    for(int j=0;j<6;j++){ int e=k*6+j; F gg=gE[j]; gg+=.004f*(M.ex[e]-X0[e]); M.e1[e]=.9f*M.e1[e]+.1f*gg; M.e2[e]=.99f*M.e2[e]+.01f*gg*gg; M.ex[e]-=.004f*(1-fr*.9f)*M.e1[e]/(sqrtf(M.e2[e])+1e-9f); }
    ls+=L; lc++;
    if(it%250==0){ printf("%d  loss %.4f  splats %d  %.0fs\n",it,ls/lc,M.n,omp_get_wtime()-t0); fflush(stdout); ls=0;lc=0; }
    if(it%200==0&&it>=300&&it<IT*.65){ // take away what nobody sees, split where the picture still pulls hardest
      vector<pair<F,int>> gr; vector<char> dead(M.n,0); for(int i=0;i<M.n;i++){ if(sig(M.v[(size_t)i*P+10])<.02f)dead[i]=1; else if(gn[i])gr.push_back({ga[i]/gn[i],i}); } sort(gr.rbegin(),gr.rend()); int alive=0; for(char d:dead)alive+=!d; int add=min((int)(gr.size()*.05),max(0,CAP-alive)); Model N; N.ex=M.ex;N.e1=M.e1;N.e2=M.e2; normal_distribution<F> nd; 
      vector<char> sp(M.n,0); for(int i=0;i<add;i++)sp[gr[i].second]=1; auto push=[&](const F*v,const F*a,const F*b){N.v.insert(N.v.end(),v,v+P);if(a){N.m1.insert(N.m1.end(),a,a+P);N.m2.insert(N.m2.end(),b,b+P);}else{N.m1.insert(N.m1.end(),P,0.f);N.m2.insert(N.m2.end(),P,0.f);}};
      for(int i=0;i<M.n;i++){ if(dead[i])continue; F*v=&M.v[(size_t)i*P],*a=&M.m1[(size_t)i*P],*b=&M.m2[(size_t)i*P]; if(!sp[i]){push(v,a,b);continue;} F Q[9]; quat(v+6,Q); int j=v[3]>v[4]?(v[3]>v[5]?0:2):(v[4]>v[5]?1:2); F s=expf(v[3+j])*.55f; for(int q=-1;q<=1;q+=2){ F u[P]; memcpy(u,v,sizeof u); for(int p=0;p<3;p++)u[p]+=q*s*Q[p*3+j]; u[3+j]-=.6f; u[3+(j+1)%3]-=.1f;u[3+(j+2)%3]-=.1f; push(u,0,0);} }
      N.n=N.v.size()/P; M=N; ga.assign(M.n,0); gn.assign(M.n,0); } }
  writemodel(av[4],M,K);
  // the frames that were kept out of the training: only their brightness is fitted, then compared
  double S=0;int c=0; for(int k=0;k<K;k++)if(cam[k].test>.5f){ r.project(M,cam[k]); r.render(); double se=0; long nq=0; for(int ch=0;ch<3;ch++){ double sx=0,sy=0,xx=0,xy=0,q=0; for(size_t i=0;i<np;i++)if(mk[k*np+i]==1){ double a=r.out[i*NC+ch],b=im[(k*np+i)*3+ch]/255.; sx+=a;sy+=b;xx+=a*a;xy+=a*b;q++; } double g=(q*xy-sx*sy)/(q*xx-sx*sx+1e-9),o=(sy-g*sx)/q; M.ex[k*6+ch]=g;M.ex[k*6+3+ch]=o; for(size_t i=0;i<np;i++)if(mk[k*np+i]==1){ double d=r.out[i*NC+ch]*g+o-im[(k*np+i)*3+ch]/255.; se+=d*d;nq++; } } double ps=-10*log10(se/nq); printf("kept-out frame %d: %.2f dB\n",k,ps); S+=ps;c++; } if(c)printf("kept-out frames, mean %.2f dB\n",S/c);
  writemodel(av[4],M,K); }
