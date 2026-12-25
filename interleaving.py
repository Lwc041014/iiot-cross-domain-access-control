"""A pending qualification request is submitted again after intervening events."""
import csv,sys,time
from experiment import Gateway,Chain,GOOD,ROOT,Key,check,replay
def test(root):
    root.mkdir()
    rows=[]
    sk={k:Key.generate() for k in ['A','B','C','Plant','HR','AA']}
    c=Chain(root,sk);g=Gateway(c,sk,ROOT/'fixture.txt')
    def post(op,w='X',u='A',sg=('Plant',)):
        check(c.submit(op,w,u,sg,GOOD if op=='move' else None)=='committed',op)
    try:
        post('open');post('open','Y','C')
        for event,expected in [('none','permit'),('other','permit'),('transfer_return','work_version'),('off_on','identity_version'),('both','work_version'),('closed','inactive')]:
            t=g.issue('X');pre=c.height
            missing={k:v for k,v in GOOD.items() if k!='qualified'}
            code,n,_=g.read(g.request(t,missing))
            check(code=='WAIT qualified' and n==0,'pending')
            if event=='other':post('pause','Y','C')
            if event in ('transfer_return','both'):
                post('move','X','B',['A','B','AA']);post('move','X','A',['B','A','AA'])
            if event in ('off_on','both'):
                post('off','-','A',['HR']);post('on','-','A',['HR'])
            if event=='closed':post('revoke')
            codes=[]
            for mode in ('flags','work','identity','both'):
                a,n,h=g.read(g.request(t,GOOD),mode)
                codes.append(a);check(n==(56 if a=='permit' else 0),'length')
            check(codes[-1]==expected,'unexpected '+event)
            rows.append([event,pre,c.height,code,expected,*codes,n])
        end=c.view()
    finally:c.close()
    check(replay(root)==end,'replay')
    with (root/'pending.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['event','before','after','first','expected', 'flags','work','identity','both','both_bytes']);w.writerows(rows)
    for r in rows:print(*r)
if __name__=='__main__':test(ROOT/(sys.argv[1] if len(sys.argv)>1 else 'pending_'+str(time.time_ns())))
