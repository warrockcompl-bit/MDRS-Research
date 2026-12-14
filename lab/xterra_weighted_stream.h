#ifndef MDRS_XTERRA_WEIGHTED_STREAM_H
#define MDRS_XTERRA_WEIGHTED_STREAM_H
#include "xterra_ref_stream.h"
/* Optional experimental order-3 weighted LS, PCM24 -> 480 Hz ratio.
 * No heap or device I/O. A downstream xd_state must reset on GAP/INVALID,
 * and receive only fresh XR_VALID outputs using a separate block counter.
 * Sequence modulo 2^32; stale input never mutates state. First result at
 * segment start + 3*hop samples; center is end minus 3*(hop-1)/2 samples.
 * No ABI persistence; single producer; strict FP (no fast-math). */
typedef struct {
    double wc,ws,c,s,floor2,rl2,sl2,origin_a,origin_b;
    double pending[3][13];
    uint32_t hop,pos,slot,blocks,last,have_last,started;
} xw_state;
int xw_init(xw_state*,uint32_t fs,double wc,double ws,double floor,double ref_limit,double signal_limit);
void xw_reset(xw_state*);
int xw_push(xw_state*,uint32_t seq,int quality_ok,int32_t target,int32_t ref,xr_result*);
#endif
