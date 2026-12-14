#include "mis_input.h"
int mis_input_init(mis_input *s, uint32_t calibrated_mhz, uint32_t source_mhz,
                   float ai, float aq, float threshold) {
    if (!s || !calibrated_mhz || calibrated_mhz != source_mhz) return -1;
    if (mis_init(&s->dsp, ai, aq, threshold)) return -1;
    s->rate_mhz=source_mhz; s->last_sequence=0; s->have_sequence=0;
    return 0;
}
void mis_input_reset(mis_input *s) {
    if (s) { mis_reset(&s->dsp); s->have_sequence=0; s->last_sequence=0; }
}
mis_input_status mis_input_push(mis_input *s, uint32_t sequence,
                               int quality_ok, float i, float q,
                               mis_input_result *out) {
    if (!out) return MIS_INPUT_ERROR;
    out->score=0; out->alarm=0; out->flags=0; out->missing=0;
    if (!s || !s->rate_mhz) return MIS_INPUT_ERROR;
    if (s->have_sequence) {
        uint32_t delta=sequence-s->last_sequence;
        if (!delta || delta>=UINT32_C(0x80000000)) {
            out->flags=MIS_INPUT_STALE; return MIS_INPUT_IGNORED;
        }
        if (delta>1u) {
            out->flags=MIS_INPUT_GAP; out->missing=delta-1u;
            mis_reset(&s->dsp);
        }
    }
    s->last_sequence=sequence; s->have_sequence=1;
    int alarm=0;
    int rc=quality_ok ? mis_push(&s->dsp,i,q,&out->score,&alarm) : -1;
    if (rc<0) {
        mis_reset(&s->dsp); out->flags|=MIS_INPUT_BAD; out->score=0;
        return MIS_INPUT_INVALID;
    }
    if (!rc) return MIS_INPUT_WARMUP;
    out->alarm=(uint32_t)alarm;
    return MIS_INPUT_VALID;
}
