"""Reproduce the synthetic residual delta and paired native timing against v0.129.
Usage: python xterra_residual_audit_v130.py /path/to/extracted/MDRS-v0.129 --output fresh.json
No device I/O; baseline files are not modified (run Python with -B in workers).
"""
import argparse
import csv
import io
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
SOURCES = ('xterra_ref_stream','xterra_ref_pipeline','xterra_pcm_ingress','mis_stream','mis_input')


def residual_cases(source, compiler):
    sys.path.insert(0, str(source))
    from test_xterra_ref_stream import build, init, feed
    from xterra_adc_bridge import Demodulator, SCALE
    import ctypes as ct
    rows = []
    with tempfile.TemporaryDirectory() as t:
        lib = build(Path(t)/'stream.so', compiler)
        for fs,f,n in ((48000,5000,400),(96000,8000,800),(192000,15000,1600),
                       (192000,15000,65536),(192000,95900,400),(192000,6,65536)):
            for amp,dc,phase in ((.1,.8,.3),(.3,-.2,.7),(.7,.1,0)):
                x = [round(SCALE*(dc+amp*math.cos(math.tau*((j*f)%fs)/fs+phase))) for j in range(n)]
                d = Demodulator(fs,f,n).fit(x,0)
                rel = d['residual_rms']/math.hypot(d['i'],d['q'])
                for factor in (.5,2,10000):
                    rc,r = feed(lib,init(lib,fs,f,n,floor=.01,rl=rel*factor),x,x)
                    rows.append(dict(fs=fs,f=f,n=n,amp=amp,dc=dc,phase=phase,factor=factor,
                                     relative=rel,rc=rc,reason=r.reason,
                                     c_relative=math.sqrt(r.ref_residual_power/r.ref_power)))
        s=init(lib);w=math.tau*5000/48000
        under=[lib.xr_init(ct.byref(s),400,math.cos(w),math.sin(w),.05,rl,sl)
               for rl,sl in ((1e-200,0),(.1,1e-200))]
    return dict(cases=rows,underflow_init=under,summary=dict(
        false_accepts=sum(x['factor']<1 and x['rc']==1 for x in rows),
        tight_above_oracle_accepted=sum(x['factor']==2 and x['rc']==1 for x in rows),
        wide_accepted=sum(x['factor']==10000 and x['rc']==1 for x in rows),
        resolution=sum(x['reason']==6 for x in rows)))


def compare(base):
    result={}
    with tempfile.TemporaryDirectory() as t:
        for cc in ('gcc','clang'):
            data={};exe={};hashes={}
            for variant,source in (('old',base),('new',ROOT)):
                data[variant]=json.loads(subprocess.check_output(
                    [sys.executable,'-B',str(__file__),'--worker',str(source),cc],text=True))
                for kind,driver in (('audit','xterra_runtime_audit.c'),('delta','xterra_runtime_delta_v129.c')):
                    dest=Path(t)/f'{cc}-{variant}-{kind}'
                    subprocess.run([cc,'-I'+str(source),'-std=c99','-DMIS_EMBEDDED','-ffp-contract=off','-O2',
                                    *[str(source/(s+'.c')) for s in SOURCES],str(source/driver),'-lm','-o',str(dest)],check=True)
                    if kind=='audit':exe[variant]=dest
                    else:hashes[variant]=subprocess.check_output([str(dest)],text=True).strip()
            if hashes['old']!=hashes['new']:raise RuntimeError('ordinary differential mismatch')
            rows={v:[] for v in exe}; times={v:[] for v in exe}
            for v in ('old','new','new','old','new','old','old','new'):
                r=list(csv.DictReader(io.StringIO(subprocess.check_output([str(exe[v])],text=True))))
                rows[v].append(r);times[v].append(sum(float(x['cpu_seconds']) for x in r))
            ref=[{k:v for k,v in x.items() if k!='cpu_seconds'} for x in rows['old'][0]]
            if not all([{k:v for k,v in x.items() if k!='cpu_seconds'} for x in r]==ref for rr in rows.values() for r in rr):
                raise RuntimeError('runtime decision mismatch')
            result[cc]=dict(compiler=subprocess.check_output([cc,'--version'],text=True).splitlines()[0],
                residual=data,cpu_seconds=times,throughput_ratio=sum(times['old'])/sum(times['new']),
                frames_per_variant=sum(int(x['frames']) for x in ref)*4,non_timing_rows_equal=True,
                differential=hashes,timing_rows=rows)
    return result


if __name__=='__main__':
    if len(sys.argv)==4 and sys.argv[1]=='--worker':
        print(json.dumps(residual_cases(Path(sys.argv[2]).resolve(),sys.argv[3])))
    else:
        p=argparse.ArgumentParser(description=__doc__);p.add_argument('baseline',type=Path)
        p.add_argument('--output',type=Path,required=True);a=p.parse_args()
        if a.output.exists():p.error('new output path required')
        report=compare(a.baseline.resolve())
        with a.output.open('x',encoding='utf-8') as f:json.dump(report,f,indent=2);f.write('\n')
