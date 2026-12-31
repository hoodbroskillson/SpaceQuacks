"""Reproduce the archive input from the public Zenodo datasets, without unpacking their paths."""
import csv, hashlib, io, json, re, struct, time, urllib.request, urllib.error, zipfile, zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE = HERE.parents[1]/'.staging'/'g1'
CACHE.mkdir(parents=True, exist_ok=True)
TUNNEL = 'https://zenodo.org/records/18723855/files/SteadyWindDir.zip?download=1'
SIM = 'https://zenodo.org/records/18772302/files/OpenFAST%20G1.zip?download=1'
IDS = sorted(int(x['id']) for x in csv.DictReader((HERE/'reference.csv').open()))

def read(url, begin, end, total):
    expected = end - begin
    for attempt in range(6):
        try:
            request=urllib.request.Request(url,headers={'Range':f'bytes={begin}-{end-1}','Accept-Encoding':'identity'})
            with urllib.request.urlopen(request,timeout=160) as f:
                if f.status!=206 or f.headers.get('Content-Range')!=f'bytes {begin}-{end-1}/{total}':
                    raise ValueError('Range mismatch '+str(f.headers.get('Content-Range')))
                b=f.read(expected+1)
                if len(b)!=expected: raise OSError(f'Short read {len(b)}/{expected}')
                return b
        except (OSError,TimeoutError,urllib.error.HTTPError) as e:
            if attempt==5: raise
            wait=max(3*2**attempt,int(getattr(e,'headers',{}).get('Retry-After',0) or 0))
            print('Retry after',wait,str(e),flush=True)
            time.sleep(wait)

def get_sim():
    out=CACHE/'openfast.zip'
    cap=412488480
    if not out.exists():
        tmp=out.with_suffix('.partial')
        done=tmp.stat().st_size if tmp.exists() else 0
        with tmp.open('ab') as f:
            while done<cap:
                chunk=read(SIM,done,min(done+48*1024*1024,cap),cap)
                f.write(chunk)
                done+=len(chunk)
                print('OpenFAST',done,cap,flush=True)
        tmp.replace(out)
    if hashlib.md5(out.read_bytes()).hexdigest()!='0a3cc2114bba6d9d20a34efeca3349b7':
        raise ValueError('Publisher MD5 mismatch')
    with zipfile.ZipFile(out) as z:
        found=[]
        for member in z.infolist():
            match=re.fullmatch(r'Simulations Outputs/G1_Controller_ID(\d+)\.outb',member.filename)
            if match:
                key=int(match[1]); found.append(key)
                data=z.read(member) # zipfile checks the CRC of the complete member
                (CACHE/f'{key}.outb').write_bytes(data)
        if sorted(found)!=IDS or len(IDS)!=69: raise ValueError('Unexpected simulation membership')

def get_tunnel():
    total=110107273259
    start=total-262144
    dest=CACHE/'index.bin'
    if not dest.exists():dest.write_bytes(read(TUNNEL,start,total,total))
    with zipfile.ZipFile(io.BytesIO(dest.read_bytes())) as z:
        entries={}
        for key in IDS:
            filename=f'DATA_test_{key}.nc'
            item=z.getinfo(filename)
            if z.namelist().count(filename)!=1 or item.compress_type!=8 or item.file_size>225_000_000:
                raise ValueError('Unexpected member '+filename)
            entries[key]=item
        print('Matching members',len(entries),'compressed bytes',sum(i.compress_size for i in entries.values()),flush=True)
        for k,key in enumerate([988,1141,129]+[i for i in IDS if i not in (988,1141,129)]):
            item=entries[key]; path=CACHE/f'{key}.nc'
            if path.exists() and path.stat().st_size==item.file_size and zlib.crc32(path.read_bytes())==item.CRC:continue
            begin=start+item.header_offset
            raw=read(TUNNEL,begin,begin+item.compress_size+512,total)
            n,e=struct.unpack_from('<HH',raw,26)
            if raw[:4]!=b'PK\x03\x04' or raw[30:30+n].decode()!=item.filename or n+e+30>512:raise ValueError(item.filename)
            body=raw[30+n+e:30+n+e+item.compress_size]
            decoder=zlib.decompressobj(-15)
            data=decoder.decompress(body,item.file_size+1)
            if len(data)!=item.file_size or zlib.crc32(data)!=item.CRC or not decoder.eof or decoder.unused_data:
                raise ValueError('Invalid decompression / CRC '+item.filename)
            path.write_bytes(data)
            print(k+1,key,item.file_size,'CRC OK',flush=True)
            del raw,body,data
            time.sleep(0.7)

if __name__=='__main__':
    import sys
    if '--tunnel' not in sys.argv:get_sim()
    if '--sim' not in sys.argv:get_tunnel()
