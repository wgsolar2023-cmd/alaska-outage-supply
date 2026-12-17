/* Second paper: reserve held in the battery during routine operation, and the islanded supply of a critical load after diesel stops.

   simr: routine dispatch = sim4 of the first paper plus a state-of-charge floor fl[t] (fraction of capacity E, may vary hour by hour).
     The battery discharges only the energy above the floor. Diesel may stop only if, after serving the hour, the energy above the floor
     is still at least resh hours of the current load. If the stored energy is below the floor, the battery does not discharge and the
     running diesel units also recharge it toward the floor, within inverter power and unit capacity. With fl = 0 the fuel equals sim4.
     soc[t] records the stored energy (kWh) at the start of hour t, before dispatch. Start: max(0.5, fl[0]) * E.

   isl: islanded supply after all diesel supply stops at the start of hour t0, for every t0 with t0+H <= n.
     Critical demand Q[t] = c * L[t]. The grid-forming battery holds the bus; all stored energy may be used. mode 0: battery only;
     mode 1: PV serves the critical load directly, surplus curtailed; mode 2: as 1, and surplus PV recharges the battery within power Pb
     and capacity E. Efficiencies ec, ed. dur[t0] = complete hours served before the first unserved kWh (capped at H). */
#include <math.h>
static double mn(double a,double b){return a<b?a:b;} static double mx(double a,double b){return a>b?a:b;}

void simr(int n,const double*L,const double*PV,double pvk,const double*fl,const double*cf,
          int nu,const double*units,double fmn,double E,double Pb,double ec,double ed,double resh,double a,double b,
          double*soc_out,double*out){
  if(nu>7)nu=7; int ns=(1<<nu)-1; double cap[256]; int ord[256];
  for(int s=1;s<=ns;s++){double c=0; for(int j=0;j<nu;j++) if(s>>j&1) c+=units[j]; cap[s-1]=c; ord[s-1]=s-1;}
  for(int i=0;i<ns;i++) for(int j=i+1;j<ns;j++) if(cap[ord[j]]<cap[ord[i]]){int t=ord[i];ord[i]=ord[j];ord[j]=t;}
  double sc[256]; for(int i=0;i<ns;i++) sc[i]=cap[ord[i]];
  double soc=mx(0.5,n>0?fl[0]:0)*E,fuel=0,gk=0,off=0,spill=0,under=0,dchg=0,thr=0;
  for(int t=0;t<n;t++){
    if(soc_out) soc_out[t]=soc;
    double l=L[t],p=PV[t]*pvk,net=l-p; int bat=(E>0); double pbc=Pb*cf[t]; double need,ad=0,F=fl[t]*E,top=0;
    if(bat){
      double av=mx(0,soc-F);
      if(net<=0){double s=-net,ch=mn(mn(s,pbc),(E-soc)/ec); soc+=ch*ec; spill+=s-ch; off+=1; continue;}
      if(net<=Pb && av-net/ed>=resh*l){soc-=net/ed; thr+=net; off+=1; continue;}
      ad=mn(Pb,av*ed); need=net-ad;
      if(soc<F-1e-9){ top=mn(pbc,(F-soc)/ec); need=net+top; }       /* below floor: no discharge, diesel recharges */
    } else need=net;
    int k=0; while(k<ns-1 && sc[k]<need-1e-9) k++; double c=sc[k], gfl=fmn*c, g;
    if(bat){
      double chmax=mn(pbc,(E-soc)/ec); g=mx(gfl,need); if(top>0 && g>c) g=c; double capg=net+chmax; if(g>capg) g=mx(net-ad,capg);
      if(g<gfl-1e-9) under+=1;
      double dis=mx(0,net-g); dis=mn(dis,mx(0,soc-F)*ed); soc-=dis/ed; thr+=dis; double sur=g-(net-dis);
      if(sur>0){double ch=mn(sur,(E-soc)/ec); soc+=ch*ec; dchg+=(top>0?mn(ch,top):0);}
    } else {
      g=mx(gfl,net); if(g>l) g=l; if(g<gfl-1e-9) under+=1; spill+=p-(l-g);
    }
    fuel+=a*c+b*g; gk+=g;
  }
  out[0]=fuel;out[1]=gk;out[2]=off;out[3]=spill;out[4]=under;out[5]=dchg;out[6]=thr;
}

void isl(int n,const double*L,const double*PV,double pvk,const double*soc,double c,double E,double Pb,double ec,double ed,
         int H,int mode,int step,unsigned char*dur){
  for(int t0=0;t0+H<=n;t0+=step){
    double x=soc[t0]; int h=0;
    for(;h<H;h++){
      int t=t0+h; double q=c*L[t], p=(mode>0)?PV[t]*pvk:0, r=q-p;
      if(r>0){ double d=mn(Pb,x*ed); if(d<r-1e-9) break; x-=r/ed; }
      else if(mode==2){ double ch=mn(mn(-r,Pb),(E-x)/ec); x+=ch*ec; }
    }
    dur[t0/step]=(unsigned char)h;
  }
}

/* need: smallest stored energy (kWh) at the start of hour t0 with which the critical load c*L is carried for H hours in mode 2
   (PV serves the load and recharges the battery), by backward recursion over the horizon. A value above E cannot be met and is
   returned as E with flag[t0]=1. Uses the PV and load of the horizon itself (perfect foresight); the reserve table of the paper
   is built from quantiles of this quantity by month and hour over training years. */
void need(int n,const double*L,const double*PV,double pvk,double c,double E,double Pb,double ec,double ed,int H,double*out,unsigned char*flag){
  for(int t0=0;t0+H<=n;t0++){
    double x=0; int bad=0;
    for(int h=H-1;h>=0;h--){
      int t=t0+h; double r=c*L[t]-PV[t]*pvk;
      if(r>0){ if(r>Pb+1e-9) bad=1; x+=r/ed; }
      else { x-=mn(-r,Pb)*ec; if(x<0) x=0; }
      if(x>E+1e-9) bad=1;
    }
    out[t0]=bad?E:x; flag[t0]=(unsigned char)bad;
  }
}
