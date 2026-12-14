/* Host-only benchmark, input generation outside timed region. */
#include "xterra_weighted_stream.h"
#include "xterra_iq_decimator.h"
#include <time.h>
#include <math.h>
#include <stdio.h>
#define N 96000u
#define REPS 60u
static int32_t a[N],b[N];
static volatile double sink;
static double run(unsigned fs,int weighted){
    unsigned hop=fs/480;double w=6.283185307179586*5123.4/fs;xr_stream s;xw_state q;xd_state d;
    if(xr_init(&s,hop,cos(w),sin(w),1e-5,.01,0)||xw_init(&q,fs,cos(w),sin(w),1e-5,.01,0)||xd_init(&d,480000,120000))return -1;
    clock_t t=clock();unsigned count=0,invalid=0;double sum=0;uint32_t blk=0;xr_result o;xd_result r;
    for(unsigned k=0;k<REPS;k++){
        xr_reset(&s);xw_reset(&q);xd_reset(&d);blk=0;
        for(unsigned j=0;j<N;j++){
            int rc=weighted?xw_push(&q,j,1,a[j],b[j],&o):xr_push(&s,j,1,a[j],b[j],&o);
            if(rc==XR_VALID){if(xd_push(&d,blk++,1,o.i,o.q,&r)==XD_VALID){sum+=r.i;count++;}}
            else if(rc==XR_INVALID){invalid++;xd_reset(&d);}
        }
    }
    double sec=(double)(clock()-t)/CLOCKS_PER_SEC;sink=sum;printf("%u %s %.9f %u %u %.9g\n",fs,weighted?"weighted":"short",sec,count,invalid,sum);return sec;
}
int main(void){printf("states %zu %zu %zu\n",sizeof(xr_stream),sizeof(xw_state),sizeof(xd_state));for(unsigned fs=48000;fs<=96000;fs*=2){double w=6.283185307179586*5123.4/fs;for(unsigned j=0;j<N;j++){double t=w*j;a[j]=(int32_t)lrint(8388608*(.4+.006*cos(t)+.004*sin(t)));b[j]=(int32_t)lrint(8388608*(-.4+.3*cos(t)));}for(unsigned k=0;k<3;k++){if(run(fs,k%2)<0||run(fs,1-k%2)<0)return 1;}}return 0;}
