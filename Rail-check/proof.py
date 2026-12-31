"""Check five-setting bounds in Lean and reject deliberately malformed ledgers."""
import re,subprocess,json,os,sys,tempfile
from audit import TEMP,project,encoded,sha,HERE
def invoke(args,fail=None):
    env=dict(os.environ,LEAN_PATH=str(TEMP),LEAN_NUM_THREADS='2')
    result=subprocess.run([str(x) for x in args],cwd=HERE,env=env,capture_output=True,encoding='utf8',timeout=240)
    output=result.stdout+result.stderr
    if fail is None:
        if result.returncode:raise ValueError(output[-1300:])
    else:
        if result.returncode==0 or fail not in output:raise ValueError((fail,output[-1000:]))
    return output.strip()
def run():
    TEMP.mkdir(parents=True,exist_ok=True)
    src=HERE/'Envelope.lean'
    source=src.read_text(encoding='utf8')
    assert not re.search(r'\b(sorry|admit|native_decide|axiom|unsafe)\b',source)
    lean=['lean','-j','2']
    checked=invoke(lean+['-DwarningAsError=true','-o',TEMP/'Envelope.olean',src.name])
    names=re.findall(r"^'([^']+)' (?:depends|does not depend)",checked,re.M)
    assert len(set(names))==len(re.findall(r'^theorem ',source,re.M))==15
    for row in checked.splitlines():
        if 'depends on axioms:' in row:
            assert set(row.split('[')[-1].rstrip(']').split(', '))<={'Classical.choice','propext','Quot.sound'}
    assert 'sorryAx' not in checked
    proof=invoke(['leanchecker','-v','Envelope'])
    assert 'replaying Envelope' in proof
    print('PASS kernel replay',len(names),'theorems',flush=True)
    if '--kernel' in sys.argv:return
    project(quiet=True)
    file=TEMP/'ledger.txt'
    reader=lean+['--run',src.name]
    msg=invoke(reader+[file]).splitlines()[-1]
    assert msg=='Lean rail settings OK. 38912 pairs, 5 settings, 8 panels.'
    print(msg,flush=True)
    lines=file.read_text().splitlines()
    tests=[]
    def reject(rows,why):
        f=TEMP/'corrupt.txt'
        f.write_text('\n'.join(rows)+'\n')
        invoke(reader+[f],why)
        tests.append(why)
        print('Rejected',why,flush=True)
    reject(lines[:-1],'Ledger length')
    for index,col,why in [
       (0,1,'Panel order'),(1,0,'Pair order'),(1,4,'Outcome code'),(2,6,'Shared minimum'),
       (3,7,'Separate minimum'),(0,13,'Setting totals'),(0,3,'Common floor'),
       (0,4,'Lower totals'),(0,7,'Adverse totals'),(0,8,'Risk totals')]:
        bad=lines.copy()
        cells=bad[index].split()
        cells[col]=str(63 if why=='Outcome code' else int(cells[col])+1)
        bad[index]=' '.join(cells)
        reject(bad,why)
    record=dict(lean=invoke(['lean','--version']),source=sha(src),verifier=sha(HERE/'proof.py'),
                ledger=sha(file),kernel=proof,dependencies=checked.splitlines(),theorems=len(names),
                statement=msg,rejected=tests)
    (HERE/'lean.json').write_bytes(encoded(record))
    print('PASS',len(names),'theorems,',len(tests),'malformed cases rejected')
if __name__=='__main__':
    if not __debug__:raise ValueError('Assertions required')
    run()
