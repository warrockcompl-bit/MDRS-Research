#include "xterra_qr_stream.h"
#include <float.h>
#define SCALE 0x1p-23
static double ab(double x){return x<0?-x:x;}
static void clear(xq_stream *s){
    s->c=1;s->s=0;s->count=0;s->bad=0;
    for(unsigned k=0;k<2;k++)s->origin[k]=s->peak[k]=s->energy[k]=0;
    for(unsigned k=0;k<3;k++)for(unsigned j=0;j<5;j++)s->r[k][j]=0;
}
void xq_reset(xq_stream *s){if(s){clear(s);s->last=0;s->have_last=0;}}
int xq_init(xq_stream *s,uint32_t n,double wc,double ws,double floor,double rl,double sl){
    xr_stream base;
    if(!s||xr_init(&base,n,wc,ws,floor,rl,sl))return -1;
    s->wc=wc;s->ws=ws;s->floor2=base.floor2;s->ref_limit2=base.ref_limit2;s->signal_limit2=base.signal_limit2;
    s->conditioning=(base.cc+base.ss)*(base.cc+base.ss)/(base.cc*base.ss-base.cs*base.cs);
    s->block=n;xq_reset(s);return 0;
}
static void add(xq_stream *s,int32_t target,int32_t ref){
    if(!s->count){s->origin[0]=target;s->origin[1]=ref;}
    double row[5]={1,s->c,s->s,(target-s->origin[0])*SCALE,(ref-s->origin[1])*SCALE};
    for(unsigned k=0;k<2;k++)if(ab(row[3+k])>s->peak[k])s->peak[k]=ab(row[3+k]);
#ifdef XQ_WEIGHTED_ROTATIONS
    /* Weighted row elimination: R has unit diagonal, stored diagonal holds D.
       Preserve weighted squared norm at every step without square roots. */
    double w=1;
    for(unsigned k=0;k<3;k++){
        double d=s->r[k][k],a=row[k];
        if(a==0)continue;
        if(d==0){
            s->r[k][k]=w*a*a;
            for(unsigned j=k+1;j<5;j++)s->r[k][j]=row[j]/a;
            w=0;break;
        }
        double wa=w*a,t=d+wa*a,inv=1/t,beta=wa*inv;
        s->r[k][k]=t;
        for(unsigned j=k+1;j<5;j++){
            double x=s->r[k][j],y=row[j]-a*x;
            s->r[k][j]=x+beta*y;row[j]=y;
        }
        w*=d*inv;
    }
    for(unsigned k=0;k<2;k++)s->energy[k]+=w*row[3+k]*row[3+k];
#else
    /* Append one row to R, rotating both RHS columns with the same basis.
       Bounded basis entries and n <= 65536 avoid overflow in the norm.
       Scaling by the larger component avoids underflow in small pivots. */
    for(unsigned k=0;k<3;k++){
        double a=s->r[k][k],b=row[k];
        if(b==0)continue;
        double c,q,h;
        if(a==0){h=ab(b);c=0;q=b<0?-1:1;}
        else if(ab(a)>=0x1p-500||ab(b)>=0x1p-500){
            /* Safe direct norm for the validated bounded design matrix. */
            h=__builtin_sqrt(a*a+b*b);c=a/h;q=b/h;
        }else{
            double m=ab(a)>ab(b)?ab(a):ab(b);
            double u=a/m,v=b/m,t=__builtin_sqrt(u*u+v*v);
            h=m*t;c=u/t;q=v/t;
        }
        s->r[k][k]=h;
        for(unsigned j=k+1;j<5;j++){
            double x=s->r[k][j],y=row[j];
            s->r[k][j]=c*x+q*y;row[j]=-q*x+c*y;
        }
    }
    for(unsigned k=0;k<2;k++)s->energy[k]+=row[3+k]*row[3+k];
#endif
    double c=s->c,v=s->s;s->c=c*s->wc-v*s->ws;s->s=v*s->wc+c*s->ws;
}
static uint32_t gate(double e,double delta,double limit,double le,double n,uint32_t reason){
    /* RMS perturbation guard, by triangle inequality; delta itself is an
       engineering roundoff estimate, not a certified forward error bound. */
    double g=delta*(2*__builtin_sqrt(e)+delta)+le+8*DBL_EPSILON*n*e;
    if(e>limit&&e-limit>g)return reason;
    if(e<=limit&&limit-e>g)return 0;
    return XR_RESOLUTION;
}
static int finish(const xq_stream *s,xr_result *o){
    if(s->bad){o->reason=XR_BAD_SAMPLE;return XR_INVALID;}
    double n=s->block,i[2],q[2],d[2];
    if(!(s->r[1][1]>0&&s->r[2][2]>0)){o->reason=XR_BASIS;return XR_INVALID;}
    for(unsigned k=0;k<2;k++){
#ifdef XQ_WEIGHTED_ROTATIONS
        q[k]=s->r[2][3+k];
        i[k]=s->r[1][3+k]-s->r[1][2]*q[k];
#else
        q[k]=s->r[2][3+k]/s->r[2][2];
        i[k]=(s->r[1][3+k]-s->r[1][2]*q[k])/s->r[1][1];
#endif
        d[k]=32*DBL_EPSILON*n*s->conditioning*(s->peak[k]+ab(i[k])+ab(q[k]));
    }
    double p=i[1]*i[1]+q[1]*q[1],pe=2*d[1]*(ab(i[1])+ab(q[1]))+2*d[1]*d[1];
    o->ref_power=p;o->signal_residual_power=s->energy[0]/n;o->ref_residual_power=s->energy[1]/n;
    if(!__builtin_isfinite(p)||!__builtin_isfinite(pe)||!__builtin_isfinite(d[0])||
       !__builtin_isfinite(o->signal_residual_power)||!__builtin_isfinite(o->ref_residual_power)){o->reason=XR_BASIS;return XR_INVALID;}
    if(p<s->floor2){o->reason=XR_WEAK_REF;return XR_INVALID;}
    if(p-s->floor2<=pe){o->reason=XR_RESOLUTION;return XR_INVALID;}
    o->reason=gate(o->ref_residual_power,d[1],p*s->ref_limit2,pe*s->ref_limit2,n,XR_REF_RESIDUAL);
    if(!o->reason&&s->signal_limit2>0&&s->peak[0]!=0)
        o->reason=gate(o->signal_residual_power,d[0],p*s->signal_limit2,pe*s->signal_limit2,n,XR_SIGNAL_RESIDUAL);
    if(o->reason)return XR_INVALID;
    o->i=(i[0]*i[1]+q[0]*q[1])/p;o->q=(q[0]*i[1]-i[0]*q[1])/p;return XR_VALID;
}
int xq_push(xq_stream *s,uint32_t seq,int ok,int32_t target,int32_t ref,xr_result *o){
    if(!o)return XR_ERROR;
    o->i=o->q=o->ref_power=o->ref_residual_power=o->signal_residual_power=0;o->reason=0;
    if(!s||s->block<8||s->block>65536||s->count>=s->block)return XR_ERROR;
    int gap=0;
    if(s->have_last){uint32_t d=seq-s->last;if(!d||d>=0x80000000u)return XR_STALE;if(d!=1){clear(s);gap=1;}}
    s->last=seq;s->have_last=1;
    if(!ok||target<=-8388608||target>=8388607||ref<=-8388608||ref>=8388607)s->bad=1;
    if(!s->bad)add(s,target,ref);
    if(++s->count<s->block)return gap?XR_GAP:XR_WAIT;
    int rc=finish(s,o);clear(s);return rc;
}
