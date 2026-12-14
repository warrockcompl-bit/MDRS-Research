#include "xterra_weighted_stream.h"
#include <float.h>
static int finite(double x){return __builtin_isfinite(x);}
static void clear(double *a){for(unsigned j=0;j<13;j++)a[j]=0;}
static void history(xw_state*s){for(unsigned j=0;j<3;j++)clear(s->pending[j]);s->c=1;s->s=0;s->pos=0;s->slot=0;s->blocks=0;s->started=0;s->origin_a=0;s->origin_b=0;}
void xw_reset(xw_state*s){if(s){history(s);s->last=0;s->have_last=0;}}
int xw_init(xw_state*s,uint32_t fs,double wc,double ws,double floor,double rl,double sl){
    if(!s||(fs!=48000&&fs!=96000)||!finite(wc)||!finite(ws)||!finite(floor)||!finite(rl)||!finite(sl)||ws<=0||floor<1e-9||floor>1||rl<=0||rl>1||sl<0||sl>1)return XR_ERROR;
    double norm=wc*wc+ws*ws,lim=fs==48000?0.9921147013144779:0.9980267284282716;
    if(norm<1-1e-12||norm>1+1e-12||wc>lim+2e-15||wc<=-lim||rl*rl==0||(sl>0&&sl*sl==0))return XR_ERROR;
    s->hop=fs/480;s->wc=wc;s->ws=ws;s->floor2=floor*floor;s->rl2=rl*rl;s->sl2=sl*sl;xw_reset(s);return 0;
}
static int fit(const double*m,unsigned j,double mc,double ms,double cc,double ss,double cs,double det,double *i,double*q,double*res){
    double x=m[j],xc=m[j+1]-x*mc,xs=m[j+2]-x*ms;
    *i=(xc*ss-xs*cs)/det;*q=(xs*cc-xc*cs)/det;
    double e=m[j+3]-x*x-*i*xc-*q*xs;
    if(!finite(*i)||!finite(*q)||!finite(e)||e< -1e-9)return -1;
    *res=e>0?e:0;return 0;
}
static unsigned gate(double energy,double i,double q,double measured,double limit,double pe,double n,unsigned reason){
    if(energy==0)return 0;
    double u=64*DBL_EPSILON*n*(energy+i*i+q*q)+pe+4*DBL_EPSILON*limit;
    if(measured>limit&&measured-limit>u)return reason;
    if(measured<=limit&&limit-measured>u)return 0;
    return XR_RESOLUTION;
}
static int finish(xw_state*s,double*m,xr_result*o){
    double h=s->hop,n=3*h-2,scale=1/(h*h*h);
    for(unsigned j=0;j<13;j++)m[j]*=scale;
    double mc=m[0],ms=m[1],cc=m[2]-mc*mc,ss=m[3]-ms*ms,cs=m[4]-mc*ms,det=cc*ss-cs*cs;
    double ai,aq,bi,bq;
    if(!finite(det)||cc<=0||ss<=0||det<=1e-6*(cc+ss)*(cc+ss)||fit(m,5,mc,ms,cc,ss,cs,det,&ai,&aq,&o->signal_residual_power)||fit(m,9,mc,ms,cc,ss,cs,det,&bi,&bq,&o->ref_residual_power)){o->reason=XR_BASIS;return XR_INVALID;}
    double p=bi*bi+bq*bq,e=32*DBL_EPSILON*n*(cc+ss)*(cc+ss)/det,pe=e*(p+m[12])+e*e*m[12]+4*DBL_EPSILON*p;o->ref_power=p;
    if(!finite(p)||!finite(pe)){o->reason=XR_RESOLUTION;return XR_INVALID;}
    if(p<s->floor2){o->reason=XR_WEAK_REF;return XR_INVALID;}
    if(p-s->floor2<=pe){o->reason=XR_RESOLUTION;return XR_INVALID;}
    o->reason=gate(m[12],bi,bq,o->ref_residual_power,p*s->rl2,pe*s->rl2,n,XR_REF_RESIDUAL);
    if(!o->reason&&s->sl2>0)o->reason=gate(m[8],ai,aq,o->signal_residual_power,p*s->sl2,pe*s->sl2,n,XR_SIGNAL_RESIDUAL);
    if(o->reason)return XR_INVALID;
    o->i=(ai*bi+aq*bq)/p;o->q=(aq*bi-ai*bq)/p;return XR_VALID;
}
static void step(xw_state*s){double c=s->c,v=s->s;s->c=c*s->wc-v*s->ws;s->s=v*s->wc+c*s->ws;}
/* Three future endpoint accumulators. For lag l in [0,H-1], the
 * unnormalized triple-boxcar weights at l, l+H, l+2H sum to H^2.
 * First and last weights are triangular numbers; middle is the remainder.
 * Each moment is accumulated once per future endpoint, no sample history. */
int xw_push(xw_state*s,uint32_t seq,int ok,int32_t target,int32_t ref,xr_result*o){
    if(!o)return XR_ERROR;
    o->i=0;o->q=0;o->ref_power=0;o->ref_residual_power=0;o->signal_residual_power=0;o->reason=0;
    if(!s||(s->hop!=100&&s->hop!=200))return XR_ERROR;
    int gap=0;if(s->have_last){uint32_t d=seq-s->last;if(!d||d>=0x80000000u)return XR_STALE;if(d!=1){history(s);gap=1;}}
    s->last=seq;s->have_last=1;
    if(!ok||target<=-8388608||target>=8388607||ref<=-8388608||ref>=8388607){history(s);o->reason=XR_BAD_SAMPLE;return XR_INVALID;}
    if(!s->started){s->started=1;s->origin_a=target;s->origin_b=ref;step(s);return gap?XR_GAP:XR_WAIT;}
    double c=s->c,v=s->s,a=(target-s->origin_a)*0x1p-23,b=(ref-s->origin_b)*0x1p-23;
    double m[13]={c,v,c*c,v*v,c*v,a,a*c,a*v,a*a,b,b*c,b*v,b*b};
    unsigned h=s->hop,l=h-1-s->pos,k=h-1-l;
    double w0=(l+1u)*(l+2u)/2u,w2=k*(k? k-1u:0u)/2u,w1=h*h-w0-w2;
    unsigned next=s->slot==2?0:s->slot+1,third=next==2?0:next+1;
    for(unsigned j=0;j<13;j++){s->pending[s->slot][j]+=w0*m[j];s->pending[next][j]+=w1*m[j];s->pending[third][j]+=w2*m[j];}
    step(s);if(++s->pos<h)return XR_WAIT;
    /* Bound radial drift without per-sample sqrt. Common phase cancels in ratio. */
    double norm=s->c*s->c+s->s*s->s,factor=1.5-.5*norm;s->c*=factor;s->s*=factor;
    s->pos=0;if(s->blocks<3)++s->blocks;
    int status=s->blocks==3?finish(s,s->pending[s->slot],o):XR_WAIT;
    clear(s->pending[s->slot]);s->slot=next;return status;
}
