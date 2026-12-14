#ifndef MDRS_XTERRA_REF_PIPELINE_H
#define MDRS_XTERRA_REF_PIPELINE_H
#include "xterra_ref_stream.h"
#include "mis_input.h"
/* Experimental pipeline, ratio-unit calibration explicitly supplied by caller.
 * No capture driver, no firmware access, no automatic calibration. */
typedef struct { xr_stream demod; mis_input detector; uint32_t block_sequence; } xr_pipeline;
typedef struct { xr_result ratio; mis_input_result detection; int dsp_status; } xr_pipeline_result;
/* Exact integer millihertz output rate required. Oscillator coefficients MUST
 * correspond to carrier/fs. No rounding or conversion of existing MIS calibration. */
int xr_pipeline_init(xr_pipeline*,uint32_t fs,uint32_t carrier,uint32_t block,double wc,double ws,
                     double floor,double ref_limit,double signal_limit,uint32_t calibration_mhz,float ai,float aq,float threshold);
void xr_pipeline_reset(xr_pipeline*);
/* On XR_GAP, discard both partial ADC block and downstream DSP history.
 * Only XR_VALID/XR_INVALID produce a block result; callers must treat all
 * other statuses as no new result, not as no metal. Result fields cleared on
 * every call with non-null output. Accepted bad frames reset DSP immediately. */
int xr_pipeline_push(xr_pipeline*,uint32_t frame_sequence,int quality_ok,int32_t target,int32_t ref,xr_pipeline_result*);
#endif
