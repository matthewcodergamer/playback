// how large each triangle ever appears: for every camera, picture points per unit of surface; best over all cameras.   vis mesh.bin cams.bin out.f32
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <algorithm>
#include <omp.h>
using namespace std; typedef float F; struct V{F p[3],n[3],u[2];}; struct C{F R[9],t[3],f,W,H;};
int main(int c,char**a){ FILE*f=fopen(a[1],"rb"); int T; if(!fread(&T,4,1,f))return 1; vector<V> v(T*3); if(!fread(v.data(),sizeof(V),T*3,f))return 1; fclose(f); f=fopen(a[2],"rb"); int K; if(!fread(&K,4,1,f))return 1; vector<C> cm(K); if(!fread(cm.data(),sizeof(C),K,f))return 1; fclose(f); vector<F> best(T*2,0),ar(T); for(int t=0;t<T;t++){F e1[3],e2[3];for(int r=0;r<3;r++){e1[r]=v[t*3+1].p[r]-v[t*3].p[r];e2[r]=v[t*3+2].p[r]-v[t*3].p[r];} F x=e1[1]*e2[2]-e1[2]*e2[1],y=e1[2]*e2[0]-e1[0]*e2[2],z=e1[0]*e2[1]-e1[1]*e2[0]; ar[t]=.5f*sqrtf(x*x+y*y+z*z)+1e-9f;}
 #pragma omp parallel
 { vector<F> z; vector<int> id; vector<int> cnt(T); vector<F> pr(T);
 #pragma omp for schedule(dynamic)
 for(int k=0;k<K;k++){ C&k_=cm[k]; int W=k_.W,H=k_.H; z.assign((size_t)W*H,0); id.assign((size_t)W*H,-1); fill(cnt.begin(),cnt.end(),0); for(int t=0;t<T;t++){ F q[3][3]; int bad=0; for(int i=0;i<3;i++){F*p=v[t*3+i].p; for(int r=0;r<3;r++)q[i][r]=k_.R[r*3]*p[0]+k_.R[r*3+1]*p[1]+k_.R[r*3+2]*p[2]+k_.t[r]; if(q[i][2]<.2f)bad++;} if(bad==3)continue; F P[4][3]; int n=0; for(int i=0;i<3;i++){F*A=q[i],*B=q[(i+1)%3]; if(A[2]>=.2f){for(int r=0;r<3;r++)P[n][r]=A[r];n++;} if((A[2]>=.2f)!=(B[2]>=.2f)){F s=(.2f-A[2])/(B[2]-A[2]);for(int r=0;r<3;r++)P[n][r]=A[r]+s*(B[r]-A[r]);n++;}}
   F mz=(q[0][2]+q[1][2]+q[2][2])/3; pr[t]=k_.f/max(mz,1.f);
   for(int m=1;m+1<n;m++){F*I[3]={P[0],P[m],P[m+1]}; F x[3],y[3],w[3]; for(int i=0;i<3;i++){w[i]=1/I[i][2];x[i]=I[i][0]*w[i]*k_.f+W*.5f;y[i]=I[i][1]*w[i]*k_.f+H*.5f;} F A=(x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0]); if(fabsf(A)<1e-6f)continue; int x0=max(0.f,floorf(min({x[0],x[1],x[2]}))),x1=min(W-1.f,ceilf(max({x[0],x[1],x[2]}))),y0=max(0.f,floorf(min({y[0],y[1],y[2]}))),y1=min(H-1.f,ceilf(max({y[0],y[1],y[2]}))); for(int j=y0;j<=y1;j++)for(int i=x0;i<=x1;i++){F px=i+.5f,py=j+.5f,b=((px-x[0])*(y[2]-y[0])-(x[2]-x[0])*(py-y[0]))/A,g=((x[1]-x[0])*(py-y[0])-(px-x[0])*(y[1]-y[0]))/A,e=1-b-g; if(b<-1e-3f||g<-1e-3f||e<-1e-3f)continue; F d=e*w[0]+b*w[1]+g*w[2]; size_t o=(size_t)j*W+i; if(d>z[o]){z[o]=d;id[o]=t;}}} }
   for(int t:id)if(t>=0)cnt[t]++;
   #pragma omp critical
   for(int t=0;t<T;t++)if(cnt[t]){ best[t*2]=max(best[t*2],pr[t]*min(1.f,cnt[t]/(ar[t]*pr[t]*pr[t]*.12f+.5f))); best[t*2+1]+=1; } } }
 f=fopen(a[3],"wb"); fwrite(best.data(),4,best.size(),f); fclose(f); }
