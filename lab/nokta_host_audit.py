"""Read-only inventory of Nokta host dependencies; no port or process access."""
import argparse,json,re,struct,zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from analyze import sha
from nokta_audit import UPDATER_SHA,cabinet,extract_cab,cil_body
from nokta_identity import metadata
from updater_pe import PE

INF_MEMBERS=('_C8D76FA73EDB46E39B93288032BB52B3','_EEF120B0F8E94478831ABCFDE3E461F4')
CONFIG='_B3CD2336CC3AFAB8723666BD15BCD472'
METHODS={
'Check_FTDI_Installed':'772327e93f954630c47e792d3dbcf4403552b314d3e05b5a459402a5a81bbd88',
'Check_Silab_Installed':'7419ee4eecfd5b7afec9943417886e521a03f450d94673ac684c29fc4c71345f',
'Kill_Active_Driver_Process':'0cfb4f8800224f4bdd9a14d8a621b3d95a0d60f45d69898a7bcf712f0734c1f5',
'MainForm_Shown':'b4faaafc4ae2a596b583cf2947184514410f07768424f2ec89bceb4d3bfae9f4',
'PendErase':'dac198b89f5eeac81e62498294fe23ecfa7e0f95d198b9e8dd3593f8e2b62fd4',
'PendAck':'08ec36cec00a71af24ee3f71395ee36b80acdc1f266fca55f55424d2540ecc85',
'ButtonProceed_Click':'7703377c75cd59efd547054b555af867448fded5b096b7a3dc4b3f221eb0b20d',
}

def inf_summary(data):
    s=data.decode('utf-16') if data.startswith((b'\xff\xfe',b'\xfe\xff')) else data.decode('utf-8-sig',errors='replace')
    dates=re.findall(r'^\s*DriverVer\s*=\s*([^,\r\n;]+),\s*([0-9.]+)',s,re.M|re.I)
    if len(dates)!=1: raise ValueError('expected one DriverVer')
    # Match assignment RHS rather than descriptions, comments, or substring hits.
    ids=set()
    for line in s.splitlines():
        line=line.split(';',1)[0]
        if '=' not in line: continue
        rhs=line.split('=',1)[1]
        ids.update(x.upper() for x in re.findall(r'USB\\VID_[0-9A-F]{4}&PID_[0-9A-F]{4}(?:&MI_[0-9A-F]{2})?(?![0-9A-F])',rhs,re.I))
    return {'sha256':sha(data),'driver_date':dates[0][0].strip(),'driver_version':dates[0][1],'candidate_usb_hardware_ids':sorted(ids),'scope':'INF hardware ID entries, not verified detector USB identities'}

def settings_summary(data):
    root=ET.fromstring(data);out={}
    for name in ('FTDI_Installed','Silab_Installed'):
        settings=root.findall(f'./userSettings/DetectorUpdate.My.MySettings/setting[@name="{name}"]/value')
        if len(settings)!=1 or settings[0].text not in ('True','False'): raise ValueError('unexpected setting '+name)
        out[name]=settings[0].text=='True'
    return out

def methods_summary(data):
    if sha(data)!=UPDATER_SHA: raise ValueError('unknown updater')
    pe=PE(data);_,methods=metadata(data,pe);out={}
    for name,rva in methods:
        if name not in METHODS: continue
        body=cil_body(data,pe,rva)
        if sha(body)!=METHODS[name] or name in out: raise ValueError('method mismatch '+name)
        out[name]={'rva':hex(rva),'bytes':len(body),'sha256':sha(body)}
    if set(out)!=set(METHODS): raise ValueError('missing methods')
    return out

def audit(path):
    with zipfile.ZipFile(path) as z:
        i=z.getinfo('DetectorUpdateSetup.msi')
        if i.file_size>32*1024*1024: raise ValueError('MSI limit')
        cab,_=cabinet(z.read(i))
    data,_=extract_cab(cab)
    infs=[inf_summary(extract_cab(cab,m)[0]) for m in INF_MEMBERS]
    config=extract_cab(cab,CONFIG)[0]
    return {'package_sha256':sha(path.read_bytes()),'updater_sha256':sha(data),'methods':methods_summary(data),'inf':infs,'config_sha256':sha(config),'settings_defaults':settings_summary(config),'scope':'Exact-input fingerprints for manually reviewed CIL, and direct parsing of two bundled INF files and application configuration. No actual Windows driver or connected device observation.'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('package',type=Path);p.add_argument('-o',type=Path);a=p.parse_args();s=json.dumps(audit(a.package),indent=2)+'\n'
    if a.o:a.o.write_text(s,encoding='utf-8')
    else:print(s,end='')
