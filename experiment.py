from pathlib import Path
import csv,sys,time,statistics,math,platform,cryptography,copy,json
from policy import export,selective,NAMES,completions,truth
from chain import Chain,Key,check,replay,verify,GEN,initial
from gateway import Gateway
from itertools import product
ROOT=Path(__file__).resolve().parent
GOOD=dict(zip(NAMES,(1,1,1,1,1,1,1)))
def write(path,rows):
    with path.open('w',newline='',encoding='utf8') as f:csv.writer(f).writerows(rows)
def evidence(out):
    # Check the pending field set by filling all missing bits from each compatible assignment.
    rows=[['input','completions','all_missing','needed','safe_after','deny_after']]
    for t in product([0,1,None],repeat=7):
        x={k:v for k,v in zip(NAMES,t) if v is not None}
        dec,info=selective(x)
        if dec!='WAIT':continue
        need=info.split('+');a=b=0
        for full in completions(t):
            more={k:v for k,v in zip(NAMES,full) if k in need}
            second,_=selective({**x,**more})
            check(second==('PERMIT' if truth(full) else 'DENY'),'insufficient evidence')
            a+=int(second=='PERMIT');b+=int(second=='DENY')
        rows.append([''.join('?' if i is None else str(i) for i in t),a+b,t.count(None),len(need),a,b])
    write(out/'supplement.csv',rows)
    print('WAIT cases',len(rows)-1,'column totals',list(map(sum,zip(*(r[1:] for r in rows[1:])))))
def run(out):
    out.mkdir()
    print(platform.system(),platform.machine(),platform.python_version(),'cryptography',cryptography.__version__)
    export(out);evidence(out)
    sk={k:Key.generate() for k in ['A','B','C','Plant','HR','AA']}
    c=Chain(out,sk);g=Gateway(c,sk,ROOT/'fixture.txt')
    cases=[['case','expected','actual','bytes','sha256','height']]
    def record(label,expected,actual):
        a,n,h=actual;cases.append([label,expected,a,n,h,c.height]);check(a==expected,label+str(actual))
    def submit(label,op,w,u,signers,attrs=None,can=True,expect='committed'):
        record(label,expect,(c.submit(op,w,u,signers,attrs,can),0,''))
    def use(name,t,expected='permit',fields=GOOD):
        record(name,expected,g.read(g.request(t,fields)))
    modes=('flags','work','identity','both')
    matrix=[['event','height','w','user','wv','iv','expected',*modes]]
    def compare(event,t,want):
        b=t['data']
        results=[g.read(g.request(t,GOOD),m)[0] for m in modes]
        matrix.append([event,c.height,b['w'],b['u'],b['wv'],b['iv'],want,*results])
        check((results[-1]=='permit')==want,'version disagreement '+event)
    try:
        submit('W1','open','W1','A',['Plant'])
        submit('W2','open','W2','A',['Plant'],can=False)
        submit('W3','open','W3','C',['Plant'])
        a=g.issue('W1');b=g.issue('W2');z=g.issue('W3')
        use('valid',a)
        record('wrong key','identity',g.read(g.request(a,GOOD,'B')))
        req=g.request(a,GOOD)
        record('first','permit',g.read(req));record('repeat','challenge',g.read(req))
        req=g.request(a,GOOD);req['aa']='';record('missing AA signature','attribute_signature',g.read(req))
        bad=copy.deepcopy(a);bad['data']['w']='W2';use('ticket binding',bad,'ticket')
        fields={k:v for k,v in GOOD.items() if k!='qualified'}
        use('pending',a,'WAIT qualified',fields)
        use('irrelevant',a,'permit',{**fields,'wave':0})
        use('supplement deny',a,'DENY prohibited',{**fields,'qualified':0})
        use('supplement allow',a,'permit',GOOD)
        use('other device',a,'DENY outside',{**GOOD,'F2':0})
        use('unknown type',a,'DENY schema',{**GOOD,'qualified':'1'})
        submit('no acceptance','move','W1','B',['A','AA'],GOOD,expect='signature_B')
        submit('not transferable','move','W2','B',['A','B','AA'],GOOD,expect='not transferable')
        submit('receiver unknown','move','W1','B',['A','B','AA'],fields,expect='receiver PDP')
        submit('receiver denied','move','W1','B',['A','B','AA'],{**GOOD,'managed':0},expect='receiver PDP')
        submit('move A-B','move','W1','B',['A','B','AA'],GOOD)
        compare('moved old',a,False)
        b1=g.issue('W1');compare('new owner',b1,True)
        submit('move B-A','move','W1','A',['B','A','AA'],GOOD)
        compare('return old',a,False)
        a2=g.issue('W1');compare('return new',a2,True)
        submit('freeze','pause','W1','A',['Plant'])
        compare('paused',a2,False);compare('other work',b,True)
        submit('resume','resume','W1','A',['Plant'])
        compare('resume old',a2,False)
        a3=g.issue('W1');compare('resume new',a3,True)
        submit('leave','off','-','A',['HR'])
        compare('leave W1',a3,False);compare('leave W2',b,False);compare('independent',z,True)
        submit('back','on','-','A',['HR'])
        compare('back W1 old',a3,False);compare('back W2 old',b,False)
        a4=g.issue('W1');b2=g.issue('W2')
        compare('back W1 new',a4,True);compare('back W2 new',b2,True)
        submit('terminate','revoke','W1','A',['Plant'])
        compare('closed',a4,False);compare('surviving',b2,True)
        submit('no reopening','resume','W1','A',['Plant'],expect='closed or owner')
        submit('no reuse','open','W1','A',['Plant'],expect='bad open')
        write(out/'versions.csv',matrix)
        print('version checks',len(matrix)-1,'disagreements',[(m,sum((r[i]=='permit')!=r[6] for r in matrix[1:])) for i,m in enumerate(modes,7)])
        rows=[['round','mode','ns','bytes']]
        for j in range(220):
            for mode in modes[j%4:]+modes[:j%4]:
                request=g.request(b2,GOOD)
                t0=time.perf_counter_ns();code,n,h=g.read(request,mode);elapsed=time.perf_counter_ns()-t0
                check(code=='permit' and n>0,'benchmark')
                if j>=20:rows.append([j-19,mode,elapsed,n])
        write(out/'timing.csv',rows)
        for mode in modes:
            ns=sorted(x[2] for x in rows[1:] if x[1]==mode)
            print(mode,'n',len(ns),'median_us',statistics.median(ns)/1000,'p95_us',ns[math.ceil(.95*len(ns))-1]/1000)
        end=c.view()
        class Absent:
            keys=c.keys
            def view(self):raise ValueError('unavailable')
        g.c=Absent();use('injected unavailable',b2,'unavailable')
    finally:c.close()
    check(replay(out)==end,'replay discrepancy')
    block=json.loads((out/'plant.jsonl').read_text().splitlines()[0])
    del block['votes']['vendor']
    try:verify(block,GEN,0,initial(),c.keys,c.vs)
    except ValueError as e:record('absent vote','endorsement_vendor',(str(e),0,''))
    else:raise ValueError('vote ignored')
    write(out/'integration.csv',cases)
    print('integration cases',len(cases)-1,'all passed')
if __name__=='__main__':
    dest=ROOT/(sys.argv[1] if len(sys.argv)>1 else 'run_'+str(time.time_ns()))
    run(dest)
