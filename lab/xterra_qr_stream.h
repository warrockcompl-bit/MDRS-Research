#ifndef MDRS_XTERRA_QR_STREAM_H
#define MDRS_XTERRA_QR_STREAM_H
#include "xterra_ref_stream.h"
/* Experimental streaming least squares, independent of detector pipeline.
 * Same sequence and sample quality contract as xr_push. No external sample buffer.
 * Not ABI-compatible with xr_stream; initialize before use.
 * XQ_WEIGHTED_ROTATIONS changes the internal representation (not size);
 * never restore raw state across builds using different rotation methods. */
typedef struct {
    double wc,ws,floor2,ref_limit2,signal_limit2,conditioning;
    double c,s,origin[2],peak[2],energy[2];
    double r[3][5]; /* triangular basis and two RHS; weighted build stores D on diagonal */
    uint32_t block,count,last,have_last,bad;
} xq_stream;
int xq_init(xq_stream*,uint32_t,double,double,double,double,double);
void xq_reset(xq_stream*);
int xq_push(xq_stream*,uint32_t,int,int32_t,int32_t,xr_result*);
#endif
