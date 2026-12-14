"""Paired host benchmark and named-output hash versus extracted v0.130.
Uses existing drivers; configurable timing repetitions per configuration (ABBA).
No timing in the delta driver; no hardware I/O.
"""
import argparse,csv,io,json,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SOURCES=('xterra_ref_stream','xterra_ref_pipeline','xterra_pcm_ingress','mis_stream','mis_input')

def compare(base, runs=1, layout=1):
    if type(runs) is not int or not 1 <= runs <= 10:
        raise ValueError("runs must be between 1 and 10")
    if layout not in (1,2,3):
        raise ValueError("layout must be 1, 2 or 3")
    result={}
    with tempfile.TemporaryDirectory() as tmp:
        t=Path(tmp);driver=t/'timing.c'
        driver.write_text((ROOT/'xterra_runtime_audit.c').read_text().replace('#define RUNS 5u',f'#define RUNS {runs}u'))
        for cc in ('gcc','clang'):
            exes={};hashes={};rows={'old':[],'new':[]}
            for variant,source in (('old',base),('new',ROOT)):
                for kind,d in (('time',driver),('delta',ROOT/'xterra_runtime_delta_v129.c')):
                    exe=t/f'{cc}-{variant}-{kind}'
                    subprocess.run([cc,'-I'+str(source),'-std=c99','-DMIS_EMBEDDED','-ffp-contract=off','-O2',f'-DAUDIT_LAYOUT={layout}',*[str(source/(s+'.c')) for s in SOURCES],str(d),'-lm','-o',str(exe)],check=True)
                    if kind=='time':exes[variant]=exe
                    else:hashes[variant]=subprocess.check_output([str(exe)],text=True).strip()
            if hashes['old']!=hashes['new']:raise RuntimeError(f'{cc} delta mismatch {hashes}')
            for v in ('old','new','new','old'):
                rows[v].append(list(csv.DictReader(io.StringIO(subprocess.check_output([str(exes[v])],text=True)))))
            def stable(r):return [{k:v for k,v in x.items() if k!='cpu_seconds'} for x in r]
            if not all(stable(r)==stable(rows['old'][0]) for rr in rows.values() for r in rr):raise RuntimeError('timing output mismatch')
            times={v:[sum(float(x['cpu_seconds']) for x in r) for r in rr] for v,rr in rows.items()}
            result[cc]={'differential':hashes,'cpu_seconds':times,'throughput_ratio':sum(times['old'])/sum(times['new']), 'frames_per_variant':2*sum(int(x['frames']) for x in rows['old'][0]),'non_timing_rows_equal':True,'timing_rows':rows,'layout':layout}
            print(cc,hashes,times,result[cc]['throughput_ratio'],flush=True)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('baseline',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--runs',type=int,default=1,choices=range(1,11));p.add_argument('--layout',type=int,default=1,choices=(1,2,3));a=p.parse_args()
    if a.output.exists():p.error('new output path required')
    data=compare(a.baseline.resolve(),a.runs,a.layout)
    with a.output.open('x') as f:json.dump(data,f,indent=2);f.write('\n')
