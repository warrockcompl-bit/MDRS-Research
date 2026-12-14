"""Host CPU throughput and compiler-reported ARM stack audit, not device timing."""
import argparse, csv, io, json, os, platform, shutil, statistics, subprocess, tempfile
from pathlib import Path
from verify_arm_pipeline import ROOT, SOURCES


def command(*args):
    return subprocess.check_output(args, text=True)


def audit():
    cc=os.environ.get('CC','cc')
    clang=shutil.which('clang')
    if not clang: raise RuntimeError('clang required')
    sources=[str(ROOT/(s+'.c')) for s in SOURCES]
    common=['-std=c99','-DMIS_EMBEDDED','-ffp-contract=off','-Wall','-Wextra','-Werror']
    with tempfile.TemporaryDirectory(prefix='mdrs-runtime-') as tmp:
        tmp=Path(tmp)
        exe=tmp/'runtime'
        subprocess.run([cc,*common,'-O2',*sources,str(ROOT/'xterra_runtime_audit.c'),'-lm','-o',str(exe)],check=True)
        rows=list(csv.DictReader(io.StringIO(command(str(exe)))))
        if len(rows)!=120: raise RuntimeError('Missing scenarios')
        groups=[]
        for fs in (48000,96000,192000):
            for gap in (0,1):
                r=[v for v in rows if int(v['fs'])==fs and int(v['gap'])==gap]
                if len(r)!=20 or any(int(v['first_valid_block'])!=49 or int(v['full_history_block'])!=193 for v in r): raise RuntimeError('Invalid continuity result')
                speed=[int(v['frames'])/float(v['cpu_seconds']) for v in r]
                groups.append(dict(fs=fs,gap=bool(gap),runs=len(r),median_frames_per_cpu_second=statistics.median(speed),min_frames_per_cpu_second=min(speed)))
        stacks={}
        for opt in ('-Os','-O2'):
            frames={}
            for src in sources:
                obj=tmp/(Path(src).stem+'.o')
                subprocess.run([clang,'--target=arm-none-eabi','-mcpu=cortex-m7','-mfpu=fpv5-d16','-mfloat-abi=hard',*common,opt,'-ffreestanding','-fno-builtin','-fstack-usage','-c',src,'-o',str(obj)],check=True)
                for line in obj.with_suffix('.su').read_text().splitlines():
                    symbol,size,kind=line.split('\t')
                    if kind!='static': raise RuntimeError('Nonstatic stack: '+line)
                    name=symbol.rsplit(':',1)[-1]
                    if name in frames: raise RuntimeError('Duplicate symbol '+name)
                    frames[name]=int(size)
            # Conservative sum across all compiled functions; overestimates actual
            # nested stack; no recursion in these sources. Not ISR/RTOS/caller budget.
            stacks[opt]=dict(frames_bytes=frames,conservative_sum_bytes=sum(frames.values()))
        return dict(scope='synthetic native host throughput and compiler stack reports only; no ARM execution or hardware timing',host=platform.platform(),compiler=command(cc,'--version').splitlines()[0],arm_compiler=command(clang,'--version').splitlines()[0],runs=len(rows),frames=sum(int(r['frames']) for r in rows),groups=groups,first_valid_ms=49/120*1000,full_history_ms=193/120*1000,short_fir_group_delay_ms=24/120*1000,long_fir_group_delay_ms=96/120*1000,stacks=stacks,raw=rows)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    result=audit()
    with a.output.open('x',encoding='utf-8') as f: json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({k:v for k,v in result.items() if k!='raw'},indent=2))
