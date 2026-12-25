"""Two local validators, unanimous endorsement, single honest serial proposer.
No transport, forks, recovery or production consensus are claimed.
"""
import hashlib,json,copy,multiprocessing as mp
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey as Key,Ed25519PublicKey as Pub
from cryptography.exceptions import InvalidSignature
from policy import selective
GEN='0'*64
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def digest(x):return hashlib.sha256(enc(x)).hexdigest()
def sign(k,x):return k.sign(enc(x)).hex()
def valid(pk,x,sig):
    try:Pub.from_public_bytes(bytes.fromhex(pk)).verify(bytes.fromhex(sig),enc(x));return True
    except (InvalidSignature,ValueError,TypeError):return False
def public(k):return k.public_key().public_bytes_raw().hex()
def initial():return {'persons':{i:[True,1] for i in 'ABC'},'orders':{}}
def check(flag,msg):
    if not flag:raise ValueError(msg)
def step(state,tx,keys):
    state=copy.deepcopy(state)
    op,w,u=tx['op'],tx['w'],tx['who']
    ps,orders=state['persons'],state['orders']
    signed=tx['signed'];body={k:v for k,v in tx.items() if k!='signed'}
    def auth(i):check(valid(keys[i],body,signed.get(i,'')),'signature_'+i)
    check(u in ps,'unknown person')
    if op in ('off','on'):
        auth('HR');check(ps[u][0]!=(op=='on'),'no change')
        ps[u]=[op=='on',ps[u][1]+1]
    elif op=='open':
        auth('Plant');check(w not in orders and ps[u][0],'bad open')
        orders[w]=[u,1,'active',tx['transferable']]
    elif op=='move':
        a,v,status,can=orders[w]
        check(status=='active' and can,'not transferable')
        check(ps[a][0] and ps[u][0] and a!=u,'person state')
        auth(a);auth(u);auth('AA')
        check(selective(tx['facts'])[0]=='PERMIT','receiver PDP')
        orders[w]=[u,v+1,'active',can]
    elif op in ('pause','resume','revoke'):
        auth('Plant')
        a,v,status,can=orders[w]
        check(a==u and status!='closed','closed or owner')
        new={'pause':'paused','resume':'active','revoke':'closed'}[op]
        check(status!=new,'no change')
        orders[w]=[u,v+1,new,can]
    else:raise ValueError('bad op')
    return state
def verify(block,tip,height,state,keys,vs):
    tx=block['tx'];check(tx['prev']==tip and tx['height']==height+1,'link')
    for i in ('plant','vendor'):
        check(valid(vs[i],tx,block['votes'].get(i,'')),'endorsement_'+i)
    return step(state,tx,keys)
def validator(pipe,name,keys,path):
    key=Key.generate();pipe.send(public(key));vs=pipe.recv()
    state=initial();tip=GEN;height=0
    with path.open('w',encoding='utf8') as f:
        while True:
            op,m=pipe.recv()
            if op=='exit':break
            try:
                if op=='vote':
                    check(m['prev']==tip and m['height']==height+1,'link')
                    step(state,m,keys);pipe.send((True,sign(key,m)))
                elif op=='commit':
                    state=verify(m,tip,height,state,keys,vs)
                    f.write(enc(m).decode()+'\n');f.flush()
                    tip=digest(m);height+=1;pipe.send((True,tip))
                elif op=='view':pipe.send((True,(tip,state)))
            except ValueError as e:pipe.send((False,str(e)))
class Chain:
    def __init__(self,directory,sk):
        ctx=mp.get_context('spawn');self.links={};self.jobs=[];self.tip=GEN;self.height=0
        self.keys={i:public(k) for i,k in sk.items()};self.sk=sk
        for name in ['plant','vendor']:
            p,c=ctx.Pipe();q=ctx.Process(target=validator,args=(c,name,self.keys,directory/(name+'.jsonl')),daemon=True)
            q.start();self.links[name]=p;self.jobs.append(q)
        self.vs={i:p.recv() for i,p in self.links.items()}
        for p in self.links.values():p.send(self.vs)
        (directory/'public.json').write_bytes(enc([self.keys,self.vs]))
    def call(self,op,m):
        for p in self.links.values():p.send((op,m))
        for p in self.links.values():check(p.poll(5),'unavailable')
        return {i:p.recv() for i,p in self.links.items()}
    def submit(self,op,w,u,signers,facts=None,transferable=True):
        tx=dict(prev=self.tip,height=self.height+1,op=op,w=w,who=u,facts=facts,transferable=transferable)
        tx['signed']={i:sign(self.sk[i],tx) for i in signers}
        approvals=self.call('vote',tx)
        if not all(ok for ok,_ in approvals.values()):return next(s for ok,s in approvals.values() if not ok)
        b=dict(tx=tx,votes={i:s for i,(ok,s) in approvals.items()})
        results=self.call('commit',b)
        check(all(ok and h==digest(b) for ok,h in results.values()),'commit failure')
        self.tip=digest(b);self.height+=1
        return 'committed'
    def view(self):
        views=self.call('view',None)
        ok,(head,state)=views['plant']
        check(ok and head==self.tip and views['plant']==views['vendor'],'state mismatch')
        return state
    def close(self):
        for p in self.links.values():p.send(('exit',None))
        for q in self.jobs:q.join(5)
def replay(path):
    keys,vs=json.loads((path/'public.json').read_text())
    a=(path/'plant.jsonl').read_bytes()
    check(a==(path/'vendor.jsonl').read_bytes(),'replicas')
    tip=GEN;state=initial()
    for j,row in enumerate(a.splitlines()):
        b=json.loads(row);state=verify(b,tip,j,state,keys,vs);tip=digest(b)
    print('ledger replay:',len(a.splitlines()),'blocks',tip)
    return state
