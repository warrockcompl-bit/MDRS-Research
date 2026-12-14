#include "xterra_iq_decimator.h"
/* 49 taps: scipy.signal.firwin(49,35,fs=480,window=('kaiser',5.65)).
 * Frequencies scale with input rate. No heap, no external math functions. */
#ifdef XD_EXPERIMENTAL_SHORT_FIR
/* Remez 41, 0--15 Hz passband, 55--240 Hz stopband, equal weights,
 * fs=480 Hz, normalized to unity DC. Experimental; not default. */
static const double h[XD_DELAY+1u]={
    0.00033858299404649755,0.0014079851185241302,0.0021453563034058566,
    0.0031266931198886488,0.0034335689959605438,0.0026747449882951403,
    0.00034033752251073489,-0.0036581123007254487,-0.0088920427961309955,
    -0.014267504138430833,-0.018099376267652078,-0.018368326607173011,
    -0.013153389160180105,-0.0011500215035032512,0.017862875647713258,
    0.04273388106323902,0.070943233972726796,0.098936863275670764,
    0.1227398226041084,0.13872575714805399,0.14435814003930392};
#else
static const double h[XD_DELAY+1u]={
    -0.00027095155380937473,-0.00044761060463315862,-0.00049361895148540243,
    -0.00023861425530332848,0.00045406530197474027,0.0015990581915577065,
    0.0030103775428085675,0.0042702718693397859,0.0047780638161373347,
    0.0038919432498210685,0.0011464733638893629,-0.0035038331719216467,
    -0.009487942750176925,-0.015546036871338674,-0.019838406043125267,
    -0.020249224482906957,-0.014843092439052146,-0.0023793871713361048,
    0.017243433530209882,0.042741579831279249,0.071489095619860013,
    0.099875260629880697,0.12392118710371902,0.14002927663870002,
    0.14569726321182297};
#endif
static void history(xd_state*s){s->next=0;s->count=0;s->phase=0;}
void xd_reset(xd_state*s){if(s){history(s);s->last=0;s->have_last=0;}}
int xd_init(xd_state*s,uint32_t in,uint32_t out){
    if(!s||!out||in%4u||in/4u!=out)return XD_ERROR;
    s->input_mhz=in;xd_reset(s);return 0;
}
static unsigned inc(unsigned n){return n+1u==XD_TAPS?0u:n+1u;}
static unsigned dec(unsigned n){return n==0?XD_TAPS-1u:n-1u;}
int xd_push(xd_state*s,uint32_t seq,int ok,double i,double q,xd_result*r){
    if(!r)return XD_ERROR;
    r->i=0;r->q=0;r->center_sequence=0;
    if(!s||!s->input_mhz)return XD_ERROR;
    int gap=0;
    if(s->have_last){uint32_t d=seq-s->last;if(!d||d>=UINT32_C(0x80000000))return XD_STALE;if(d!=1){history(s);gap=1;}}
    s->last=seq;s->have_last=1;
    /* Conservative bound far above expected PCM24 ratios; excludes NaN/Inf
       and keeps accumulation finite even for corrupted data. */
    if(!ok||!(i>=-1e12&&i<=1e12&&q>=-1e12&&q<=1e12)){history(s);return XD_INVALID;}
    s->i[s->next]=i;s->q[s->next]=q;s->next=inc(s->next);
    if(s->count<XD_TAPS)++s->count;
    s->phase=(s->phase+1u)&3u;
    if(s->count<XD_TAPS||s->phase)return gap?XD_GAP:XD_WAIT;
    unsigned l=s->next,b=dec(l);double ai=0,aq=0;
    for(unsigned j=0;j<XD_DELAY;j++){
        ai+=h[j]*(s->i[l]+s->i[b]);aq+=h[j]*(s->q[l]+s->q[b]);l=inc(l);b=dec(b);
    }
    r->i=ai+h[XD_DELAY]*s->i[l];r->q=aq+h[XD_DELAY]*s->q[l];r->center_sequence=seq-XD_DELAY;return XD_VALID;
}
