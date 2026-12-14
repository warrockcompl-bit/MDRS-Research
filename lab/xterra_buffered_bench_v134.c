/* Host-only synthetic microbenchmark of complete-block evaluator vs xr_push.
 * Caller-owned buffers are generated before timing. No device I/O. */
#include "xterra_ref_stream.h"
#include <math.h>
#include <stdio.h>
#include <time.h>
static int32_t a[65536],b[65536];
static volatile double sink;
static double run(xr_stream *s,uint32_t n,unsigned repeats,int buffered){
    xr_result o;clock_t start=clock();
    for(unsigned k=0;k<repeats;k++){
        int rc;
        if(buffered)rc=xr_buffered_evaluate(s,a,b,n,&o);
        else {
            xr_reset(s);
            for(uint32_t j=0;j<n;j++)rc=xr_push(s,j,1,a[j],b[j],&o);
        }
        if(rc!=XR_VALID||o.reason||fabs(o.i-1.0/3)>1e-5)return -1;
        sink+=o.i+o.ref_residual_power;
    }
    return (double)(clock()-start)/CLOCKS_PER_SEC;
}
int main(void){
    const unsigned lengths[]={8,400,1600,65536};
    puts("block,frames_per_run,stream1,buffered1,buffered2,stream2");
    for(unsigned j=0;j<4;j++){
        uint32_t n=lengths[j];unsigned repeats=16000000u/n;
        double w=6.2831853071795864769*15000/48000;
        xr_stream s;if(xr_init(&s,n,cos(w),sin(w),.05,.1,0))return 1;
        for(uint32_t k=0;k<n;k++){a[k]=(int32_t)lrint(8388608*(.1*cos(w*k)+.05*sin(w*k)));b[k]=(int32_t)lrint(8388608*.3*cos(w*k));}
        double t1=run(&s,n,repeats,0),t2=run(&s,n,repeats,1),t3=run(&s,n,repeats,1),t4=run(&s,n,repeats,0);
        if(t1<=0||t2<=0||t3<=0||t4<=0)return 2;
        printf("%u,%u,%.9f,%.9f,%.9f,%.9f\n",n,n*repeats,t1,t2,t3,t4);
    }
    return 0;
}
