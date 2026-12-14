#ifndef MDRS_MIS_INPUT_H
#define MDRS_MIS_INPUT_H
#include "mis_stream.h"
/* Integration boundary, not a Minelab protocol. One producer; no concurrent calls.
 * Rates are explicitly supplied nominal millihertz, not inferred from the carrier.
 * A matching rate is necessary but not sufficient for calibration validity. */
typedef enum {
    MIS_INPUT_ERROR=-1, MIS_INPUT_IGNORED=0, MIS_INPUT_INVALID=1,
    MIS_INPUT_WARMUP=2, MIS_INPUT_VALID=3
} mis_input_status;
enum { MIS_INPUT_GAP=1u, MIS_INPUT_BAD=2u, MIS_INPUT_STALE=4u };
typedef struct {
    mis_stream dsp;
    uint32_t rate_mhz, last_sequence, have_sequence;
} mis_input;
typedef struct { float score; uint32_t alarm, flags, missing; } mis_input_result;
/* Explicit calibrated and source rate must be nonzero and equal. No auto-resampling.
 * On failure, existing state is preserved. */
int mis_input_init(mis_input *s, uint32_t calibrated_mhz, uint32_t source_mhz,
                   float axis_i, float axis_q, float threshold);
/* Discard history before a new session/clock epoch. Preserve calibration. */
void mis_input_reset(mis_input *s);
/* Sequence counts input samples, including invalid samples, modulo 2^32.
 * quality_ok is supplied by the acquisition layer (e.g. no clipping/overrun).
 * Stale/duplicate samples are ignored; jumps of >=2^31 are ambiguous/stale.
 * Forward gaps reset DSP before accepting current sample. Invalid samples
 * consume sequence and reset DSP. All non-null output fields are cleared before validation; score and alarm
 * are zero unless status VALID.
 * Caller must initialize before use, and explicitly reset on source restart or sequence epoch change. */
mis_input_status mis_input_push(mis_input *s, uint32_t sequence,
                               int quality_ok, float i, float q,
                               mis_input_result *out);
#endif
