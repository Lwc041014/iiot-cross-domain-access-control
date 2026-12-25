"""Audit archived files, or run e.g. python verify.py myRun."""
from pathlib import Path
import sys,tempfile,csv,statistics,math,hashlib
from chain import replay,check
from experiment import evidence
from policy import export
ROOT=Path(__file__).resolve().parent
def audit(folder):
    def rows(name):
        with (folder/(name+'.csv')).open(encoding='utf8') as f:return list(csv.DictReader(f))
    state=replay(folder)
    check(state['orders']=={'W1':['A',6,'closed',True],'W2':['A',1,'active',False],'W3':['C',1,'active',True]},'orders')
    check(state['persons']['A']==[True,3],'person version')
    with tempfile.TemporaryDirectory() as temp:
        p=Path(temp);export(p);evidence(p)
        for filename in ('supplement.csv','metrics.csv','matrix.csv'):
            check((p/filename).read_text()==(folder/filename).read_text(),filename)
    integ=rows('integration');data=(ROOT/'fixture.txt').read_bytes()
    check(len(integ)==30 and all(i['expected']==i['actual'] for i in integ),'integration')
    for i in integ:
        if i['actual']=='permit':check(i['sha256']==hashlib.sha256(data).hexdigest() and int(i['bytes'])==len(data),'fixture')
        else:check(i['bytes']=='0','read on non-permit')
    vers=rows('versions');times=rows('timing')
    check(len(vers)==17 and len(times)==800,'row counts')
    for key,want in zip(('flags','work','identity','both'),(4,2,2,0)):
        bad=sum((r[key]=='permit')!=(r['expected']=='True') for r in vers);check(bad==want,key)
        a=sorted(int(t['ns']) for t in times if t['mode']==key)
        check(len(a)==200 and min(a)>0,'timings')
        print(key,bad,'mismatches, microseconds',statistics.median(a)/1000,a[math.ceil(.95*len(a))-1]/1000)
    print('PASS',folder.name)
if __name__=='__main__':
    for n in (sys.argv[1:] or ['measured','rerun']):audit(ROOT/n)
def audit_pending(folder):
    state=replay(folder)
    check(state['orders']['X'][2]=='closed','X')
    with (folder/'pending.csv').open(encoding='utf8') as f:rows=list(csv.DictReader(f))
    check(len(rows)==6,'pending count')
    expected=('permit','permit','work_version','identity_version','work_version','inactive')
    for r,y in zip(rows,expected):
        check(r['first']=='WAIT qualified' and r['both']==r['expected']==y and int(r['both_bytes'])==(56 if y=='permit' else 0),'pending')
    print('PASS',folder.name)
if __name__=='__main__' and len(sys.argv)==1:
    for name in ['handoff','handoff2']:audit_pending(ROOT/name)
    for file in ['matrix','metrics','supplement','integration','versions']:
        check((ROOT/'measured'/(file+'.csv')).read_bytes()==(ROOT/'rerun'/(file+'.csv')).read_bytes(),file+' repeatability')
    check((ROOT/'handoff'/'pending.csv').read_bytes()==(ROOT/'handoff2'/'pending.csv').read_bytes(),'pending repeatability')
    print('Two runs: same non-timing CSVs.')
