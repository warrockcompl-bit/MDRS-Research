/* Host diagnostic only; frozen FIR, exact minimum number of isolated missing
 * samples to intersect every alarming window. Not a deployment algorithm. */
#include "mis_stream.c"
int mis_minimum_drops(const float *i,const float *q,size_t n,float ai,float aq,float threshold,
                      int32_t *points,size_t capacity,size_t *used) {
    if(!i||!q||!points||!used||n>INT32_MAX)return -1;
    mis_stream s;if(mis_init(&s,ai,aq,threshold))return -1;
    *used=0;int32_t previous=-1;
    for(size_t t=0;t<n;++t){
        float score;int alarm;
        if(mis_push(&s,i[t],q[t],&score,&alarm)<0)return -1;
        if(!alarm)continue;
        unsigned len=0;
        if(s.count>=49u && fabsf(fir(&s,k49,24))>threshold)len=49u;
        else if(s.count>=97u && fabsf(fir(&s,k97,48))>threshold)len=97u;
        else if(s.count>=193u && fabsf(fir(&s,k193,96))>threshold)len=193u;
        if(!len)return -1;
        /* Shortest alarming window at this end is contained in the others. */
        int32_t start=(int32_t)t-(int32_t)len+1;
        if(start>previous){
            if(*used>=capacity)return -1;
            previous=(int32_t)t;points[(*used)++]=previous;
        }
    }
    return 0;
}
