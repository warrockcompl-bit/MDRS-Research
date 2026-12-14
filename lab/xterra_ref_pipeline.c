#include "xterra_ref_pipeline.h"
int xr_pipeline_init(xr_pipeline *p,uint32_t fs,uint32_t carrier,uint32_t block,double wc,double ws,
                     double floor,double rl,double sl,uint32_t cal,float ai,float aq,float threshold) {
    if(!p||!fs||fs>192000||!carrier||carrier>=fs||2u*carrier>=fs||block<8||block>65536||
       (double)block*carrier<2.0*fs||fs*1000u%block||fs*1000u/block!=cal) return -1;
    /* Independently check coefficient provenance against exact nominal metadata.
       Polynomial is evaluated only at initialization, not in the sample loop. */
    double t=6.2831853071795864769*(double)carrier/fs,ct=1,st=t,tc=1,ts=t;
    for(unsigned k=1;k<=12;k++){tc*=-t*t/((2.0*k)*(2.0*k-1));ts*=-t*t/((2.0*k)*(2.0*k+1));ct+=tc;st+=ts;}
    double dc=wc-ct,ds=ws-st;
    if(!(dc>=-1e-12&&dc<=1e-12&&ds>=-1e-12&&ds<=1e-12)) return -1;
    /* Validate before mutating existing state; no copies of initialized DSP history. */
    xr_stream tmp;
    if(xr_init(&tmp,block,wc,ws,floor,rl,sl)) return -1;
    if(mis_input_init(&p->detector,cal,fs*1000u/block,ai,aq,threshold)) return -1;
    /* Copy only validated configuration, then reset history. A whole-struct
       assignment can introduce an external __aeabi_memcpy8 on Cortex-M7. */
    p->demod.block=tmp.block; p->demod.wc=tmp.wc; p->demod.ws=tmp.ws;
    p->demod.floor2=tmp.floor2; p->demod.ref_limit2=tmp.ref_limit2;
    p->demod.signal_limit2=tmp.signal_limit2;
    p->demod.mc=tmp.mc;p->demod.ms=tmp.ms;p->demod.cc=tmp.cc;
    p->demod.ss=tmp.ss;p->demod.cs=tmp.cs;
    xr_reset(&p->demod);
    p->block_sequence=0;return 0;
}
void xr_pipeline_reset(xr_pipeline *p){if(p){xr_reset(&p->demod);mis_input_reset(&p->detector);p->block_sequence=0;}}
int xr_pipeline_push(xr_pipeline *p,uint32_t seq,int ok,int32_t a,int32_t b,xr_pipeline_result *r){
    if(!r)return XR_ERROR;
    if(!p||!p->detector.rate_mhz){
        r->ratio.i=0;r->ratio.q=0;r->ratio.ref_power=0;
        r->ratio.ref_residual_power=0;r->ratio.signal_residual_power=0;r->ratio.reason=0;
        r->detection.score=0;r->detection.alarm=0;r->detection.flags=0;r->detection.missing=0;
        r->dsp_status=MIS_INPUT_IGNORED;return XR_ERROR;
    }
    /* xr_push always clears ratio; mis_input_push always clears detection.
       Only non-block statuses need a separate detection clear here. */
    int rc=xr_push(&p->demod,seq,ok,a,b,&r->ratio);
    if(rc==XR_GAP){mis_input_reset(&p->detector);p->block_sequence=0;}
    /* Direct callers must get the same immediate reset as PCM ingress.
       Stale/duplicate frames never mutate history. */
    if((rc==XR_WAIT||rc==XR_GAP) && p->demod.bad)
        mis_input_reset(&p->detector);
    if(rc==XR_VALID||rc==XR_INVALID){
        r->dsp_status=mis_input_push(&p->detector,p->block_sequence++,rc==XR_VALID,(float)r->ratio.i,(float)r->ratio.q,&r->detection);
    } else {
        r->detection.score=0;r->detection.alarm=0;r->detection.flags=0;r->detection.missing=0;
        r->dsp_status=MIS_INPUT_IGNORED;
    }
    return rc;
}
