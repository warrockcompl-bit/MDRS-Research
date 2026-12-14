/* Host CPU microbenchmark, synthetic PCM only, not device performance. */
#include "xterra_qr_stream.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
static double run(int qr,uint32_t n,uint32_t blocks,const int32_t *a,const int32_t *b){
    xr_stream s;xq_stream q;xr_result o;
    double w=6.283185307179586*5000/48000;
    if(qr?xq_init(&q,n,cos(w),sin(w),.01,.1,0):xr_init(&s,n,cos(w),sin(w),.01,.1,0))exit(2);
    uint32_t seq=0,valid=0;double check=0;clock_t begin=clock();
    for(uint32_t k=0;k<blocks;k++)for(uint32_t j=0;j<n;j++){
        int rc=qr?xq_push(&q,seq++,1,a[j],b[j],&o):xr_push(&s,seq++,1,a[j],b[j],&o);
        if(rc==XR_VALID){valid++;check+=o.i+o.q;}
        else if(rc!=XR_WAIT)exit(3);
    }
    double elapsed=(double)(clock()-begin)/CLOCKS_PER_SEC;
    if(valid!=blocks||!isfinite(check)||fabs(check/blocks-.4)>0.001)exit(4);
    return elapsed;
}
int main(void){
    uint32_t lengths[]={8,400,1600,65536};
    /* n=8 requires 2 cycles, so use n=32 for the benchmark carrier. */
    lengths[0]=32;
    printf("state_bytes,%zu,%zu\n",sizeof(xr_stream),sizeof(xq_stream));
    for(unsigned k=0;k<4;k++){
        uint32_t n=lengths[k],blocks=(2097152+n-1)/n;
        int32_t *a=malloc(n*sizeof(*a)),*b=malloc(n*sizeof(*b));if(!a||!b)return 1;
        for(uint32_t j=0;j<n;j++){
            double t=6.283185307179586*5000*j/48000;
            a[j]=(int32_t)llround(8388608*(.2+.12*cos(t)));
            b[j]=(int32_t)llround(8388608*(-.1+.3*cos(t)));
        }
        double x[4];for(unsigned j=0;j<4;j++)x[j]=run(j==1||j==2,n,blocks,a,b);
        printf("%u,%u,%.6f,%.6f,%.6f,%.6f,%.6f\n",n,blocks,x[0],x[1],x[2],x[3],(x[1]+x[2])/(x[0]+x[3]));
        free(a);free(b);
    }
}
