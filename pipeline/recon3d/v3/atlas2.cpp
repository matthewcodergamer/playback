// Pulls textures out of many pictures of different sizes onto a modelled mesh, one picture at a time.   g++ -O3 -march=native -ffast-math -fopenmp -o atlas2 atlas2.cpp
//   feeder | atlas2 mesh.bin size out.raw
// each picture on stdin: int W,H | R 9f t 3f f cx cy sharp gain3 offset3 | 960x540 u8 usable (0..255) | W*H*3 u8
// out.raw: size*size x 12f : colour 3, confidence, position 3, part+1, inside, normal 3
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <cmath>
#include <vector>
#include <algorithm>
#include <omp.h>
using namespace std; typedef float F; struct V{F p[3],n[3],u[2];}; struct Cam{F R[9],t[3],f,cx,cy,sh,g[3],o[3];}; struct S{F w; unsigned char c[3],k;};
template<class T> static bool rd(FILE*f,T*p,size_t n){ return fread(p,sizeof(T),n,f)==n; }
int main(int c,char**a){ FILE*f=fopen(a[1],"rb"); int T; rd(f,&T,1); vector<V> v(T*3); rd(f,v.data(),T*3); vector<int> part(T); rd(f,part.data(),T); fclose(f); int FLO=-1,END=-1; vector<char> TWO(8192,0),NOR(8192,0); for(int i=4;i<c;i++){int q=atoi(a[i]+1); if(a[i][0]=='f'){FLO=q;continue;} if(a[i][0]=='e'){END=q;continue;}(a[i][0]=='t'?TWO:NOR)[q]=1;} int N=atoi(a[2]); size_t NN=(size_t)N*N; const int Q=10;
  struct X{F P[3],n[3],s;int id,pt;bool in;}; vector<X> tx; vector<int> at(NN,-1);
  for(int t=0;t<T;t++){ V*q=&v[t*3]; F x[3],y[3]; for(int i=0;i<3;i++){x[i]=q[i].u[0]*N;y[i]=(1-q[i].u[1])*N;} F A=(x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0]); if(fabsf(A)<1e-7f)continue; F e1[3],e2[3],cr[3]; for(int r=0;r<3;r++){e1[r]=q[1].p[r]-q[0].p[r];e2[r]=q[2].p[r]-q[0].p[r];} cr[0]=e1[1]*e2[2]-e1[2]*e2[1];cr[1]=e1[2]*e2[0]-e1[0]*e2[2];cr[2]=e1[0]*e2[1]-e1[1]*e2[0]; F sz=sqrtf(sqrtf(cr[0]*cr[0]+cr[1]*cr[1]+cr[2]*cr[2])/fabsf(A));
    int x0=max(0.f,floorf(min({x[0],x[1],x[2]})-1)),x1=min(N-1.f,ceilf(max({x[0],x[1],x[2]})+1)),y0=max(0.f,floorf(min({y[0],y[1],y[2]})-1)),y1=min(N-1.f,ceilf(max({y[0],y[1],y[2]})+1)); F lim=-.6f*max({hypotf(x[1]-x[0],y[1]-y[0]),hypotf(x[2]-x[0],y[2]-y[0]),hypotf(x[2]-x[1],y[2]-y[1])})/fabsf(A);
    for(int j=y0;j<=y1;j++)for(int i=x0;i<=x1;i++){ F px=i+.5f,py=j+.5f,b=((px-x[0])*(y[2]-y[0])-(x[2]-x[0])*(py-y[0]))/A,g=((x[1]-x[0])*(py-y[0])-(px-x[0])*(y[1]-y[0]))/A,e=1-b-g; bool in=b>=0&&g>=0&&e>=0; if(!in&&(b<lim||g<lim||e<lim))continue; size_t id=(size_t)j*N+i; if(at[id]>=0&&(!in||tx[at[id]].in))continue; X o; F l=0; F cl=1/sqrtf(cr[0]*cr[0]+cr[1]*cr[1]+cr[2]*cr[2]+1e-12f); for(int r=0;r<3;r++){o.P[r]=e*q[0].p[r]+b*q[1].p[r]+g*q[2].p[r];o.n[r]=cr[r]*cl;l+=o.n[r]*o.n[r];} l=1/sqrtf(l+1e-12f); for(int r=0;r<3;r++)o.n[r]*=l; o.id=id;o.pt=part[t];o.in=in;o.s=sz; if(at[id]>=0)tx[at[id]]=o; else{at[id]=tx.size();tx.push_back(o);} } }
  size_t M=tx.size(); vector<S> sm(M*Q); memset(sm.data(),0,sm.size()*sizeof(S)); fprintf(stderr,"texels %zu\n",M); const int ZW=1920,ZH=1080; vector<F> zb((size_t)ZW*ZH); int wh[2],K=0;
  while(rd(stdin,wh,2)){ Cam C; rd(stdin,&C,1); vector<unsigned char> ok(960*540),im((size_t)wh[0]*wh[1]*3); rd(stdin,ok.data(),ok.size()); rd(stdin,im.data(),im.size()); int W=wh[0],H=wh[1]; K++; bool win=C.sh<0; C.sh=fabsf(C.sh);
    vector<vector<unsigned char>> py; vector<int> pw{W},ph{H}; py.push_back(move(im)); for(int l=1;l<4;l++){ int w=pw[l-1]/2,h=ph[l-1]/2; vector<unsigned char> d((size_t)w*h*3); auto&s=py[l-1]; int sw=pw[l-1];
      #pragma omp parallel for
      for(int y=0;y<h;y++)for(int x=0;x<w;x++)for(int r=0;r<3;r++)d[((size_t)y*w+x)*3+r]=(s[((size_t)2*y*sw+2*x)*3+r]+s[((size_t)2*y*sw+2*x+1)*3+r]+s[((size_t)(2*y+1)*sw+2*x)*3+r]+s[((size_t)(2*y+1)*sw+2*x+1)*3+r]+2)/4; py.push_back(move(d)); pw.push_back(w);ph.push_back(h);}
    F sf=(F)ZW/W; fill(zb.begin(),zb.end(),0.f);
    #pragma omp parallel for schedule(static,1)
    for(int band=0;band<2;band++){ int b0=band*ZH/2,b1=(band+1)*ZH/2-1; for(int t=0;t<T;t++){ F q[3][3]; int bad=0; for(int i=0;i<3;i++){ F*p=v[t*3+i].p; for(int r=0;r<3;r++)q[i][r]=C.R[r*3]*p[0]+C.R[r*3+1]*p[1]+C.R[r*3+2]*p[2]+C.t[r]; if(q[i][2]<.3f)bad++; } if(bad==3)continue;
      F Pp[4][3]; int n=0; for(int i=0;i<3;i++){F*A=q[i],*B=q[(i+1)%3]; if(A[2]>=.3f){for(int r=0;r<3;r++)Pp[n][r]=A[r];n++;} if((A[2]>=.3f)!=(B[2]>=.3f)){F s=(.3f-A[2])/(B[2]-A[2]);for(int r=0;r<3;r++)Pp[n][r]=A[r]+s*(B[r]-A[r]);n++;}}
      for(int m=1;m+1<n;m++){ F*I[3]={Pp[0],Pp[m],Pp[m+1]}; F x[3],y[3],w[3]; for(int i=0;i<3;i++){w[i]=1/I[i][2];x[i]=(I[i][0]*w[i]*C.f+C.cx)*sf;y[i]=(I[i][1]*w[i]*C.f+C.cy)*sf;}
      F A=(x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0]); if(fabsf(A)<1e-6f)continue; int x0=max(0.f,floorf(min({x[0],x[1],x[2]}))),x1=min(ZW-1.f,ceilf(max({x[0],x[1],x[2]}))),y0=max((F)b0,floorf(min({y[0],y[1],y[2]}))),y1=min((F)b1,ceilf(max({y[0],y[1],y[2]})));
      for(int j=y0;j<=y1;j++)for(int i=x0;i<=x1;i++){ F px=i+.5f,py_=j+.5f,b=((px-x[0])*(y[2]-y[0])-(x[2]-x[0])*(py_-y[0]))/A,g=((x[1]-x[0])*(py_-y[0])-(px-x[0])*(y[1]-y[0]))/A,e=1-b-g; if(b<-1e-3f||g<-1e-3f||e<-1e-3f)continue; F d=e*w[0]+b*w[1]+g*w[2]; F&o=zb[(size_t)j*ZW+i]; if(d>o)o=d; } } } }
    #pragma omp parallel for schedule(dynamic,20000)
    for(size_t m=0;m<M;m++){ X&o=tx[m]; F q[3]; for(int r=0;r<3;r++)q[r]=C.R[r*3]*o.P[0]+C.R[r*3+1]*o.P[1]+C.R[r*3+2]*o.P[2]+C.t[r]; if(q[2]<.8f)continue; F iz=1/q[2],u=q[0]*iz*C.f+C.cx,w=q[1]*iz*C.f+C.cy; if(u<4||w<4||u>W-5||w>H-5)continue; F nv=0,dl=sqrtf(q[0]*q[0]+q[1]*q[1]+q[2]*q[2]); for(int r=0;r<3;r++)nv-=(C.R[r*3]*o.n[0]+C.R[r*3+1]*o.n[1]+C.R[r*3+2]*o.n[2])*q[r]; nv/=dl; nv=fabsf(nv); if(nv<.1f)continue; int mk=ok[(int)(w*540/H)*960+(int)(u*960/W)]; if(!mk)continue;
      int zu=u*sf,zw=w*sf; F zm=zb[(size_t)zw*ZW+zu]; if(zm*q[2]>1.012f+.12f*iz)continue; bool edge=false; for(int d=0;d<12&&!edge;d++){static const int dx[12]={3,-3,0,0,8,-8,0,0,6,-6,6,-6},dy[12]={0,0,3,-3,0,0,8,-8,6,-6,-6,6}; int xx=min(max(zu+dx[d],0),ZW-1),yy=min(max(zw+dy[d],0),ZH-1); if(zb[(size_t)yy*ZW+xx]*q[2]>1.03f+.12f*iz)edge=true;}
      F ppt=C.f*iz*o.s; int L=ppt>5.6f?3:ppt>2.8f?2:ppt>1.4f?1:0; int lw=pw[L],lh=ph[L]; F k=1.f/(1<<L),fu=u*k-.5f,fw=w*k-.5f; int iu=floorf(fu),iw=floorf(fw); if(iu<0||iw<0||iu>=lw-1||iw>=lh-1)continue; fu-=iu;fw-=iw; const unsigned char*I=&py[L][((size_t)iw*lw+iu)*3]; F q0=(u-C.cx)/C.cx,q1=(w-C.cy)/C.cy,r2=q0*q0*.76f+q1*q1*.24f,vg=expf(-.061f*r2+.439f*r2*r2); S z; for(int r=0;r<3;r++){F cc=(1-fw)*((1-fu)*I[r]+fu*I[3+r])+fw*((1-fu)*I[lw*3+r]+fu*I[lw*3+3+r]); z.c[r]=min(255.f,max(0.f,((cc/255-C.o[r])/C.g[r]*vg)*170+.5f));}
      if(FLO==o.pt&&z.c[1]>80&&z.c[2]>60&&o.P[2]>19&&o.P[2]<31)continue; if(END==o.pt&&z.c[1]<(o.P[1]<-2&&o.P[2]>40?50:30)&&o.P[1]<4&&o.P[2]>30)continue; if(NOR[o.pt]){int r_=z.c[0],g_=z.c[1],b_=z.c[2]; if(r_>30&&r_>1.42f*g_&&g_>1.12f*b_&&!(r_>185))continue; if(r_>45&&r_>1.7f*g_)continue;} F ed=min({u,w,W-u,H-w})/(W*.03f); F res=min(ppt,1.6f); z.w=nv*sqrtf(nv)*res*res*C.sh*min(1.f,ed)*(mk/255.f)*(edge?.03f:1.f)*((o.P[2]<15&&o.P[0]<21)?(win?1.f:(o.P[2]<13&&o.P[0]<4)?0.f:.015f):1.f); z.k=1; if(z.w<1e-5f)continue; S*b=&sm[m*Q]; int lo=0; for(int i=1;i<Q;i++)if(b[i].w<b[lo].w)lo=i; if(z.w>b[lo].w)b[lo]=z; }
    if(K%20==0)fprintf(stderr,"%d pictures\n",K); }
  vector<F> out(NN*12,0); vector<unsigned char> soft(NN*3,0);
  #pragma omp parallel for schedule(dynamic,20000)
  for(size_t m=0;m<M;m++){ X&x=tx[m]; F*o=&out[(size_t)x.id*12]; for(int r=0;r<3;r++){o[4+r]=x.P[r];o[9+r]=x.n[r];} o[7]=x.pt+1; o[8]=x.in; S*s=&sm[m*Q]; int n=0; sort(s,s+Q,[](const S&p,const S&q){return p.w>q.w;}); while(n<Q&&s[n].w>0)n++; if(!n)continue; F md[3]; for(int r=0;r<3;r++){F tt[Q];for(int z=0;z<n;z++)tt[z]=s[z].c[r];nth_element(tt,tt+n/2,tt+n);md[r]=tt[n/2];if(n==2)md[r]=(tt[0]+tt[1])/2;}
    F sw=0,sc[3]={0}; for(int z=0;z<n;z++){F d=0;for(int r=0;r<3;r++)d+=fabsf(s[z].c[r]-md[r]);d/=170; F w=powf(s[z].w/s[0].w,4.f)*expf(-powf(d/.22f,2.f)); if(n==1)w=1; sw+=w;for(int r=0;r<3;r++)sc[r]+=w*s[z].c[r];} if(sw>1e-9f){for(int r=0;r<3;r++)o[r]=sc[r]/sw/170;F tw=0,tc[3]={0}; for(int z=0;z<n;z++){F d=0;for(int r=0;r<3;r++)d+=fabsf(s[z].c[r]-md[r]);d/=170; F w=powf(s[z].w/s[0].w,.7f)*expf(-powf(d/.18f,2.f)); if(n==1)w=1; tw+=w;for(int r=0;r<3;r++)tc[r]+=w*s[z].c[r];} for(int r=0;r<3;r++)soft[(size_t)x.id*3+r]=tw>1e-9f?tc[r]/tw+.5f:s[0].c[r]; o[3]=min(1.f,(n+1)/4.f)*min(1.f,sqrtf(s[0].w)/.45f);} }
  f=fopen(a[3],"wb"); fwrite(out.data(),4,out.size(),f); fclose(f); f=fopen((string(a[3])+".soft").c_str(),"wb"); fwrite(soft.data(),1,soft.size(),f); fclose(f); }
