#ifndef MDRS_XTERRA_IQ_DECIMATOR_H
#define MDRS_XTERRA_IQ_DECIMATOR_H
#include <stdint.h>
/* Experimental 4:1 causal anti-alias filter for already demodulated I/Q.
 * Independent of the stock firmware and default pipeline. Rates in millihertz.
 * Filter delay = XD_DELAY input intervals; caller must qualify calibration and
 * account for demodulation delay, FIR warmup, gaps and downstream reset.
 * Call once for each short-block result, including invalid results. */
#ifdef XD_EXPERIMENTAL_SHORT_FIR
/* All translation units must use the same flag; state ABI changes. */
#define XD_TAPS 41u
#else
#define XD_TAPS 49u
#endif
#define XD_DELAY ((XD_TAPS-1u)/2u)
typedef struct { double i[XD_TAPS],q[XD_TAPS]; uint32_t next,count,phase,last,have_last,input_mhz; } xd_state;
typedef struct { double i,q; uint32_t center_sequence; } xd_result;
enum { XD_ERROR=-1, XD_WAIT=0, XD_VALID=1, XD_INVALID=2, XD_STALE=3, XD_GAP=4 };
int xd_init(xd_state*,uint32_t input_mhz,uint32_t output_mhz);
void xd_reset(xd_state*);
/* Gap consumes the new sample if valid, invalid consumes sequence and resets
 * history. Ignore stale samples without mutation. No output across gaps.
 * On GAP/INVALID reset downstream history immediately. */
int xd_push(xd_state*,uint32_t sequence,int quality_ok,double i,double q,xd_result*);
#endif
