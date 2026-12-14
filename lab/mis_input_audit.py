"""Host replay of the integration boundary, with frozen v0.92 settings.
Nominal rate token is synthetic and does not identify actual sampling rate.
No vendor device, firmware or new calibration used.
"""
import argparse, ctypes as ct, hashlib, io, json, os, subprocess, zipfile
from pathlib import Path
import h5py
import numpy as np
from native_workspace import native_workspace
from mis_stream_replay import ROOT, NAME, State, build, state, replay

class Input(ct.Structure):
    _fields_=[('dsp',State),('rate_mhz',ct.c_uint32),('last_sequence',ct.c_uint32),('have_sequence',ct.c_uint32)]
class Result(ct.Structure):
    _fields_=[('score',ct.c_float),('alarm',ct.c_uint32),('flags',ct.c_uint32),('missing',ct.c_uint32)]

def adapter(path, *, load=ct.CDLL):
    subprocess.run([os.environ.get('CC','cc'),'-std=c99','-O2','-fPIC','-shared','-Wall','-Wextra','-Werror','-pedantic','-ffp-contract=off','-DMIS_EMBEDDED',str(ROOT/'mis_stream.c'),str(ROOT/'mis_input.c'),'-o',str(path)],check=True)
    lib=load(str(path))
    lib.mis_input_init.argtypes=[ct.POINTER(Input),ct.c_uint32,ct.c_uint32,ct.c_float,ct.c_float,ct.c_float]
    lib.mis_input_init.restype=ct.c_int
    lib.mis_input_push.argtypes=[ct.POINTER(Input),ct.c_uint32,ct.c_int,ct.c_float,ct.c_float,ct.POINTER(Result)]
    lib.mis_input_push.restype=ct.c_int
    return lib

def run_input(lib,z,axis,limit,gap=None):
    s=Input(); r=Result(); assert lib.mis_input_init(ct.byref(s),100000,100000,*axis,limit)==0
    scores=np.zeros(len(z),np.float32); alarms=np.zeros(len(z),np.uint8)
    statuses=np.full(len(z),-2,np.int8); flags=np.zeros(len(z),np.uint8); missing=0
    for n,(i,q) in enumerate(zip(z.real,z.imag)):
        if gap is not None and gap<=n<gap+16: continue
        rc=lib.mis_input_push(ct.byref(s),n,1,float(i),float(q),ct.byref(r))
        assert rc in (2,3)
        statuses[n]=rc; flags[n]=r.flags; missing+=r.missing
        scores[n]=r.score; alarms[n]=r.alarm
    return scores,alarms,statuses,flags,missing

def audit(archive,base,lib):
    frozen=json.loads((ROOT/'mis_sample_v092.json').read_text())
    with archive.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
    if digest!=frozen['archive_sha256']: raise ValueError('archive digest mismatch')
    summary=dict(sha256=digest,sweeps=0,samples=0,score_bit_mismatches=0,alarm_mismatches=0,nominal_status_mismatches=0,gap_trials=0,gap_contract_failures=0,by_target={},host_state_bytes=ct.sizeof(Input),result_bytes=ct.sizeof(Result))
    with zipfile.ZipFile(archive) as arc:
        for name in sorted(arc.namelist()):
            match=NAME.fullmatch(name)
            if not match: raise ValueError(name)
            soil,depth,target=match.groups(); fold=frozen['folds'][soil]; axis=fold['axis'];limit=fold['operating_points']['0.02']['limits']['projected']
            with h5py.File(io.BytesIO(arc.read(name))) as f:
                assert f['data/block1_items'][0]==b'4.77 kHz'
                z=f['data/block1_values'][:,0]
            ref,ref_alarm=replay(base,state(base,axis,limit),z)
            v,a,st,flags,missing=run_input(lib,z,axis,limit)
            summary['sweeps']+=1; summary['samples']+=len(z)
            summary['score_bit_mismatches']+=int(np.count_nonzero(v.view('u4')!=ref.view('u4')))
            summary['alarm_mismatches']+=int(np.count_nonzero(a!=ref_alarm))
            summary['nominal_status_mismatches']+=int(np.count_nonzero(st!=np.where(np.arange(len(z))<48,2,3)))+int(np.count_nonzero(flags))+missing
            # One deterministic mid-sweep transport fault, independent of target labels/alarms.
            g=len(z)//2; v,a,st,flags,missing=run_input(lib,z,axis,limit,g)
            resume=g+16
            after,after_alarm=replay(base,state(base,axis,limit),z[resume:])
            good=(missing==16 and flags[resume]==1 and np.count_nonzero(flags)==1 and
                  np.all(st[g:resume]==-2) and np.all(st[resume:resume+48]==2) and
                  np.all(st[resume+48:]==3) and np.array_equal(v[:g].view('u4'),ref[:g].view('u4')) and
                  np.array_equal(a[:g],ref_alarm[:g]) and np.array_equal(v[resume:].view('u4'),after.view('u4')) and np.array_equal(a[resume:],after_alarm))
            summary['gap_trials']+=1; summary['gap_contract_failures']+=not good
            counts=summary['by_target'].setdefault(target,dict(n=0,nominal_alarm=0,gap_alarm=0,lost=0,gained=0))
            orig=bool(ref_alarm.any()); new=bool(a.any()); counts['n']+=1; counts['nominal_alarm']+=orig; counts['gap_alarm']+=new;counts['lost']+=orig and not new;counts['gained']+=new and not orig
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    with native_workspace() as (d, load):
        r=audit(a.archive,build(d/'ref.so',('-DMIS_EMBEDDED','-ffp-contract=off'), load=load),adapter(d/'adapter.so', load=load))
    with a.output.open('x') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps(r,indent=2))
    if any(r[k] for k in ('score_bit_mismatches','alarm_mismatches','nominal_status_mismatches','gap_contract_failures')):raise SystemExit(1)
if __name__=='__main__':main()
