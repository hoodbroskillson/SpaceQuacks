"""Recompile formal results, replay their kernels and attack the audit with bad rows."""
from pathlib import Path
import os, sys, subprocess, json, hashlib, re
ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path.insert(0,str(ROOT/'research'))
from export_lean import export, OUT,TEMP,write_json

def invoke(args,fail=None):
    env=dict(os.environ,LEAN_PATH=str(ROOT),LEAN_NUM_THREADS='2')
    r=subprocess.run(list(map(str,args)),capture_output=True,encoding='utf8',env=env,timeout=200)
    out=r.stdout+r.stderr
    if (fail is None and r.returncode!=0) or (fail is not None and (r.returncode==0 or fail not in out)):
        raise ValueError(f'{args}: {out[-2000:]}')
    return out.strip()

def run():
    folder=OUT/'Lean'
    export(folder)
    invoke([sys.executable,'research/g1/prove.py','--check'])
    modules=['Trust','Tails','Archive','Contract','Monitor','Rails','Trim','Reflex','Blend','Replay']
    allstats={};log=[];checked=set()
    for name in modules:
        p=ROOT/'Proofs'/(name+'.lean')
        source=p.read_text('utf8').lstrip('\ufeff')
        assert not re.search(r'\b(sorry|admit|native_decide|axiom|unsafe)\b',source)
        result=invoke(['lean','-j','2','-DwarningAsError=true','-o',p.with_suffix('.olean'),p])
        if 'sorryAx' in result:raise ValueError('Unexpected placeholder')
        printed=re.findall(r"^'([^']+)' (?:depends|does not depend)",result,re.M)
        assert len(printed)==len(re.findall(r'^theorem ',source,re.M)),name
        for line in result.splitlines():
            if 'depends on axioms:' in line:
                names=line.split('[')[-1].rstrip(']').split(', ')
                assert set(names)<={'Classical.choice','propext','Quot.sound'},names
        checked.update(printed)
        check=invoke(['leanchecker','-v','Proofs.'+name])
        if 'replaying Proofs.'+name not in check:raise ValueError('No kernel replay')
        log.extend([result,check]);print(name,len(printed),'proved',flush=True)
        allstats[name]=dict(proofs=len(printed),sourceHash=hashlib.sha256(p.read_bytes()).hexdigest(),check=check)
    command=['lean','-j','2','--run','Proofs/Replay.lean']
    pairs=folder/'pair.txt';bands=folder/'bands.txt'
    result=invoke([*command,pairs,bands])
    print(result,flush=True)
    log.append(result)
    lines=pairs.read_text().splitlines()
    scratch=TEMP/'bad-pair.txt'
    corruption=[]
    def reject(new,why):
        scratch.write_text('\n'.join(new)+'\n')
        invoke([*command,scratch],why)
        corruption.append(why)
        print('Rejected',why,flush=True)
    reject(lines[:-1],'Wrong number')
    reject([lines[0],*lines[:-1]],'Repeated history')
    reject([lines[1],lines[0],*lines[2:]],'reordered')
    def change(index,col,value,label):
        v=lines[index].split(' ');v[col]=str(value);x=lines.copy();x[index]=' '.join(v)
        reject(x,label)
    change(0,2,5,'Privileged or mismatched')
    change(0,4,22,'Privileged or mismatched')
    change(0,14,2,'Privileged or mismatched')
    change(0,10,1-int(lines[0].split(' ')[10]),'Gate and delivery mismatch')
    off=next(i for i,x in enumerate(lines) if x.split(' ')[10]=='0')
    change(off,13,0,'Off-gate divergence')
    good=next(i for i,x in enumerate(lines) if x.split(' ')[10]=='1')
    change(good,7,1001,'Gate and delivery mismatch')
    change(good,12,0,'Ordinary tally changed')
    corrupt=bands.read_text().splitlines()
    j=next(i for i in range(8192,len(corrupt)) if corrupt[i].split(' ')[1]=='1')
    row=corrupt[j].split(' ');row[-1]=str(1-int(row[-1]));corrupt[j]=' '.join(row)
    scratch.write_text('\n'.join(corrupt)+'\n')
    invoke([*command,pairs,scratch],'Certificate counts mismatch')
    corruption.append('Certificate counts mismatch')
    monitor=folder/'monitor.txt'
    cert=json.loads((folder/'monitor-check.json').read_text())
    assert hashlib.sha256(monitor.read_bytes()).hexdigest()==cert['projectionHash']
    assert hashlib.sha256((OUT/'Flights'/'monitor.npz').read_bytes()).hexdigest()==cert['sourceHash']
    check=invoke([*command,'monitor',monitor])
    print(check,flush=True);log.append(check)
    mono=monitor.read_text().splitlines()
    j=next(i for i,x in enumerate(mono) if x.split()[12]=='1')
    def tamper(idx,column,value,why):
        row=mono[idx].split();row[column]=str(value)
        bad=mono.copy();bad[idx]=' '.join(row)
        scratch.write_text('\n'.join(bad)+'\n')
        invoke([*command,'monitor',scratch],why)
        corruption.append(why)
    tamper(j,0,8192,'Monitor ordering mismatch')
    tamper(j,7,21,'Monitor used too many ticks')
    tamper(j,7,13,'Monitor acceptance mismatch')
    tamper(j,8,0,'Monitor acceptance mismatch')
    tamper(j,11,0,'Monitor acceptance mismatch')
    tamper(j,13,1,'Monitor acceptance mismatch')
    tamper(j,15,0,'Reversed fallback diverged')
    tamper(j,4,1,'Monitor metadata mismatch')
    tamper(j,16,8,'Nonbinary monitor flag')
    from rail_lean import project
    support=project()
    rail=['lean','-j','2','--run','Proofs/Rails.lean']
    score=invoke([*rail,support]).splitlines()[-1]
    print(score,flush=True);log.append(score)
    records=support.read_text().splitlines()
    def break_case(idx,col,value,why):
        row=records[idx].split();row[col]=str(value)
        bad=records.copy();bad[idx]=' '.join(row)
        scratch.write_text('\n'.join(bad)+'\n')
        invoke([*rail,scratch],why)
        corruption.append(why)
    break_case(0,1,3,'Run order changed')
    break_case(0,2,1300000,'Entry mismatch')
    break_case(4,0,6,'Sample order changed')
    break_case(1,1,50001,'First load mismatch')
    break_case(720,2,50000,'Final dwell mismatch')
    break_case(0,12,0,'Pairing mismatch')
    break_case(33,3,4000001,'Support mismatch')
    break_case(505,8,1,'Support mismatch')
    break_case(0,14,0,'Film verdict changed')
    from rail_lean import project_trim
    other=project_trim()
    clip=invoke([*rail,other,'trim']).splitlines()[-1]
    print(clip,flush=True);log.append(clip)
    first=other.read_text().splitlines()
    row=first[0].split();row[-1]='1'
    first[0]=' '.join(row)
    scratch.write_text('\n'.join(first)+'\n')
    invoke([*rail,scratch,'trim'],'Film verdict changed')
    corruption.append('Early trim film verdict forged')
    from trim_lean import project as trim_project
    trim=trim_project()
    cmd=['lean','-j','2','--run','Proofs/Trim.lean']
    dual=invoke([*cmd,trim]).splitlines()[-1]
    print(dual,flush=True);log.append(dual)
    text=trim.read_text().splitlines()
    for col,value,why in [(0,2,'Trim pair ordering'),(3,0,'Trim path flag'),(9,420000,'Trim entry mismatch'),
                          (12,302,'Trim timing mismatch'),(20,199,'Trim support mismatch'),(19,50000,'Trim support mismatch'),
                          (21,1,'Trim support mismatch'),(26,0,'Trim rail mismatch'),(27,2,'Trim outcome mismatch')]:
        changed=text[0].split();changed[col]=str(value)
        scratch.write_text(' '.join(changed)+'\n'+'\n'.join(text[1:])+'\n')
        invoke([*cmd,scratch],why)
        corruption.append(why)
    from rail_lean import project_reflex
    storm_movie=project_reflex()
    scene=invoke([*rail,storm_movie,'reflex']).splitlines()[-1]
    print(scene,flush=True);log.append(scene)
    for j in [0,2*6485,4*6485-721]:
        samples=storm_movie.read_text().splitlines()
        first=samples[j].split()
        first[-1]=str(1-int(first[-1]))
        samples[j]=' '.join(first)
        scratch.write_text('\n'.join(samples)+'\n')
        invoke([*rail,scratch,'reflex'],'Film verdict changed')
        corruption.append('Reflex film verdict forged at row '+str(j+1))
    from reflex_lean import write as signal_projection
    path=signal_projection()
    cmd=['lean','-j','2','--run','Proofs/Reflex.lean']
    decision=invoke([*cmd,path]).splitlines()[-1]
    print(decision,flush=True);log.append(decision)
    cells=path.read_text().splitlines()
    first_active=next(j for j in range(1,8193) if cells[j].split()[5]=='1') if any(
        cells[j].split()[5]=='1' for j in range(1,8193)) else next(j for j in range(8194,16386) if cells[j].split()[5]=='1')
    first_inactive=next(j for j in range(1,8193) if cells[j].split()[5]=='0')
    for row,col,line,why in [(1,1,2,'Reflex ordering'),(1,2,5,'Reflex input range'),
             (first_active,5,0,'Reflex eligibility'),(first_active,4,20000000000,'Reflex eligibility'),
             (first_inactive,8,0,'Reflex fallback'),
             (8193,1,8191,'Reflex totals')]:
        copy=cells.copy();vals=copy[row].split()
        vals[col]=str(line) if why!='Reflex fallback' else str(0 if vals[col]=='1' else 1)
        copy[row]=' '.join(vals)
        scratch.write_text('\n'.join(copy)+'\n')
        invoke([*cmd,scratch],why)
        corruption.append(why)
    from blend_lean import project as mixture_project
    path=mixture_project()
    blendcmd=['lean','-j','2','--run','Proofs/Blend.lean']
    blend=invoke([*blendcmd,path]).splitlines()[-1]
    print(blend,flush=True);log.append(blend)
    for row,col,why in [(0,2,'Mixture parameters'),(19,0,'Mixture order'),(55,1,'Mixture net'),
                       (92,3,'Mixture risk'),(25,5,'Mixture decision'),(0,4,'Mixture threshold')]:
        lines=path.read_text().splitlines()
        vals=lines[row].split()
        vals[col]=str(int(vals[col])+1)
        lines[row]=' '.join(vals)
        scratch.write_text('\n'.join(lines)+'\n')
        invoke([*blendcmd,scratch],why)
        corruption.append(why)
    (folder/'kernel.txt').write_text('\n'.join(log)+'\n',encoding='utf8')
    write_json(folder/'proof-check.json',dict(lean=invoke(['lean','--version']),modules=allstats,theorems=len(checked),
        negativeTests=corruption,programReplay=result,monitor=check,railReplay=score,trimReplay=dual,trimFilm=clip,mixture=blend,reflexFilm=scene,reflexReplay=decision))
    print(len(checked),'theorems,',len(corruption),'rejected mutations')
if __name__=='__main__':run()
