import secrets,hashlib
from chain import valid,sign,digest
from policy import selective
class Gateway:
    def __init__(self,c,sk,fixture):
        self.c=c;self.sk=sk;self.challenges=set();self.fixture=fixture
    def issue(self,w):
        state=self.c.view();u,v,s,_=state['orders'][w];active,i=state['persons'][u]
        if not active or s!='active':raise ValueError('inactive')
        body=dict(w=w,u=u,wv=v,iv=i,pk=self.c.keys[u],aud='gateway',scope='F2/read')
        return {'data':body,'sig':sign(self.sk['Plant'],body)}
    def request(self,t,facts,actor=None):
        n=secrets.token_hex(16);self.challenges.add(n)
        u=t['data']['u']
        proof={'nonce':n,'ticket':digest(t),'facts':facts,'subject':u,'aud':'gateway','op':'F2/read'}
        return dict(t=t,msg=proof,person=sign(self.sk[actor or u],proof),aa=sign(self.sk['AA'],proof))
    def read(self,r,mode='both'):
        t=r['t'];m=r['msg'];b=t['data'];u=b['u'];keys=self.c.keys
        def stop(msg):return msg,0,''
        if m['nonce'] not in self.challenges:return stop('challenge')
        self.challenges.remove(m['nonce'])
        if not valid(keys['Plant'],b,t['sig']):return stop('ticket')
        if (m['ticket']!=digest(t) or b['aud']!=m['aud'] or m['aud']!='gateway' or
          b['scope']!=m['op'] or m['op']!='F2/read' or m['subject']!=u or b['pk']!=keys[u]):return stop('binding')
        if not valid(b['pk'],m,r['person']):return stop('identity')
        if not valid(keys['AA'],m,r['aa']):return stop('attribute_signature')
        try:state=self.c.view()
        except (ValueError,OSError,EOFError):return stop('unavailable')
        owner,v,s,_=state['orders'][b['w']];on,i=state['persons'][u]
        if not on or s!='active' or owner!=u:return stop('inactive')
        if mode in ('work','both') and v!=b['wv']:return stop('work_version')
        if mode in ('identity','both') and i!=b['iv']:return stop('identity_version')
        decision,reason=selective(m['facts'])
        if decision!='PERMIT':return stop(decision+' '+reason)
        data=self.fixture.read_bytes()
        return 'permit',len(data),hashlib.sha256(data).hexdigest()
