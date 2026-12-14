#include "mis_input.h"
#include <assert.h>
#include <math.h>
#include <string.h>
#include <stdio.h>
static mis_input s;
static mis_input_result r;
static void init(void) {assert(!mis_input_init(&s,100000,100000,1,0,.1f));}
static int push(uint32_t n,int ok,float i) {return mis_input_push(&s,n,ok,i,0,&r);}
int main(void) {
    init(); unsigned tests=0;
    mis_input before=s;
    assert(mis_input_init(&s,100000,90000,1,0,.1f)==-1);
    assert(mis_input_init(&s,0,0,1,0,.1f)==-1);
    assert(mis_input_init(&s,100000,100000,0,0,.1f)==-1);
    assert(!memcmp(&s,&before,sizeof s)); ++tests;
    for(uint32_t n=0;n<49;++n) { assert(push(n,1,0)==(n<48?2:3)); } ++tests;
    before=s; assert(push(48,1,100)==0 && r.flags==MIS_INPUT_STALE && !r.alarm && !r.score);
    assert(!memcmp(&s,&before,sizeof s)); assert(push(47,1,100)==0); assert(!memcmp(&s,&before,sizeof s)); ++tests;
    assert(push(51,1,0)==2 && r.flags==MIS_INPUT_GAP && r.missing==2 && !r.alarm);
    for(uint32_t n=52;n<100;++n) { assert(push(n,1,0)==(n<99?2:3)); } ++tests;
    assert(push(100,0,0)==1 && r.flags==MIS_INPUT_BAD && !r.alarm);
    for(uint32_t n=101;n<=149;++n) { assert(push(n,1,0)==(n<149?2:3)); } ++tests;
    assert(push(152,1,NAN)==1 && r.flags==(MIS_INPUT_GAP|MIS_INPUT_BAD) && r.missing==2); ++tests;
    assert(push(153,1,INFINITY)==1 && r.flags==MIS_INPUT_BAD); ++tests;
    mis_input_reset(&s); assert(push(UINT32_MAX,1,0)==2); assert(push(0,1,0)==2 && !r.flags); ++tests;
    assert(push(UINT32_C(0x80000000),1,0)==0 && r.flags==MIS_INPUT_STALE); ++tests;
    mis_input_reset(&s); assert(push(9,1,0)==2 && !r.flags); ++tests;
    assert(mis_input_push(NULL,0,1,0,0,&r)==MIS_INPUT_ERROR);
    assert(mis_input_push(&s,0,1,0,0,NULL)==MIS_INPUT_ERROR); ++tests;
    /* Check exact scores/alarms and independent caller-owned state. */
    init(); mis_stream ref; assert(!mis_init(&ref,1,0,.1f));
    for(uint32_t n=0;n<1000;++n) {
        float v=(float)(n%31)/31, score; int alarm;
        int rc=mis_push(&ref,v,0,&score,&alarm);
        assert(push(n,1,v)==(rc?3:2)); assert(r.score==score && r.alarm==(uint32_t)alarm);
    } ++tests;
    printf("%u integration checks PASS; state=%zu result=%zu\n",tests,sizeof s,sizeof r);
    return 0;
}
