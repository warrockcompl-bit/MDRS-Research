#ifndef MDRS_XTERRA_REF_STREAM_H
#define MDRS_XTERRA_REF_STREAM_H
#include <stdint.h>
/* Offline/embedded experimental numerical core. No acquisition or device I/O.
 * Caller supplies cos/sin(2*pi*carrier/fs), from validated capture metadata.
 * Both samples are simultaneous signed PCM24, with independently established roles.
 * Ratio is dimensionless; MIS calibration cannot be reused. Single producer. */
/* Internal moments in PCM counts (xx in counts squared), not full-scale units. */
typedef struct { double x,xx,xc,xs,origin; } xr_stats;
typedef struct {
    double wc,ws,floor2,ref_limit2,signal_limit2;
    double c,s;
    double mc,ms,cc,ss,cs; /* immutable centered basis; valid after init */
    xr_stats target,ref;
    uint32_t block,count,last,have_last,bad;
} xr_stream;
typedef struct { double i,q,ref_power,ref_residual_power,signal_residual_power; uint32_t reason; } xr_result;
enum { XR_WAIT=0, XR_VALID=1, XR_INVALID=2, XR_STALE=3, XR_GAP=4, XR_ERROR=-1 };
enum { XR_BAD_SAMPLE=1, XR_BASIS=2, XR_WEAK_REF=3, XR_REF_RESIDUAL=4, XR_SIGNAL_RESIDUAL=5, XR_RESOLUTION=6 };
/* signal_limit=0 disables optional signal residual / reference amplitude gate.
 * Positive limits whose square underflows to zero are rejected. XR_RESOLUTION
 * means a residual or reference-floor decision is too close to the numerical margin;
 * it is an invalid block, not proof of contamination or of a clean channel.
 * init validates unit oscillator and approximately at least two nominal cycles for the supplied
 * block (caller validates exact rate/carrier metadata) and rejects an ill-conditioned
 * discrete basis before mutating state. Init costs O(block), not in the frame loop.
 * Cached basis assumes fixed coefficients and a consistent FP environment.
 * Do not mutate configuration or serialize/restore state across versions.
 * Ill-conditioned fits also fail closed at runtime. */
int xr_init(xr_stream*,uint32_t block,double wc,double ws,double floor,double ref_limit,double signal_limit);
void xr_reset(xr_stream*);
/* Sequence modulo 2^32; forward gap discards partial block and accepts new frame.
 * Invalid frames poison current block. Stale frames do not change state. Result
 * cleared on every call with non-null output; fresh block only on XR_VALID/XR_INVALID.
 * Reset explicitly on source restart. */
int xr_push(xr_stream*,uint32_t seq,int quality_ok,int32_t target,int32_t ref,xr_result*);
#ifdef XR_BUFFERED_REFINEMENT
/* Optional two-pass complete-block evaluation, independent of streaming history.
 * Both caller-owned buffers contain n simultaneous signed PCM24 samples and
 * remain immutable for the call; output must not overlap buffers or state.
 * Caller guarantees contiguous valid acquisition.
 * No gap metadata, no downstream DSP state mutation, no automatic promotion.
 * More accurate direct residual with a non-certified conservative FP margin.
 * Compile with XR_BUFFERED_REFINEMENT to enable; default stream unchanged. */
int xr_buffered_evaluate(const xr_stream*,const int32_t*,const int32_t*,uint32_t n,xr_result*);
#endif
#endif
