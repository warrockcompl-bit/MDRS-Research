"""Audit optional freestanding stream variant; no detector communication."""
import argparse, hashlib, io, json, os, re, shutil, statistics, subprocess, time, zipfile
from pathlib import Path
import h5py
import numpy as np
from native_workspace import native_workspace
from mis_stream_replay import ROOT, NAME, build, state, replay

def command(*args):
    return subprocess.check_output(args, text=True, stderr=subprocess.STDOUT)

def arm_audit(directory):
    clang=shutil.which('clang')
    if not clang: raise RuntimeError('clang not found')
    objdump=shutil.which('llvm-objdump') or str(Path(clang).with_name('llvm-objdump'))
    results={}
    for cpu,fpu in [('cortex-m7','fpv5-sp-d16'),('cortex-m4','fpv4-sp-d16')]:
        for opt in ['-O2','-Os']:
            out=directory/(cpu+opt+'.o')
            args=[clang,'--target=arm-none-eabi','-mcpu='+cpu,'-mthumb','-mfpu='+fpu,'-mfloat-abi=hard','-ffreestanding','-fno-builtin','-ffp-contract=off','-DMIS_EMBEDDED',opt,'-std=c99','-Wall','-Wextra','-Werror','-fstack-usage','-c',str(ROOT/'mis_stream.c'),'-o',str(out)]
            subprocess.run(args,check=True)
            sym=command('readelf','-Ws',str(out)); sections=command('readelf','-SW',str(out)); attrs=command('readelf','-A',str(out)); asm=command(objdump,'-d','--mcpu='+cpu,str(out))
            undefined=[line.split()[-1] for line in sym.splitlines() if ' UND ' in line and line.split()[0]!='0:']
            sec={m.group(1):int(m.group(2),16) for m in re.finditer(r'\[\s*\d+\]\s+(\S+)\s+\S+\s+[0-9a-f]+\s+[0-9a-f]+\s+([0-9a-f]+)',sections)}
            stack={line.split('\t')[0].split(':')[-1]:int(line.split('\t')[1]) for line in out.with_suffix('.su').read_text().splitlines()}
            fp=len(re.findall(r'\bv(?:add|mul|sub|abs|cmp|cmpe|mla|fma)\.f32\b',asm))
            if undefined or not fp or 'VFP registers' not in attrs: raise RuntimeError((undefined,fp,attrs))
            results[cpu+opt]={'text_bytes':sec['.text'],'rodata_bytes':sec.get('.rodata',0),'unwind_bytes':sec.get('.ARM.exidx',0),'undefined_symbols':undefined,'stack_frames_bytes':stack,'static_fp_instructions':fp,'attributes':attrs}
    return {'compiler':command(clang,'--version').splitlines()[0],'variants':results}

def measured_parity(archive,baseline,candidate):
    frozen=json.loads((ROOT/'mis_sample_v092.json').read_text())
    with archive.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
    if digest!=frozen['archive_sha256']: raise ValueError('MIS2019 digest mismatch')
    samples=sweeps=alarm_diff=score_diff=0; maxdiff=0.; minimum_margin=float('inf')
    with zipfile.ZipFile(archive) as arc:
        for name in sorted(arc.namelist()):
            m=NAME.fullmatch(name)
            if not m: raise ValueError(name)
            fold=frozen['folds'][m.group(1)];axis=fold['axis'];limit=fold['operating_points']['0.02']['limits']['projected']
            with h5py.File(io.BytesIO(arc.read(name))) as f:
                assert f['data/block1_items'][0]==b'4.77 kHz'
                z=f['data/block1_values'][:,0]
            a,b=replay(baseline,state(baseline,axis,limit),z);c,d=replay(candidate,state(candidate,axis,limit),z)
            samples+=len(z);sweeps+=1;alarm_diff+=int(np.count_nonzero(b!=d));score_diff+=int(np.count_nonzero(a.view('u4')!=c.view('u4')));maxdiff=max(maxdiff,float(np.max(np.abs(a-c))))
            minimum_margin=min(minimum_margin,float(np.min(np.abs(a.astype('f8')-np.float32(limit)))))
    return dict(sha256=digest,sweeps=sweeps,samples=samples,alarm_mismatches=alarm_diff,bitwise_score_mismatches=score_diff,max_score_difference=maxdiff,min_sample_threshold_margin=minimum_margin)

def benchmark(baseline,candidate):
    rng=np.random.default_rng(103);z=rng.normal(size=250000)+1j*rng.normal(size=250000)
    timings=[[],[]]
    for j in range(9):
        for k in ([0,1] if j%2==0 else [1,0]):
            lib=[baseline,candidate][k];s=state(lib,[.6,.8],1.0)
            t=time.perf_counter();replay(lib,s,z);elapsed=time.perf_counter()-t
            if j: timings[k].append(elapsed)
    return {'scope':'host only, includes array conversion and allocations; not MCU cycles','samples_per_run':len(z),'runs':8,'baseline_median_s':statistics.median(timings[0]),'candidate_median_s':statistics.median(timings[1]),'baseline_s':timings[0],'candidate_s':timings[1]}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    with native_workspace() as (d, load):
        base=build(d/'base.so',('-ffp-contract=off',), load=load);candidate=build(d/'embedded.so',('-DMIS_EMBEDDED','-ffp-contract=off','-ffreestanding','-fno-builtin'), load=load)
        result={'arm':arm_audit(d),'host_compiler':command(os.environ.get('CC','cc'),'--version').splitlines()[0],'parity':measured_parity(a.archive,base,candidate),'host_benchmark':benchmark(base,candidate)}
    with a.output.open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({k:v for k,v in result.items() if k!='arm'},indent=2))
    if result['parity']['alarm_mismatches'] or result['parity']['bitwise_score_mismatches']:raise SystemExit(1)
if __name__=='__main__':main()
