#ifndef MDRS_XTERRA_WEIGHTED_CHAIN_H
#define MDRS_XTERRA_WEIGHTED_CHAIN_H
#include "xterra_weighted_stream.h"
#include "xterra_iq_decimator.h"
/* Optional complete 480/120 Hz experimental chain. The caller must reset
 * any later detection history on GAP or INVALID and on source restart.
 * On VALID the physical center is end_sequence - center_delay_x2/2 in ADC
 * sample intervals (modulo wrap); no fabricated timestamp across gaps. */
typedef struct { xw_state weighted; xd_state decimator; uint32_t block_sequence; } xwc_state;
typedef struct { double i,q; uint32_t end_sequence,center_delay_x2,reason; } xwc_result;
int xwc_init(xwc_state*,uint32_t fs,double wc,double ws,double floor,double ref_limit,double signal_limit);
void xwc_reset(xwc_state*);
int xwc_push(xwc_state*,uint32_t seq,int quality_ok,int32_t target,int32_t ref,xwc_result*);
#endif
