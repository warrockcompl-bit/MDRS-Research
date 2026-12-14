#include "xterra_weighted_chain.h"
void xwc_reset(xwc_state*s){if(s){xw_reset(&s->weighted);xd_reset(&s->decimator);s->block_sequence=0;}}
int xwc_init(xwc_state*s,uint32_t fs,double wc,double ws,double floor,double rl,double sl){
    if(!s||xw_init(&s->weighted,fs,wc,ws,floor,rl,sl))return XR_ERROR;
    if(xd_init(&s->decimator,480000,120000))return XR_ERROR;
    s->block_sequence=0;return 0;
}
int xwc_push(xwc_state*s,uint32_t seq,int ok,int32_t target,int32_t ref,xwc_result*out){
    if(!out)return XR_ERROR;
    out->i=0;out->q=0;out->end_sequence=0;out->center_delay_x2=0;out->reason=0;
    if(!s)return XR_ERROR;
    xr_result r;int rc=xw_push(&s->weighted,seq,ok,target,ref,&r);
    if(rc==XR_GAP||rc==XR_INVALID){xd_reset(&s->decimator);s->block_sequence=0;out->reason=r.reason;return rc;}
    if(rc!=XR_VALID)return rc;
    xd_result d;int dc=xd_push(&s->decimator,s->block_sequence++,1,r.i,r.q,&d);
    if(dc==XD_VALID){out->i=d.i;out->q=d.q;out->end_sequence=seq;out->center_delay_x2=(2u*XD_DELAY+3u)*s->weighted.hop-3u;return XR_VALID;}
    if(dc==XD_WAIT)return XR_WAIT;
    xd_reset(&s->decimator);s->block_sequence=0;out->reason=XR_RESOLUTION;return dc==XD_ERROR?XR_ERROR:XR_INVALID;
}
