// quick shaded view of the mesh from given cameras: ov mesh.bin cams.bin out.raw W H
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <algorithm>
using namespace std; typedef float F; struct V{F p[3],n[3],u[2];}; struct C{F R[9],t[3],f,cx,cy,z;};
int main(int c,char**a){ FILE*f=fopen(a[1],"rb"); int T; if(!fread(&T,4,1,f))return 1; vector<V> v(T*3); vector<int> pa(T); if(!fread(v.data(),sizeof(V),T*3,f)||!fread(pa.data(),4,T,f))return 1; fclose(f); f=fopen(a[2],"rb"); int K; if(!fread(&K,4,1,f))return 1; vector<C> cm(K); if(!fread(cm.data(),sizeof(C),K,f))return 1; fclose(f); int W=atoi(a[4]),H=atoi(a[5]); f=fopen(a[3],"wb");
 for(auto&k:cm){ vector<F> z(W*H,0),o(W*H*3,0); for(int t=0;t<T;t++){ F q[3][3]; bool b=false; for(int i=0;i<3;i++){for(int r=0;r<3;r++)q[i][r]=k.R[r*3]*v[t*3+i].p[0]+k.R[r*3+1]*v[t*3+i].p[1]+k.R[r*3+2]*v[t*3+i].p[2]+k.t[r]; if(q[i][2]<.2f)b=true;} 
   // clip against the near plane by simple subdivision into at most two triangles
   F P[4][3]; int n=0; for(int i=0;i<3;i++){F*A=q[i],*B=q[(i+1)%3]; if(A[2]>=.2f){for(int r=0;r<3;r++)P[n][r]=A[r];n++;} if((A[2]>=.2f)!=(B[2]>=.2f)){F s=(.2f-A[2])/(B[2]-A[2]);for(int r=0;r<3;r++)P[n][r]=A[r]+s*(B[r]-A[r]);n++;}} if(n<3)continue;
   F e1[3],e2[3],N[3]; for(int r=0;r<3;r++){e1[r]=v[t*3+1].p[r]-v[t*3].p[r];e2[r]=v[t*3+2].p[r]-v[t*3].p[r];} N[0]=e1[1]*e2[2]-e1[2]*e2[1];N[1]=e1[2]*e2[0]-e1[0]*e2[2];N[2]=e1[0]*e2[1]-e1[1]*e2[0]; F l=sqrtf(N[0]*N[0]+N[1]*N[1]+N[2]*N[2])+1e-9f;
   for(int s=1;s+1<n;s++){ F*Q[3]={P[0],P[s],P[s+1]}; F x[3],y[3],w[3]; for(int i=0;i<3;i++){w[i]=1/Q[i][2];x[i]=Q[i][0]*w[i]*k.f+k.cx;y[i]=Q[i][1]*w[i]*k.f+k.cy;} F A=(x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0]); if(fabsf(A)<1e-6f)continue; int x0=max(0.f,floorf(min({x[0],x[1],x[2]}))),x1=min(W-1.f,ceilf(max({x[0],x[1],x[2]}))),y0=max(0.f,floorf(min({y[0],y[1],y[2]}))),y1=min(H-1.f,ceilf(max({y[0],y[1],y[2]})));
    for(int j=y0;j<=y1;j++)for(int i=x0;i<=x1;i++){F px=i+.5f,py=j+.5f,b=((px-x[0])*(y[2]-y[0])-(x[2]-x[0])*(py-y[0]))/A,g=((x[1]-x[0])*(py-y[0])-(px-x[0])*(y[1]-y[0]))/A,e=1-b-g;if(b<0||g<0||e<0)continue;F d=e*w[0]+b*w[1]+g*w[2];if(d>z[j*W+i]){z[j*W+i]=d;o[(j*W+i)*3]=fabsf(N[0]/l);o[(j*W+i)*3+1]=fabsf(N[1]/l);o[(j*W+i)*3+2]=fabsf(N[2]/l);}}}} 
  fwrite(o.data(),4,o.size(),f); fwrite(z.data(),4,z.size(),f);} fclose(f); }
