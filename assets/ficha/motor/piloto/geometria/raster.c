// z-buffer minimo: vertices em pixels (x,y) e profundidade z (MAIOR = mais perto). phi<=0 recorta. clang -O3 -shared -fPIC
#include <math.h>
void raster(const double*V,const int*F,int nf,const double*phi,int W,int H,int*tri,float*bar,float*dep){
  for(int i=0;i<W*H;i++){tri[i]=-1;dep[i]=-1e30f;}
  for(int f=0;f<nf;f++){
    int a=F[3*f],b=F[3*f+1],c=F[3*f+2];
    double ax=V[3*a],ay=V[3*a+1],bx=V[3*b],by=V[3*b+1],cx=V[3*c],cy=V[3*c+1];
    double D=(bx-ax)*(cy-ay)-(cx-ax)*(by-ay); if(fabs(D)<1e-12)continue;
    if(phi&&phi[a]<=0&&phi[b]<=0&&phi[c]<=0)continue;
    double mnx=fmin(ax,fmin(bx,cx)),mxx=fmax(ax,fmax(bx,cx)),mny=fmin(ay,fmin(by,cy)),mxy=fmax(ay,fmax(by,cy));
    int x0=(int)ceil(mnx-.5),x1=(int)floor(mxx-.5),y0=(int)ceil(mny-.5),y1=(int)floor(mxy-.5);
    if(x0<0)x0=0;if(y0<0)y0=0;if(x1>W-1)x1=W-1;if(y1>H-1)y1=H-1;
    for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
      double px=x+.5,py=y+.5,w1=((px-ax)*(cy-ay)-(cx-ax)*(py-ay))/D,w2=((bx-ax)*(py-ay)-(px-ax)*(by-ay))/D,w0=1-w1-w2;
      if(w0<-1e-9||w1<-1e-9||w2<-1e-9)continue;
      double z=w0*V[3*a+2]+w1*V[3*b+2]+w2*V[3*c+2]; int i=y*W+x; if(z<=dep[i])continue;
      if(phi&&w0*phi[a]+w1*phi[b]+w2*phi[c]<=0)continue;
      dep[i]=z;tri[i]=f;bar[3*i]=w0;bar[3*i+1]=w1;bar[3*i+2]=w2;}
  }
}
