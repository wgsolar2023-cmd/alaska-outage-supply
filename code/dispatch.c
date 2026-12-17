
#include <math.h>
static double mn(double a,double b){return a<b?a:b;} static double mx(double a,double b){return a>b?a:b;}
/* real unit commitment: smallest-capacity subset of units covering the requirement */
void sim4(int n,const double*L,const double*PV,double pvk,const unsigned char*avail,const double*cf,
          int nu,const double*units,double fmn,double E,double Pb,double ec,double ed,double resh,double a,double b,double*out){
  if(nu>7)nu=7; int ns=(1<<nu)-1; double cap[256]; int ord[256];
  for(int s=1;s<=ns;s++){double c=0; for(int j=0;j<nu;j++) if(s>>j&1) c+=units[j]; cap[s-1]=c; ord[s-1]=s-1;}
  for(int i=0;i<ns;i++) for(int j=i+1;j<ns;j++) if(cap[ord[j]]<cap[ord[i]]){int t=ord[i];ord[i]=ord[j];ord[j]=t;}
  double sc[256]; for(int i=0;i<ns;i++) sc[i]=cap[ord[i]];
  double soc=0.5*E,fuel=0,gk=0,off=0,spill=0,under=0;
  for(int t=0;t<n;t++){
    double l=L[t],p=PV[t]*pvk,net=l-p; int bat=(E>0&&avail[t]); double pbc=Pb*cf[t]; double need,ad=0;
    if(bat){
      if(net<=0){double s=-net,ch=mn(mn(s,pbc),(E-soc)/ec); soc+=ch*ec; spill+=s-ch; off+=1; continue;}
      if(net<=Pb && soc-net/ed>=resh*l){soc-=net/ed; off+=1; continue;}
      ad=mn(Pb,soc*ed); need=net-ad;
    } else need=net;
    int k=0; while(k<ns-1 && sc[k]<need-1e-9) k++; double c=sc[k], gfl=fmn*c, g;
    if(bat){
      double chmax=mn(pbc,(E-soc)/ec); g=mx(gfl,net-ad); double capg=net+chmax; if(g>capg) g=mx(net-ad,capg);
      if(g<gfl-1e-9) under+=1;
      double dis=mx(0,net-g); soc-=dis/ed; double sur=g-(net-dis); if(sur>0){double ch=mn(sur,(E-soc)/ec); soc+=ch*ec;}
    } else {
      g=mx(gfl,net); if(g>l) g=l; if(g<gfl-1e-9) under+=1; spill+=p-(l-g);
    }
    fuel+=a*c+b*g; gk+=g;
  }
  out[0]=fuel;out[1]=gk;out[2]=off;out[3]=spill;out[4]=under;
}