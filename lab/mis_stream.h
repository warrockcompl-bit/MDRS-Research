#ifndef MDRS_MIS_STREAM_H
#define MDRS_MIS_STREAM_H
#include <stddef.h>
#include <stdint.h>
/* Experimental single-channel DSP; caller owns state. Not Minelab firmware. */
#define MIS_CAPACITY 193u
typedef struct {
    float ring[MIS_CAPACITY];
    float axis_i, axis_q, threshold;
    uint32_t next, count;
} mis_stream;
/* Return 0 on success, -1 for invalid parameters; state unchanged on error. */
int mis_init(mis_stream *s, float axis_i, float axis_q, float threshold);
/* Reset between independent sweeps or after missing/invalid input. */
void mis_reset(mis_stream *s);
/* Return -1 on invalid sample (no state mutation), 0 during startup,
   1 for valid output. score is max abs response of available FIR windows. */
int mis_push(mis_stream *s, float i, float q, float *score, int *alarm);
/* Convenience batch interface for host replay; state continues across calls. */
int mis_block(mis_stream *s, const float *i, const float *q, size_t n,
              float *scores, uint8_t *alarms);
#endif
