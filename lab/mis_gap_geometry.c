/* Host diagnostic only. Include frozen implementation to inspect exact FIR windows
 * without modifying the production DSP or duplicating coefficients. */
#include "mis_stream.c"
int mis_alarm_window_bounds(const float *i,const float *q,size_t n,float ai,float aq,float threshold,int32_t *first,int32_t *last_start){
    if(!i||!q||!first||!last_start||n>INT32_MAX)return -1;
    mis_stream s;if(mis_init(&s,ai,aq,threshold))return -1;
    *first=-1;*last_start=-1;
    for(size_t t=0;t<n;++t){
        float score;int alarm;int rc=mis_push(&s,i[t],q[t],&score,&alarm);
        if(rc<0)return -1;
        if(!alarm)continue;
        if(*first<0)*first=(int32_t)t;
        /* Shortest alarming window at this index has latest start. */
        unsigned len=0;
        if(s.count>=49u && fabsf(fir(&s,k49,24))>threshold)len=49u;
        else if(s.count>=97u && fabsf(fir(&s,k97,48))>threshold)len=97u;
        else if(s.count>=193u && fabsf(fir(&s,k193,96))>threshold)len=193u;
        if(!len)return -1;
        int32_t start=(int32_t)t-(int32_t)len+1;
        if(start>*last_start)*last_start=start;
    }
    return 0;
}
