#!/usr/bin/env python3
"""Offline comparison of the supplied Nokta generations; never executes vendor code."""
import argparse, json, struct, zipfile
from pathlib import Path
from analyze import nokta, sha
from package_inventory import inventory, compare
from nokta_audit import cabinet, extract_cab, cil_body
from nokta_identity import metadata
from updater_pe import PE
from deep_pe import resources, signature

FAMILIES = {
    'simplex_plus': ('enc-simplex-system-2v78.zip', '_F5812D49A20350DA87D24F0CAD7EC4C8'),
    'simplex_ultra': ('enc-simplex-system-application-ultra-pro-v7-01.zip', '_C0D0465A5BC976FBEC1D49FD1B95ED17'),
    'score': ('score-update-tool-v1-6-6-win.zip', 'Score_Update_Tool.exe'),
    'legend': ('the-legend-update-tool-v2-1-2-win.zip', 'The_Legend_Update_Tool.exe'),
}
METHODS = ('Get_Header','SendData','ReadBinFile','Check_Headers','CheckConfiguration','PendIDRequest','CheckSimplexConfiguration')
MARKERS = ('https://source.noktadetectors.com/', '_score_customer_softwares/available_softwares_SCORE.txt', '_the_legend_customer_softwares/available_softwares_THE_LEGEND.txt', 'valid_program_versions_win.txt', 'download_finished(QNetworkReply*)', 'Hardware version is incompatible', 'Model is incompatible', 'Software size is incompatible', 'prepare_data_for_flying_softwares(QByteArray received_data, int data_length)', 'QSerialPort')


def scan_known_envelopes(data):
    """Search the observed 0x9221 layout, using explicit plausibility filters.
    Not a generic firmware finder; compressed or different formats are excluded.
    """
    count=0; offsets=[]; p=0
    while (i:=data.find(b'\x21\x92',p))>=0:
        p=i+2; count+=1
        if i+32>len(data): continue
        _,size,crop,model,unit,rev,major,minor=struct.unpack_from('<HII5H',data,i)
        if 0<size<=len(data)-i-32 and all(v<100 for v in (model,unit,rev,major,minor)):
            offsets.append(i)
    return {'magic_occurrences':count,'plausible_header_offsets':offsets}


def unique_member(z,basename):
    matches=[i for i in z.infolist() if Path(i.filename).name==basename and not i.is_dir()]
    if len(matches)!=1: raise ValueError('expected exactly one '+basename)
    if matches[0].file_size>128*1024**2: raise ValueError('member too large')
    return z.read(matches[0])


def simple(path,member):
    with zipfile.ZipFile(path) as z:
        msi=unique_member(z,'DetectorUpdateSetup.msi')
        images=[{'name':i.filename,'records':nokta(z.read(i))} for i in z.infolist() if i.filename.lower().endswith('.bin') and not i.filename.startswith('__MACOSX/')]
        data,items=extract_cab(cabinet(msi)[0],member)
    pe=PE(data); fields,methods=metadata(data,pe)
    return {'images':images,'updater_sha256':sha(data),'updater_bytes':len(data),'field_count':len(fields),'method_count':len(methods),'header_fields':[v for v in fields.values() if v.startswith('Header_')],'methods':{name:{'bytes':len(body),'sha256':sha(body)} for name,rva in methods if name in METHODS and rva for body in [cil_body(data,pe,rva)]},'cabinet_entries':items}


def native(path,member):
    with zipfile.ZipFile(path) as z: data=unique_member(z,member)
    pe=PE(data)
    return {'updater_sha256':sha(data),'updater_bytes':len(data),'machine':hex(pe.machine),'clr_directory':pe.directory(14),'sections':pe.sections,'imports':pe.imports(),'exports':pe.exports(),'resources':resources(pe),'signature':signature(pe),'known_envelope_scan':scan_known_envelopes(data),'literal_offsets':{m:data.find(m.encode()) for m in MARKERS}}


def run(root):
    packs={k:inventory(root/v[0]) for k,v in FAMILIES.items()}
    simple_reports={k:simple(root/v[0],v[1]) for k,v in FAMILIES.items() if k.startswith('simplex')}
    native_reports={k:native(root/v[0],v[1]) for k,v in FAMILIES.items() if not k.startswith('simplex')}
    a,b=simple_reports.values(); x,y=native_reports.values()
    duplicates={}
    for k in ('score','legend'):
        p=root/FAMILIES[k][0]; q=p.with_name(p.stem+' (1).zip')
        if q.exists():
            dup=inventory(q);duplicates[k]={'sha256':dup['sha256'],'identical':dup['sha256']==packs[k]['sha256']}
    return {'packages':packs,'duplicate_checks':duplicates,'simplex':simple_reports,'native':native_reports,'comparison':{'simplex_shared_cabinet_hashes':len({v['sha256'] for v in a['cabinet_entries']} & {v['sha256'] for v in b['cabinet_entries']}),'score_legend_zip':compare(packs['score'],packs['legend']),'identical_native_imports':x['imports']==y['imports'],'identical_native_exports':x['exports']==y['exports'],'identical_nonempty_native_sections':[s['name'] for s in x['sections'] if s['raw_size'] and any(t['name']==s['name'] and t['sha256']==s['sha256'] for t in y['sections'])]},'scope':'Read-only static inspection; no device, execution, download or firmware recovery. Literal references do not prove network requests. Known-envelope scan cannot exclude compressed or different formats. Authenticode chain/timestamp not verified.'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('-o',type=Path,required=True);a=p.parse_args();a.o.write_text(json.dumps(run(a.root),indent=2)+'\n',encoding='utf-8')
