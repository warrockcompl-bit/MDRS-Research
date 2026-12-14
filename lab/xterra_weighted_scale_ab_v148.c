#include "xterra_weighted_stream.h"
#include "xterra_iq_decimator.h"
#include <stdio.h>
#include <math.h>
#include <time.h>
#include <string.h>
#include <stdlib.h>
int old_init(xw_state*,uint32_t,double,double,double,double,double);
void old_reset(xw_state*);
int old_push(xw_state*,uint32_t,int,int32_t,int32_t,xr_result*);
#define N 96000u
#define REPS 60u
static int32_t a[N],b[N];
static volatile double sink;
static void run(unsigned fs,int old){
 double w=6.283185307179586*5123.4/fs; xw_state s; xd_state d; xr_result r; xd_result o;
 int (*push)(xw_state*,uint32_t,int,int32_t,int32_t,xr_result*)=old?old_push:xw_push;
 void (*reset)(xw_state*)=old?old_reset:xw_reset;
 if((old?old_init:xw_init)(&s,fs,cos(w),sin(w),1e-5,.01,0)||xd_init(&d,480000,120000))exit(1);
 unsigned count=0,invalid=0; double sum=0; clock_t t=clock();
 for(unsigned k=0;k<REPS;k++){reset(&s);xd_reset(&d);uint32_t blk=0;for(unsigned j=0;j<N;j++){int rc=push(&s,j,1,a[j],b[j],&r);if(rc==XR_VALID){if(xd_push(&d,blk++,1,r.i,r.q,&o)==XD_VALID){sum+=o.i;count++;}}else if(rc==XR_INVALID){invalid++;xd_reset(&d);}}}
 sink=sum;printf("%u %s %.9f %u %u %.17g\n",fs,old?"old":"new",(double)(clock()-t)/CLOCKS_PER_SEC,count,invalid,sum);
}
int main(void){for(unsigned fs=48000;fs<=96000;fs*=2){double w=6.283185307179586*5123.4/fs;for(unsigned j=0;j<N;j++){double t=w*j;a[j]=(int32_t)lrint(8388608*(.4+.006*cos(t)+.004*sin(t)));b[j]=(int32_t)lrint(8388608*(-.4+.3*cos(t)));}for(unsigned k=0;k<5;k++){run(fs,k%2);run(fs,1-k%2);}}return 0;}
