"""Build and inspect a relocatable Cortex-M7 candidate; never create or flash a firmware image."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
SOURCES = ('mis_stream', 'mis_input', 'xterra_ref_stream', 'xterra_ref_pipeline', 'xterra_pcm_ingress')


def verify(buffered=False, qr=False, weighted_qr=False):
    qr = qr or weighted_qr
    sources = SOURCES + (('xterra_qr_stream',) if qr else ())
    tools = {name: shutil.which(name) for name in ('clang', 'ld.lld', 'readelf', 'size')}
    if not all(tools.values()):
        raise RuntimeError('Missing build tools: ' + ', '.join(k for k,v in tools.items() if not v))
    flags = ['--target=arm-none-eabi','-mcpu=cortex-m7','-mfloat-abi=hard','-mfpu=fpv5-d16',
             '-std=c99','-Os','-DMIS_EMBEDDED','-ffreestanding','-fno-builtin','-ffp-contract=off',
             '-Wall','-Wextra','-Werror']
    if buffered: flags.append('-DXR_BUFFERED_REFINEMENT')
    if qr: flags.append('-fno-math-errno')
    if weighted_qr: flags.append('-DXQ_WEIGHTED_ROTATIONS')
    with tempfile.TemporaryDirectory(prefix='mdrs-arm-') as tmp:
        obj = [str(Path(tmp)/(name+'.o')) for name in sources]
        for name,out in zip(sources,obj):
            subprocess.run([tools['clang'],*flags,'-c',str(ROOT/(name+'.c')),'-o',out],check=True)
        elf = str(Path(tmp)/'candidate.o')
        subprocess.run([tools['ld.lld'],'-r',*obj,'-o',elf],check=True)
        symbols = subprocess.check_output([tools['readelf'],'-Ws',elf],text=True)
        undefined = [row.split()[-1] for row in symbols.splitlines() if ' UND ' in row and row.split()[0]!='0:']
        if undefined:
            raise RuntimeError('Unresolved symbols: '+', '.join(undefined))
        sizes = subprocess.check_output([tools['size'],elf],text=True).splitlines()[1].split()
        return {'status':'PASS','scope':'relocatable object only, not executable firmware or hardware test',
                'compiler':subprocess.check_output([tools['clang'],'--version'],text=True).splitlines()[0],
                'sources':list(sources),'flags':flags,'text_bytes_size_tool':int(sizes[0]),
                'data_bytes':int(sizes[1]),'bss_bytes':int(sizes[2]),'undefined_symbols':undefined}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--buffered',action='store_true',help='include optional complete-buffer evaluator')
    p.add_argument('--qr',action='store_true',help='include optional streaming QR evaluator')
    p.add_argument('--weighted-qr',action='store_true',help='include optional square-root-free weighted QR evaluator')
    args=p.parse_args()
    print(json.dumps(verify(args.buffered,args.qr,args.weighted_qr),indent=2))
