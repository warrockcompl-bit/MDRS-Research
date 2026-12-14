"""Offline compute reduction: scheduled FIRs and zero-DC three-box filters."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from mis_sample_benchmark import load, group, KERNELS, SOILS, DEPTHS, project
from mis_coin_benchmark import threshold
SCHEDULES={'full':(1,1,1),'medium':(1,2,4),'sparse':(1,4,8),'all_sparse':(2,4,8)}

def fir_bank(x):
    return tuple(np.abs(np.convolve(x,k,'valid')) if len(x)>=len(k) else np.empty(0) for k in KERNELS)

def schedule(bank,n,strides,phase=0):
    """Use only scheduled outputs; no holding or future samples."""
    out=np.zeros(n)
    for k,r,step in zip(KERNELS,bank,strides):
        first=(phase-(len(k)-1))%step
        view=out[len(k)-1+first::step]
        np.maximum(view,r[first::step],out=view)
    return out

def box_kernel(width):
    m=width//3
    if m%2==0:m+=1
    wing=(width-m)//2
    if width<3 or width%2!=1 or wing<1:raise ValueError('invalid width')
    a=1/m;b=-1/(2*wing);norm=np.sqrt(m*a*a+2*wing*b*b)
    return wing,m,a/norm,b/norm

def box_response(x,width):
    """Causal O(1) window response from float64 prefix sums."""
    x=np.asarray(x,dtype=float)
    if len(x)<width:return np.empty(0)
    w,m,a,b=box_kernel(width)
    p=np.r_[0.,np.cumsum(x-x[0])]
    mid=p[w+m:len(x)-w+1]-p[w:len(x)-w-m+1]
    total=p[width:]-p[:-width]
    return np.abs((a-b)*mid+b*total)

def box_bank(x):
    out=np.zeros(len(x))
    for k in KERNELS:
        if len(x)>=len(k):np.maximum(out[len(k)-1:],box_response(x,len(k)),out=out[len(k)-1:])
    return out

def run(archive):
    frozen=json.loads(Path(__file__).with_name('mis_sample_v092.json').read_text())
    with archive.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    if sha!=frozen['archive_sha256']:raise ValueError('archive digest mismatch')
    rows=load(archive);result={};pooled={};paired={};delays={}
    scenarios={'nominal':lambda z:z,'gain_120pct':lambda z:z*1.2,'linear_rotation':lambda z:z*np.exp(1j*np.deg2rad(np.linspace(0,3,len(z))))}
    specs={f'{name}/phase{p}':(steps,p) for name,steps in SCHEDULES.items() for p in range(max(steps))}
    for held in SOILS:
        fold=frozen['folds'][held];axis=fold['axis'];limit=fold['operating_points']['0.02']['limits']['projected'];cal=[]
        for s in SOILS:
            if s==held:continue
            for d in DEPTHS:
                cal.extend([z for soil,dep,t,z in rows if soil==s and dep==d and t=='Empty'][1::2])
        assert len(cal)==fold['calibration']
        box_limit=threshold([box_bank(project(z,axis)).max() for z in cal],.02)
        result[held]={'box_limit':box_limit,'frozen_limit':limit,'scenarios':{}}
        for name,transform in scenarios.items():
            counters={};result[held]['scenarios'][name]=counters
            for soil,d,t,z in rows:
                if soil!=held:continue
                x=project(transform(z),axis);bank=fir_bank(x);base=schedule(bank,len(x),(1,1,1));baseline=base>limit
                traces={key:(schedule(bank,len(x),steps,p),limit) for key,(steps,p) in specs.items()}
                traces['box']=(box_bank(x),box_limit)
                g=group(t)
                for key,(r,lim) in traces.items():
                    a=r>lim;hit=bool(a.any());ref=bool(baseline.any())
                    for label in ([g,'coins/'+d] if g=='coins' else [g]):
                        for root in (counters,pooled.setdefault(name,{})):
                            c=root.setdefault(key,{}).setdefault(label,[0,0]);c[0]+=hit;c[1]+=1
                    c=paired.setdefault(name,{}).setdefault(key,{}).setdefault(g,{'lost':0,'new':0,'both':0,'neither':0});c['lost' if ref and not hit else 'new' if hit and not ref else 'both' if hit else 'neither']+=1
                    if g=='coins' and ref and hit:delays.setdefault(name,{}).setdefault(key,[]).append(int(np.flatnonzero(a)[0]-np.flatnonzero(baseline)[0]))
    for g in ('empty','coins','other_metal','wood','rock'):assert pooled['nominal']['full/phase0'][g]==frozen['pooled']['0.02']['projected'][g]
    return {'archive_sha256':sha,'sweeps':len(rows),'scenarios':list(scenarios),'scheduled_variants':len(specs),'folds':result,'pooled':pooled,'paired':paired,'coin_delay_samples':{s:{k:{'n':len(v),'median':float(np.median(v)),'p95':float(np.quantile(v,.95)),'max':max(v),'delayed':sum(x>0 for x in v),'earlier':sum(x<0 for x in v)} for k,v in ks.items()} for s,ks in delays.items()},'average_fir_mac':{k:sum((len(w)+1)/2/s for w,s in zip(KERNELS,steps)) for k,steps in SCHEDULES.items()},'scope':'offline exploratory, scheduled evaluation simulated by masking full FIR output; box float64 prefix-sum prototype; no C99 change'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    r=run(a.archive)
    with a.output.open('x') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
