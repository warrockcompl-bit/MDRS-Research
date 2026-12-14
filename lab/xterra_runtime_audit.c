/* Host-only runtime/continuity audit. Synthetic words; no hardware I/O. */
#include "xterra_pcm_ingress.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#define MAX_BLOCK 1600u
#define BLOCKS 600u
#define RUNS 5u
#ifndef AUDIT_LAYOUT
#define AUDIT_LAYOUT XI_HIGH24_ZERO
#endif
static uint32_t encode_word(int32_t x){
    uint32_t u=(uint32_t)x;
    if(AUDIT_LAYOUT==XI_HIGH24_ZERO)return u<<8;
    if(AUDIT_LAYOUT==XI_LOW24_ZERO)return u&0xffffffu;
    return u;
}
static uint32_t a[MAX_BLOCK], hit[MAX_BLOCK], b[MAX_BLOCK];
static int run(uint32_t fs, uint32_t f, int gap, unsigned *first, unsigned *full, unsigned *alarms, double *seconds) {
    uint32_t n=fs/120u;
    double w=6.2831853071795864769*f/fs;
    xi_ingress state; xi_result r;
    if(n>MAX_BLOCK || xi_init(&state, AUDIT_LAYOUT, 0, fs,f,n,cos(w),sin(w),.05,.1,0,120000,1,0,.02)) return 1;
    for(uint32_t j=0;j<n;++j){
        /* Block reset is intentional: repeatable coherent synthetic input, not a physical clock model. */
        a[j]=encode_word((int32_t)lrint(8388608.0*(.1*cos(w*j)+.04*sin(w*j))));
        hit[j]=encode_word((int32_t)lrint(8388608.0*(.3*cos(w*j)+.04*sin(w*j))));
        b[j]=encode_word((int32_t)lrint(8388608.0*.3*cos(w*j)));
    }
    *first=0; *full=0; *alarms=0;
    clock_t start=clock();
    if(start==(clock_t)-1) return 2;
    for(uint32_t k=0;k<BLOCKS;++k){
        const uint32_t *target=((k>=205u&&k<225u)||(k>=455u&&k<475u))?hit:a;
        for(uint32_t j=0;j<n;++j){
            uint32_t seq=k*n+j+(gap && k>=250u?1u:0u);
            int rc=xi_push(&state,seq,1,target[j],b[j],&r);
            int expected=j==n-1?XR_VALID:(gap&&k==250u&&j==0?XR_GAP:XR_WAIT);
            if(rc!=expected) return 3;
            if(j==n-1){
                unsigned age=gap&&k>=250u?k-249u:k+1u;
                int expected_dsp=age<49u?MIS_INPUT_WARMUP:MIS_INPUT_VALID;
                if(r.block.dsp_status!=expected_dsp || state.pipeline.detector.dsp.count!=(age<193u?age:193u)) return 4;
                if(age==49u) *first=age;
                if(age==193u) *full=age;
                *alarms+=r.block.detection.alarm;
            } else if(r.block.dsp_status!=MIS_INPUT_IGNORED || r.block.detection.alarm) return 5;
        }
    }
    clock_t end=clock(); if(end==(clock_t)-1||end<=start) return 6;
    *seconds=(double)(end-start)/CLOCKS_PER_SEC;
    return *first==49u&&*full==193u&&*alarms>0?0:7;
}
int main(void){
    const uint32_t rates[]={48000u,96000u,192000u}, carriers[]={5000u,8000u,10000u,15000u};
    printf("fs,carrier,gap,run,frames,cpu_seconds,first_valid_block,full_history_block,alarm_blocks\n");
    for(unsigned i=0;i<3;++i)for(unsigned j=0;j<4;++j)for(int gap=0;gap<2;++gap)for(unsigned rep=0;rep<RUNS;++rep){
        unsigned first,full,alarms;double t;int rc=run(rates[i],carriers[j],gap,&first,&full,&alarms,&t);
        if(rc){fprintf(stderr,"audit failure %d at %u/%u gap=%d\n",rc,rates[i],carriers[j],gap);return rc;}
        printf("%u,%u,%d,%u,%u,%.9f,%u,%u,%u\n",rates[i],carriers[j],gap,rep,BLOCKS*(rates[i]/120u),t,first,full,alarms);
    }
    return 0;
}
