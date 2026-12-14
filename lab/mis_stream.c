#include "mis_stream.h"
#ifdef MIS_EMBEDDED
/* Freestanding variant: finite float32 input, no libc dependency.
 * Do not compile with fast-math/finite-math-only. */
#include <float.h>
static int mis_finite(float x) { return x >= -FLT_MAX && x <= FLT_MAX; }
static float mis_abs(float x) { return __builtin_fabsf(x); }
static float mis_max(float a, float b) { return a > b ? a : b; }
#define isfinite mis_finite
#define fabsf mis_abs
#define fmaxf mis_max
#else
#include <math.h>
#include <string.h>
#endif

/* Generated from v0.92 normalized symmetric kernels. Half + center. */
static const float k49[25] = {
    -1.6205861419e-01f, -1.6004791017e-01f, -1.5729155870e-01f, -1.5357889800e-01f, -1.4866621976e-01f, -1.4228153191e-01f,
    -1.3413373252e-01f, -1.2392684952e-01f, -1.1137960178e-01f, -9.6249960797e-02f, -7.8363670256e-02f, -5.7644881451e-02f,
    -3.4146286842e-02f, -8.0755104367e-03f, 2.0185822573e-02f, 5.0073842223e-02f, 8.0847961067e-02f, 1.1161205346e-01f,
    1.4135166706e-01f, 1.6898585808e-01f, 1.9343038641e-01f, 2.1366734565e-01f, 2.2881510053e-01f, 2.3819187673e-01f,
    2.4136662512e-01f,
};
static const float k97[49] = {
    -1.1655703431e-01f, -1.1589928963e-01f, -1.1512567530e-01f, -1.1421974487e-01f, -1.1316351255e-01f, -1.1193746087e-01f,
    -1.1052058236e-01f, -1.0889046063e-01f, -1.0702339620e-01f, -1.0489458174e-01f, -1.0247833118e-01f, -9.9748365959e-02f,
    -9.6678160707e-02f, -9.3241349416e-02f, -8.9412191255e-02f, -8.5166093559e-02f, -8.0480187360e-02f, -7.5333948655e-02f,
    -6.9709856286e-02f, -6.3594075041e-02f, -5.6977150268e-02f, -4.9854698276e-02f, -4.2228074918e-02f, -3.4105003278e-02f,
    -2.5500140397e-02f, -1.6435562444e-02f, -6.9411479161e-03f, 2.9451607422e-03f, 1.3177235160e-02f, 2.3700794474e-02f,
    3.4453606960e-02f, 4.5365868943e-02f, 5.6360765816e-02f, 6.7355215197e-02f, 7.8260787149e-02f, 8.8984791025e-02f,
    9.9431513193e-02f, 1.0950358468e-01f, 1.1910345297e-01f, 1.2813492803e-01f, 1.3650476893e-01f, 1.4412427510e-01f,
    1.5091084447e-01f, 1.5678946042e-01f, 1.6169407027e-01f, 1.6556881985e-01f, 1.6836911195e-01f, 1.7006246068e-01f,
    1.7062911873e-01f,
};
static const float k193[97] = {
    -8.3130893090e-02f, -8.2907134944e-02f, -8.2664197194e-02f, -8.2400722784e-02f, -8.2115287201e-02f, -8.1806397844e-02f,
    -8.1472493693e-02f, -8.1111945286e-02f, -8.0723055046e-02f, -8.0304057991e-02f, -7.9853122841e-02f, -7.9368353574e-02f,
    -7.8847791439e-02f, -7.8289417472e-02f, -7.7691155533e-02f, -7.7050875893e-02f, -7.6366399396e-02f, -7.5635502220e-02f,
    -7.4855921254e-02f, -7.4025360118e-02f, -7.3141495824e-02f, -7.2201986105e-02f, -7.1204477415e-02f, -7.0146613599e-02f,
    -6.9026045235e-02f, -6.7840439645e-02f, -6.6587491556e-02f, -6.5264934402e-02f, -6.3870552239e-02f, -6.2402192254e-02f,
    -6.0857777815e-02f, -5.9235322043e-02f, -5.7532941845e-02f, -5.5748872357e-02f, -5.3881481737e-02f, -5.1929286246e-02f,
    -4.9890965536e-02f, -4.7765378074e-02f, -4.5551576610e-02f, -4.3248823603e-02f, -4.0856606510e-02f, -3.8374652835e-02f,
    -3.5802944835e-02f, -3.3141733773e-02f, -3.0391553613e-02f, -2.7553234040e-02f, -2.4627912681e-02f, -2.1617046438e-02f,
    -1.8522421788e-02f, -1.5346163958e-02f, -1.2090744852e-02f, -8.7589896333e-03f, -5.3540818474e-03f, -1.8795669913e-03f,
    1.6606455583e-03f, 5.2622823488e-03f, 8.9207074596e-03f, 1.2630925983e-02f, 1.6387589436e-02f, 2.0185003138e-02f,
    2.4017135613e-02f, 2.7877630001e-02f, 3.1759817522e-02f, 3.5656732958e-02f, 3.9561132156e-02f, 4.3465511494e-02f,
    4.7362129277e-02f, 5.1243028994e-02f, 5.5100064344e-02f, 5.8924925955e-02f, 6.2709169672e-02f, 6.6444246300e-02f,
    7.0121532651e-02f, 7.3732363766e-02f, 7.7268066135e-02f, 8.0719991741e-02f, 8.4079552761e-02f, 8.7338256716e-02f,
    9.0487741884e-02f, 9.3519812761e-02f, 9.6426475376e-02f, 9.9199972232e-02f, 1.0183281667e-01f, 1.0431782645e-01f,
    1.0664815633e-01f, 1.0881732940e-01f, 1.1081926709e-01f, 1.1264831750e-01f, 1.1429928196e-01f, 1.1576743968e-01f,
    1.1704857019e-01f, 1.1813897358e-01f, 1.1903548830e-01f, 1.1973550642e-01f, 1.2023698627e-01f, 1.2053846238e-01f,
    1.2063905259e-01f,
};

int mis_init(mis_stream *s, float ai, float aq, float threshold) {
    if (!s || !isfinite(ai) || !isfinite(aq) || !isfinite(threshold) ||
        threshold < 0.0f || fabsf(ai*ai + aq*aq - 1.0f) > 1e-4f) return -1;
#ifdef MIS_EMBEDDED
    for (unsigned j=0;j<MIS_CAPACITY;++j) s->ring[j]=0.0f;
    s->next=0; s->count=0;
#else
    memset(s, 0, sizeof *s);
#endif
    s->axis_i=ai; s->axis_q=aq; s->threshold=threshold;
    return 0;
}
void mis_reset(mis_stream *s) { if (s) { s->next=0; s->count=0; } }

static unsigned inc(unsigned j) { return j+1u == MIS_CAPACITY ? 0u : j+1u; }
static unsigned dec(unsigned j) { return j == 0u ? MIS_CAPACITY-1u : j-1u; }
static float fir(const mis_stream *s, const float *k, unsigned half) {
    unsigned right=dec(s->next);
#ifdef MIS_EMBEDDED
    unsigned left=s->next+MIS_CAPACITY-(2u*half+1u);
    if (left>=MIS_CAPACITY) left-=MIS_CAPACITY;
#else
    unsigned left=(s->next+MIS_CAPACITY-(2u*half+1u))%MIS_CAPACITY;
#endif
    float sum=0.0f;
#ifdef MIS_CENTERED
    /* Experimental DC cancellation before accumulation. The symmetric
       zero-mean kernel is unchanged; rounding differs from frozen v0.103. */
    const float anchor=s->ring[right];
#define MIS_PAIR(a,b) (((a)-anchor)+((b)-anchor))
#define MIS_CENTER(a) ((a)-anchor)
#else
#define MIS_PAIR(a,b) ((a)+(b))
#define MIS_CENTER(a) (a)
#endif
#ifdef MIS_EMBEDDED
    /* Process contiguous spans until either pointer wraps; retain exact
       accumulation order. No modulo or wrap checks in the inner loop. */
    unsigned j=0;
    while(j<half) {
        unsigned span=half-j;
        if (span>MIS_CAPACITY-left) span=MIS_CAPACITY-left;
        if (span>right+1u) span=right+1u;
        for(unsigned n=0;n<span;++n)
            sum += k[j+n]*MIS_PAIR(s->ring[left+n],s->ring[right-n]);
        j+=span;
        left+=span;
        if(left==MIS_CAPACITY) left=0;
        right=span==right+1u ? MIS_CAPACITY-1u : right-span;
    }
#else
    for (unsigned j=0;j<half;++j) {
        sum += k[j]*MIS_PAIR(s->ring[left],s->ring[right]);
        left=inc(left); right=dec(right);
    }
#endif
    return sum+k[half]*MIS_CENTER(s->ring[left]);
#undef MIS_PAIR
#undef MIS_CENTER
}
int mis_push(mis_stream *s, float i, float q, float *score, int *alarm) {
    if (!s || !score || !alarm || !isfinite(i) || !isfinite(q)) return -1;
    float v=s->axis_i*i+s->axis_q*q;
    /* Reject unreasonable magnitude to avoid overflowing the FIR sums. */
    if (!isfinite(v) || fabsf(v)>1e30f) return -1;
    s->ring[s->next]=v; s->next=inc(s->next);
    if(s->count<MIS_CAPACITY) ++s->count;
    *score=0; *alarm=0;
    if(s->count<49u) return 0;
    *score=fabsf(fir(s,k49,24));
    if(s->count>=97u) *score=fmaxf(*score,fabsf(fir(s,k97,48)));
    if(s->count>=193u) *score=fmaxf(*score,fabsf(fir(s,k193,96)));
    *alarm=*score>s->threshold;
    return 1;
}
int mis_block(mis_stream *s, const float *i, const float *q, size_t n,
              float *scores, uint8_t *alarms) {
    if(!s || (!i && n) || (!q && n) || (!scores && n) || (!alarms && n)) return -1;
    for(size_t j=0;j<n;++j) {
        int alarm;
        if(mis_push(s,i[j],q[j],&scores[j],&alarm)<0) return -1;
        alarms[j]=(uint8_t)alarm;
    }
    return 0;
}
