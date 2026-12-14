/* Host-only differential audit against v0.128. Deterministic synthetic data;
 * FNV-1a over named output fields, not padding. Never a firmware image. */
#include "xterra_pcm_ingress.h"
#include <stdio.h>
#include <math.h>
#include <string.h>
static uint32_t rnd=381u;
static uint32_t rng(void){rnd=rnd*1664525u+1013904223u;return rnd;}
/* Hash fields, not unspecified struct padding. */
static uint64_t h=UINT64_C(14695981039346656037);
static void bytes(const void *p,size_t n){const unsigned char *b=p;while(n--){h^=*b++;h*=UINT64_C(1099511628211);}}
#define HASH(x) bytes(&(x),sizeof(x))
int main(void){unsigned long frames=0,blocks=0;for(unsigned r=0;r<3;r++)for(unsigned f=0;f<4;f++)for(unsigned mode=1;mode<=3;mode++)for(unsigned slot=0;slot<2;slot++){
  unsigned fs=48000u<<r,carrier=(unsigned[]){5000,8000,10000,15000}[f],n=fs/120;double w=6.2831853071795864769*carrier/fs;
  xi_ingress s;xi_result o;if(xi_init(&s,mode,slot,fs,carrier,n,cos(w),sin(w),.05,.1,.4,120000,1,0,.02))return 1;
  uint32_t seq=0xfffff000u;
  for(unsigned j=0;j<260*n;j++){double t=w*j;double amp=(j/n>100&&j/n<130)?.3:.1;
    int32_t a=(int32_t)lrint(8388608*(amp*cos(t)+.04*sin(t)+.1))+(int32_t)(rng()%100),b=(int32_t)lrint(8388608*.3*cos(t))+(int32_t)(rng()%100);
    if(slot){int32_t x=a;a=b;b=x;}uint32_t aa=(uint32_t)a,bb=(uint32_t)b;
    if(mode==1){aa<<=8;bb<<=8;}else if(mode==2){aa&=0xffffff;bb&=0xffffff;}
    if(j==210*n+2)seq+=2;
    if(j==230*n+6)seq--;
    if(j==240*n+3)xi_fault(&s);
    memset(&o,0xa5,sizeof(o));int rc=xi_push(&s,seq++,j!=200*n+5,aa,bb,&o);frames++;blocks+=rc==XR_VALID||rc==XR_INVALID;
    HASH(rc);HASH(o.flags);HASH(o.block.dsp_status);HASH(o.block.ratio.i);HASH(o.block.ratio.q);HASH(o.block.ratio.ref_power);HASH(o.block.ratio.ref_residual_power);HASH(o.block.ratio.signal_residual_power);HASH(o.block.ratio.reason);HASH(o.block.detection.score);HASH(o.block.detection.alarm);HASH(o.block.detection.flags);HASH(o.block.detection.missing);
  }}printf("%lu frames %lu blocks %016llx\n",frames,blocks,(unsigned long long)h);return 0;}
