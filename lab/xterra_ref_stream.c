#include "xterra_ref_stream.h"
#include <float.h>
/* No heap, no per-frame transcendental calls, no external library calls.
 * Double precision accumulators limit cancellation in residual energy. */
static int finite(double x) { return __builtin_isfinite(x); }
static int basis_ok(double cc,double ss,double det) {
    return finite(det) && cc>0 && ss>0 && det>1e-6*(cc+ss)*(cc+ss);
}
/* Use the same recurrence and Gram arithmetic as finish(), including
 * the finite precision of the configured oscillator. Cache centered basis
 * moments once: every complete untainted block uses exactly this recurrence. */
static int configure_basis(xr_stream *state,uint32_t n,double wc,double ws) {
    double c=1,v=0,sc=0,sv=0,scc=0,svv=0,scv=0;
    for(uint32_t j=0;j<n;++j){
        sc+=c;sv+=v;scc+=c*c;svv+=v*v;scv+=c*v;
        double nc=c*wc-v*ws;
        v=v*wc+c*ws;c=nc;
    }
    double mc=sc/n,mv=sv/n,cc=scc-sc*mc,ss=svv-sv*mv,cs=scv-sc*mv;
    if(!basis_ok(cc,ss,cc*ss-cs*cs)) return 0;
    state->mc=mc;state->ms=mv;state->cc=cc;state->ss=ss;state->cs=cs;
    return 1;
}
static void clear_stats(xr_stats *a) { a->x=0; a->xx=0; a->xc=0; a->xs=0; a->origin=0; }
static void clear_block(xr_stream *s) {
    s->c=1; s->s=0;
    clear_stats(&s->target); clear_stats(&s->ref); s->count=0; s->bad=0;
}
void xr_reset(xr_stream *s) { if(s) { clear_block(s); s->last=0; s->have_last=0; } }
int xr_init(xr_stream *s,uint32_t n,double wc,double ws,double floor,double rl,double sl) {
    if(!s || n<8 || n>65536 || !finite(wc)||!finite(ws)||!finite(floor)||!finite(rl)||!finite(sl)
       || ws<=0 || wc<=-1 || wc>=1 || floor<1e-9 || floor>1 || rl<=0 || rl>1 || sl<0 || sl>1) return -1;
    /* A positive signal ceiling must never round to the disabled value. */
    double rl2=rl*rl,sl2=sl*sl;
    if(rl2==0 || (sl>0 && sl2==0)) return -1;
    double norm=wc*wc+ws*ws;
    if(norm<1-1e-12 || norm>1+1e-12) return -1;
    /* Cosine series at angle <= pi/2; guard is approximate at floating-point
       precision. Caller verifies exact integer rate and carrier separately. */
    double t=12.566370614359172/(double)n, term=1, cos_min=1;
    for(unsigned k=1;k<=10;k++){term*=-t*t/((2.0*k)*(2.0*k-1));cos_min+=term;}
    if(wc>cos_min+2e-15 || !configure_basis(s,n,wc,ws)) return -1;
    s->block=n; s->wc=wc; s->ws=ws; s->floor2=floor*floor; s->ref_limit2=rl2; s->signal_limit2=sl2;
    xr_reset(s); return 0;
}
static void add(xr_stats *a,double x,double c,double s) {
    a->x+=x; a->xx+=x*x; a->xc+=x*c; a->xs+=x*s;
}
/* Accumulate in PCM counts; scaling by powers of two at the block boundary
 * is exact for the supported binary64 PCM range and avoids two per-frame
 * normalizations. Keep the previous normalized fit arithmetic/order. */
#define PCM_SCALE 0x1p-23
#define PCM_POWER_SCALE 0x1p-46
static int fit(const xr_stats *a,double n,double mc,double ms,double cc,double ss,double cs,double det,double *i,double *q,double *res) {
    double x=a->x*PCM_SCALE, xx=a->xx*PCM_POWER_SCALE;
    double xc=a->xc*PCM_SCALE-x*mc, xs=a->xs*PCM_SCALE-x*ms;
    *i=(xc*ss-xs*cs)/det; *q=(xs*cc-xc*cs)/det;
    double e=xx-x*x/n-*i*xc-*q*xs;
    /* Roundoff near zero is not evidence of negative physical energy. */
    if(e < -1e-9*n || !finite(e) || !finite(*i) || !finite(*q)) return -1;
    *res=e>0?e/n:0; return 0;
}
/* Normal-equation residual subtracts nearly equal energies. In the
 * cancellation region, fail closed rather than interpret rounded zero as
 * evidence of a clean channel. This is a conservative engineering margin,
 * not a certified interval for arbitrary floating-point hardware or clocks.
 * Constant PCM input has exactly zero centered energy. No frame-loop cost. */
static uint32_t residual_gate(const xr_stats *a,double n,double i,double q,
                              double measured,double limit,double limit_error,uint32_t reason) {
    if(a->xx==0) return 0;
    /* The ceiling is relative to fitted reference power, not exact.
       Carry the same reference-power margin used by the floor check. */
    double uncertainty=(64.0*DBL_EPSILON*n)*(a->xx*PCM_POWER_SCALE/n+i*i+q*q)
                       +limit_error+4.0*DBL_EPSILON*limit;
    if(measured>limit && measured-limit>uncertainty) return reason;
    if(measured<=limit && limit-measured>uncertainty) return 0;
    return XR_RESOLUTION;
}
static int finish(xr_stream *s,xr_result *o) {
    o->i=0; o->q=0; o->ref_power=0; o->ref_residual_power=0; o->signal_residual_power=0; o->reason=0;
    if(s->bad) {o->reason=XR_BAD_SAMPLE;return XR_INVALID;}
    double n=s->block,mc=s->mc,ms=s->ms,cc=s->cc,ss=s->ss,cs=s->cs,det=cc*ss-cs*cs;
    double ai,aq,bi,bq;
    if(!basis_ok(cc,ss,det) ||
       fit(&s->target,n,mc,ms,cc,ss,cs,det,&ai,&aq,&o->signal_residual_power) ||
       fit(&s->ref,n,mc,ms,cc,ss,cs,det,&bi,&bq,&o->ref_residual_power)) {o->reason=XR_BASIS;return XR_INVALID;}
    double p=bi*bi+bq*bq; o->ref_power=p;
    if(p<s->floor2) {o->reason=XR_WEAK_REF;return XR_INVALID;}
    /* The fitted reference power can round above the configured floor even
       when the independently evaluated amplitude is below it. Use a
       conditioning-scaled engineering margin, without sqrt or extra state.
       If coefficient error is <= e*sqrt(E), then power error is bounded by
       e*(p+E)+e*e*E (2*sqrt(p*E) <= p+E). The estimate e itself is not a
       certified bound, nor does it cover physical sampling-clock errors. */
    double energy=s->ref.xx*PCM_POWER_SCALE/n;
    double e=32.0*DBL_EPSILON*n*((cc+ss)*(cc+ss)/det);
    double guard=e*(p+energy)+e*e*energy+4.0*DBL_EPSILON*p;
    if(!finite(p)||!finite(guard)||p-s->floor2<=guard) {o->reason=XR_RESOLUTION;return XR_INVALID;}
    o->reason=residual_gate(&s->ref,n,bi,bq,o->ref_residual_power,p*s->ref_limit2,guard*s->ref_limit2,XR_REF_RESIDUAL);
    if(o->reason) return XR_INVALID;
    if(s->signal_limit2>0) {
        o->reason=residual_gate(&s->target,n,ai,aq,o->signal_residual_power,p*s->signal_limit2,guard*s->signal_limit2,XR_SIGNAL_RESIDUAL);
        if(o->reason) return XR_INVALID;
    }
    o->i=(ai*bi+aq*bq)/p; o->q=(aq*bi-ai*bq)/p; return XR_VALID;
}
int xr_push(xr_stream *s,uint32_t seq,int ok,int32_t target,int32_t ref,xr_result *o) {
    if(!o) return XR_ERROR;
    o->i=0;o->q=0;o->ref_power=0;o->ref_residual_power=0;o->signal_residual_power=0;o->reason=0;
    if(!s||s->block<8||s->block>65536) return XR_ERROR;
    int gap=0;
    if(s->have_last) {uint32_t d=seq-s->last;if(!d||d>=0x80000000u)return XR_STALE;if(d!=1){clear_block(s);gap=1;}}
    s->last=seq;s->have_last=1;
    if(!ok||target<=-8388608||target>=8388607||ref<=-8388608||ref>=8388607) s->bad=1;
    if(!s->bad) {
        double c=s->c,v=s->s;
        double a=target,b=ref;
        /* Subtract a constant before moment accumulation, improving precision
           for very weak AC signals riding on a large DC offset. */
        if(!s->count){s->target.origin=a;s->ref.origin=b;}
        add(&s->target,a-s->target.origin,c,v); add(&s->ref,b-s->ref.origin,c,v);
        s->c=c*s->wc-v*s->ws;s->s=v*s->wc+c*s->ws;
    }
    if(++s->count<s->block) return gap?XR_GAP:XR_WAIT;
    int status=finish(s,o);clear_block(s);return status;
}

#ifdef XR_BUFFERED_REFINEMENT
/* Optional complete-buffer path. No heap or ownership of acquisition buffers.
 * Direct residual evaluation avoids cancellation of the normal-equation energy.
 * Uses the exact same discrete oscillator recurrence as the streaming core. */
static double absd(double x) { return x<0?-x:x; }
static uint32_t buffered_gate(double energy,double peak,double delta,double limit,
                              double limit_error,double n,uint32_t reason) {
    /* Engineering guard in power units: perturbing a residual by delta changes
       its square by <= 2*peak*delta+delta^2. Not a certified FP interval. */
    double guard=delta*(2*peak+delta)+limit_error+8*DBL_EPSILON*n*peak*peak;
    if(energy>limit && energy-limit>guard) return reason;
    if(energy<=limit && limit-energy>guard) return 0;
    return XR_RESOLUTION;
}
int xr_buffered_evaluate(const xr_stream *s,const int32_t *target,const int32_t *ref,
                         uint32_t n,xr_result *o) {
    if(!o)return XR_ERROR;
    o->i=0;o->q=0;o->ref_power=0;o->ref_residual_power=0;o->signal_residual_power=0;o->reason=0;
    if(!s||!target||!ref||n!=s->block||n<8||n>65536)return XR_ERROR;
    double cc=s->cc,ss=s->ss,cs=s->cs,det=cc*ss-cs*cs;
    if(!basis_ok(cc,ss,det)){o->reason=XR_BASIS;return XR_INVALID;}
    xr_stats a,b;clear_stats(&a);clear_stats(&b);
    a.origin=target[0];b.origin=ref[0];
    double c=1,v=0,ap=0,bp=0;
    for(uint32_t j=0;j<n;j++){
        int32_t x=target[j],y=ref[j];
        if(x<=-8388608||x>=8388607||y<=-8388608||y>=8388607){o->reason=XR_BAD_SAMPLE;return XR_INVALID;}
        double ax=x-a.origin,bx=y-b.origin;
        if(absd(ax)>ap)ap=absd(ax);
        if(absd(bx)>bp)bp=absd(bx);
        add(&a,ax,c,v);add(&b,bx,c,v);
        double nc=c*s->wc-v*s->ws;v=v*s->wc+c*s->ws;c=nc;
    }
    double ai,aq,bi,bq,unused;
    if(fit(&a,n,s->mc,s->ms,cc,ss,cs,det,&ai,&aq,&unused)||
       fit(&b,n,s->mc,s->ms,cc,ss,cs,det,&bi,&bq,&unused)){
        o->reason=XR_BASIS;return XR_INVALID;
    }
    double ma=a.x*PCM_SCALE/n,mb=b.x*PCM_SCALE/n;
    double ea=0,eb=0,pa=0,pb=0;c=1;v=0;
    for(uint32_t j=0;j<n;j++){
        double ac=c-s->mc,as=v-s->ms;
        double ar=(target[j]-a.origin)*PCM_SCALE-ma-ai*ac-aq*as;
        double br=(ref[j]-b.origin)*PCM_SCALE-mb-bi*ac-bq*as;
        ea+=ar*ar;eb+=br*br;
        if(absd(ar)>pa)pa=absd(ar);
        if(absd(br)>pb)pb=absd(br);
        double nc=c*s->wc-v*s->ws;v=v*s->wc+c*s->ws;c=nc;
    }
    o->signal_residual_power=ea/n;o->ref_residual_power=eb/n;
    double p=bi*bi+bq*bq;o->ref_power=p;
    /* Conservative scale for accumulated dot-product and solve errors.
       Conditioning factor penalizes a nearly singular basis. The margin
       qualifies the discrete model only, not an unknown physical clock. */
    double k=(cc+ss)*(cc+ss)/det;
    double eps=16*DBL_EPSILON*n*k;
    double da=eps*(ap*PCM_SCALE+absd(ai)+absd(aq));
    double db=eps*(bp*PCM_SCALE+absd(bi)+absd(bq));
    double pe=2*db*(absd(bi)+absd(bq))+2*db*db;
    if(!finite(p)||!finite(ea)||!finite(eb)||!finite(pe)){o->reason=XR_BASIS;return XR_INVALID;}
    if(p<s->floor2){o->reason=XR_WEAK_REF;return XR_INVALID;}
    if(p-s->floor2<=pe){o->reason=XR_RESOLUTION;return XR_INVALID;}
    o->reason=buffered_gate(eb/n,pb,db,p*s->ref_limit2,pe*s->ref_limit2,n,XR_REF_RESIDUAL);
    if(o->reason)return XR_INVALID;
    if(s->signal_limit2>0 && ap!=0){
        o->reason=buffered_gate(ea/n,pa,da,p*s->signal_limit2,pe*s->signal_limit2,n,XR_SIGNAL_RESIDUAL);
        if(o->reason)return XR_INVALID;
    }
    o->i=(ai*bi+aq*bq)/p;o->q=(aq*bi-ai*bq)/p;return XR_VALID;
}
#endif
