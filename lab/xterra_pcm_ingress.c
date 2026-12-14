#include "xterra_pcm_ingress.h"
static int layout_ok(uint32_t l){return l>=XI_HIGH24_ZERO&&l<=XI_LOW24_SIGN;}
int xi_decode(uint32_t l,uint32_t w,int32_t *out){
    if(!out||!layout_ok(l))return -1;
    uint32_t u;
    if(l==XI_HIGH24_ZERO){if(w&255u)return -1;u=w>>8;}
    else {u=w&0xffffffu;uint32_t expected=(l==XI_LOW24_SIGN && (u&0x800000u))?255u:0u;
          if((w>>24)!=expected)return -1;}
    /* Avoid implementation-defined conversion from unsigned negative values. */
    *out=(int32_t)u-((u&0x800000u)?16777216:0);return 0;
}
int xi_init(xi_ingress *s,uint32_t l,uint32_t slot,uint32_t fs,uint32_t carrier,uint32_t n,
            double wc,double ws,double floor,double rl,double sl,uint32_t cal,float ai,float aq,float threshold){
    if(!s||!layout_ok(l)||slot>1)return -1;
    if(xr_pipeline_init(&s->pipeline,fs,carrier,n,wc,ws,floor,rl,sl,cal,ai,aq,threshold))return -1;
    s->layout=l;s->target_slot=slot;return 0;
}
void xi_fault(xi_ingress *s){if(s&&layout_ok(s->layout)&&s->pipeline.detector.rate_mhz)xr_pipeline_reset(&s->pipeline);}
static void clear(xi_result *r){
    r->flags=0;r->block.dsp_status=MIS_INPUT_IGNORED;
    r->block.ratio.i=0;r->block.ratio.q=0;r->block.ratio.ref_power=0;
    r->block.ratio.ref_residual_power=0;r->block.ratio.signal_residual_power=0;r->block.ratio.reason=0;
    r->block.detection.score=0;r->block.detection.alarm=0;r->block.detection.flags=0;r->block.detection.missing=0;
}
int xi_push(xi_ingress *s,uint32_t seq,int quality_ok,uint32_t w0,uint32_t w1,xi_result *r){
    if(!r)return XR_ERROR;
    if(!s||!layout_ok(s->layout)||s->target_slot>1||!s->pipeline.detector.rate_mhz){clear(r);return XR_ERROR;}
    /* The pipeline owns initialization of every block-result field. */
    r->flags=0;
    int32_t a=0,b=0;
    /* Decode a synchronous pair with a single layout dispatch. Keep the
       public single-word decoder for callers and preserve strict padding. */
    int ok=0;
    if(quality_ok){
        uint32_t u0,u1;
        if(s->layout==XI_HIGH24_ZERO){
            ok=((w0|w1)&255u)==0;u0=w0>>8;u1=w1>>8;
        } else {
            u0=w0&0xffffffu;u1=w1&0xffffffu;
            if(s->layout==XI_LOW24_ZERO)ok=((w0|w1)>>24)==0;
            else ok=(w0>>24)==((u0&0x800000u)?255u:0u) &&
                    (w1>>24)==((u1&0x800000u)?255u:0u);
        }
        a=(int32_t)(u0^0x800000u)-8388608;
        b=(int32_t)(u1^0x800000u)-8388608;
    }
    if(a<=-8388608||a>=8388607||b<=-8388608||b>=8388607)ok=0;
    int rc=xr_pipeline_push(&s->pipeline,seq,ok,s->target_slot?b:a,s->target_slot?a:b,&r->block);
    if(rc==XR_STALE||rc==XR_ERROR)return rc;
    if(!ok)r->flags|=XI_FRAME_FAULT;
    if(s->pipeline.demod.bad|| (rc==XR_INVALID && r->block.ratio.reason==XR_BAD_SAMPLE))r->flags|=XI_TAINTED;
    if(rc==XR_VALID||rc==XR_INVALID)r->flags|=XI_BLOCK_RESULT;
    return rc;
}
