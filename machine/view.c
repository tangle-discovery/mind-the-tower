// A small z-buffer painter for looking at solids fast. in: raw file (see view.py), out: PPM. gcc -O3 -march=native -shared -fPIC
#include <stdlib.h>
#include <math.h>
#include <string.h>
typedef float f;
// tri: 9 floats a triangle in view space (x right, y up, z away), col: 3 bytes a triangle, id: part number. fov f in pixels, ortho if persp=0
void paint(const f*tri,const unsigned char*col,const int*id,long n,int W,int H,f foc,int persp,f znear,f*Z,unsigned char*C,f*N,int*I){
 for(long t=0;t<n;t++){const f*p=tri+9*t;f X[3],Y[3],D[3];int bad=0;for(int k=0;k<3;k++){f z=p[3*k+2];if(z<znear){bad=1;break;}f s=persp?foc/z:foc;X[k]=W*.5f+p[3*k]*s;Y[k]=H*.5f-p[3*k+1]*s;D[k]=persp?1.f/z:-z;}if(bad)continue;
  f a=(X[1]-X[0])*(Y[2]-Y[0])-(X[2]-X[0])*(Y[1]-Y[0]);if(fabsf(a)<1e-9f)continue;f e1[3],e2[3],nn[3];for(int k=0;k<3;k++){e1[k]=p[3+k]-p[k];e2[k]=p[6+k]-p[k];}nn[0]=e1[1]*e2[2]-e1[2]*e2[1];nn[1]=e1[2]*e2[0]-e1[0]*e2[2];nn[2]=e1[0]*e2[1]-e1[1]*e2[0];f l=sqrtf(nn[0]*nn[0]+nn[1]*nn[1]+nn[2]*nn[2])+1e-20f;for(int k=0;k<3;k++)nn[k]/=l;
  f x0=fminf(X[0],fminf(X[1],X[2])),x1=fmaxf(X[0],fmaxf(X[1],X[2])),y0=fminf(Y[0],fminf(Y[1],Y[2])),y1=fmaxf(Y[0],fmaxf(Y[1],Y[2]));if(x1<0||y1<0||x0>=W||y0>=H)continue;int ix0=x0<0?0:(int)x0,ix1=x1>=W?W-1:(int)x1,iy0=y0<0?0:(int)y0,iy1=y1>=H?H-1:(int)y1;f ia=1.f/a;
  for(int y=iy0;y<=iy1;y++)for(int x=ix0;x<=ix1;x++){f px=x+.5f,py=y+.5f,w0=((X[1]-px)*(Y[2]-py)-(X[2]-px)*(Y[1]-py))*ia,w1=((X[2]-px)*(Y[0]-py)-(X[0]-px)*(Y[2]-py))*ia,w2=1-w0-w1;if(w0<-1e-4f||w1<-1e-4f||w2<-1e-4f)continue;f d=w0*D[0]+w1*D[1]+w2*D[2];long q=(long)y*W+x;if(d>Z[q]){Z[q]=d;memcpy(C+3*q,col+3*t,3);memcpy(N+3*q,nn,12);I[q]=id[t];}}}
}
// shade: key light, sky, corner darkness from depth, dark line where the part changes
void shade(const f*Z,const unsigned char*C,const f*N,const int*I,int W,int H,int persp,f foc,const f*L,unsigned char*O){
 static const int DX[16]={3,-3,0,0,6,-6,6,-6,11,-11,0,0,16,-16,16,-16},DY[16]={0,0,3,-3,6,-6,-6,6,0,0,11,-11,16,-16,-16,16};
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){long q=(long)y*W+x;if(I[q]<0){f g=30+34.f*y/H;O[3*q]=g;O[3*q+1]=g*1.04f;O[3*q+2]=g*1.1f;continue;}
  f z=persp?1.f/Z[q]:-Z[q],pix=persp?z/foc:1.f/foc;const f*n=N+3*q;f s=n[2]>0?-1:1;f kx=s*n[0],ky=s*n[1],kz=s*n[2];f dif=kx*L[0]+ky*L[1]+kz*L[2];if(dif<0)dif*=-.18f;f sky=.5f+.5f*ky,hx=L[0],hy=L[1],hz=L[2]-1;f hl=sqrtf(hx*hx+hy*hy+hz*hz);f sp=(kx*hx+ky*hy+kz*hz)/hl;sp=sp>0?powf(sp,40):0;
  f oc=0;int m=0;for(int k=0;k<16;k++){int a=x+DX[k],b=y+DY[k];if(a<0||b<0||a>=W||b>=H)continue;long r=(long)b*W+a;m++;if(I[r]<0)continue;f zz=persp?1.f/Z[r]:-Z[r],dz=(z-zz)/(pix*14);f px=DX[k],py=-DY[k],rise=dz*14-(-(kx*px+ky*py)/(kz<-.15f?kz:-.15f))*-1.f;if(dz>.05f&&dz<6&&rise>1)oc+=dz<1?dz:1.f/dz;}
  f ao=1-.75f*oc/(m?m:1);int e=0;if(x+1<W&&I[q+1]!=I[q])e=1;if(y+1<H&&I[q+W]!=I[q])e=1;f v=(.24f+.30f*sky+.62f*dif)*ao*(e?.45f:1);for(int k=0;k<3;k++){f c=C[3*q+k]*v+70*sp*ao;O[3*q+k]=c>255?255:c;}}
}
