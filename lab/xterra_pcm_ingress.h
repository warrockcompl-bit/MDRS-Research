#ifndef MDRS_XTERRA_PCM_INGRESS_H
#define MDRS_XTERRA_PCM_INGRESS_H
#include "xterra_ref_pipeline.h"
/* Explicit post-receiver memory layout, NOT a decoder of I2S/LJ wire timing.
 * No DMA, register access, autodetection, or device-specific driver. */
enum { XI_HIGH24_ZERO=1, XI_LOW24_ZERO=2, XI_LOW24_SIGN=3 };
enum { XI_FRAME_FAULT=1u, XI_TAINTED=2u, XI_BLOCK_RESULT=4u };
typedef struct { xr_pipeline pipeline; uint32_t layout, target_slot; } xi_ingress;
typedef struct { xr_pipeline_result block; uint32_t flags; } xi_result;
/* Strict padding conventions. On error the sample output is unchanged. */
int xi_decode(uint32_t layout,uint32_t word,int32_t *sample);
int xi_init(xi_ingress*,uint32_t layout,uint32_t target_slot,uint32_t fs,uint32_t carrier,uint32_t block,
            double wc,double ws,double floor,double rl,double sl,uint32_t cal,float ai,float aq,float threshold);
/* Explicitly notify source restart/overrun even when no frame is available. */
void xi_fault(xi_ingress*);
/* Always initializes result when non-null, including WAIT/STALE/GAP/ERROR.
 * FRAME_FAULT is immediate for accepted bad frames; TAINTED until block end.
 * BLOCK_RESULT means the block struct has a fresh result; only DSP VALID
 * means a new detection decision. A stale frame cannot change filter history.
 * Caller guarantees coherent, stable CPU-owned input words and genuine sequence. */
int xi_push(xi_ingress*,uint32_t seq,int quality_ok,uint32_t w0,uint32_t w1,xi_result*);
#endif
