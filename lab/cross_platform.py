#!/usr/bin/env python3
"""Compare observed component roles across Minelab product families, read-only."""
import argparse, collections, itertools, json
from pathlib import Path
from compare import collect, metrics
from analyze import sha

ROLES = {'MLBBTMTRCP01':'control','MLBBPPS2CPM1':'control','MLBBPPS2CPM2':'control','MLBBTMTRGLA1':'cpuapp','MLBBPPS2GLA1':'cpuapp','MLBBTMTRGLN1':'cpunet','MLBBPPS2GLN1':'cpunet'}

def cross(paths):
    items=[x for p in paths for x in collect(p)]
    pairs=[]
    for a,b in itertools.combinations(items,2):
        ia,ib=a[0].removeprefix('minelab:'),b[0].removeprefix('minelab:')
        if ia not in ROLES or ROLES[ia]!=ROLES.get(ib) or ia==ib: continue
        pairs.append({'role':ROLES[ia],'id_a':ia,'id_b':ib,'label_a':a[2]['label'],'label_b':b[2]['label'],**metrics(a[3],b[3])})
    return {'notes':'Roles inferred from observed IDs and labels, not evidence of compatibility. Comparisons use encoded bytes.', 'pairs':pairs}

def patch_summary(path):
    data=path.read_bytes(); lines=data.decode('utf-8').splitlines(); files=[]; current=None; hunk=False
    for line in lines:
        if line.startswith('diff --git '):
            current={'path':line.split(' b/',1)[1],'added':[],'removed':[],'hunks':0}; files.append(current);hunk=False
        elif line.startswith('@@ '):
            if current is None: raise ValueError('hunk without file')
            current['hunks']+=1;hunk=True
        elif hunk and line.startswith('+'): current['added'].append(line[1:])
        elif hunk and line.startswith('-'): current['removed'].append(line[1:])
    for f in files:
        a=f.pop('added'); b=f.pop('removed'); ac=collections.Counter(x.rstrip() for x in a);bc=collections.Counter(x.rstrip() for x in b)
        f.update(added=len(a),removed=len(b),trailing_whitespace_equivalent=sum((ac&bc).values()),nonmatching_added=list((ac-bc).elements()),nonmatching_removed=list((bc-ac).elements()))
    return {'file':path.name,'sha256':sha(data),'bytes':len(data),'files':files,'notes':'Line multiset comparison after trimming trailing whitespace; not a semantic equivalence proof.'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('files',nargs='+',type=Path);p.add_argument('--patch',type=Path);p.add_argument('-o',type=Path);a=p.parse_args();r=cross(a.files)
    if a.patch:r['patch']=patch_summary(a.patch)
    out=json.dumps(r,indent=2)+'\n'
    if a.o:a.o.write_text(out,encoding='utf-8')
    else:print(out,end='')
