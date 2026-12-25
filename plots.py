"""Optional reproduction of all figures from CSVs and explanatory diagrams."""
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as p, patches as pt,font_manager as fm
import csv,math,statistics
root=Path(__file__).resolve().parent
folder=root/'figures'
folder.mkdir(exist_ok=True)
families=set(i.name for i in fm.fontManager.ttflist)
latin='Times New Roman' if 'Times New Roman' in families else 'Liberation Serif'
han='SimHei' if 'SimHei' in families else 'Noto Sans CJK JP'
mpl.rcParams.update({'font.family':[latin,han],'font.size':13,'axes.spines.top':False,'axes.spines.right':False,'axes.unicode_minus':False,'text.color':'#152738'})
navy='#163b59'; teal='#05695f';red='#a44723';grey='#657686'; lt='#eaf1f7'; mint='#e4f4ef'; peach='#fff1e6'
def rows(name,j='measured'):
    with (root/j/(name+'.csv')).open(encoding='utf8') as f:return list(csv.DictReader(f))
def start(h):
    global a
    fig,a=p.subplots(figsize=(9,h));a.set_xlim(0,9);a.set_ylim(0,h);a.axis('off');fig.subplots_adjust(left=0,bottom=0,right=1,top=1)
def save(n):
    p.savefig(folder/f'{n}.png',dpi=270,bbox_inches='tight',pad_inches=.045);p.close()
def txt(x,y,text,c=navy,s=14,b=False):
    a.text(x,y,text,ha='center',va='center',fontsize=s,color=c,weight='bold' if b else 'normal',linespacing=1.35)
def box(x,y,t,w=2,h=.74,c=navy,f=lt,s=14):
    a.add_patch(pt.FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle='round,pad=0.015,rounding_size=.08',edgecolor=c,facecolor=f,lw=1.35))
    txt(x,y,t,c,s)
def arrow(x,y,u,v,c=navy):
    a.annotate('',(u,v),(x,y),arrowprops=dict(arrowstyle='-|>',color=c,lw=1.5,shrinkA=1,shrinkB=1,mutation_scale=14))
start(2.65)
box(1.32,1.3,'请求读取波形\n资质字段缺失',2.48,1.0)
for y,l,r,c,f in [(2.05,'补入“有资质”','允许读取',teal,mint),(.55,'补入“无资质”','拒绝读取',red,peach)]:
    arrow(2.6,1.3,3.49,y,c);box(4.7,y,l,2.32,.7,c,f);arrow(5.9,y,6.75,y,c);box(7.84,y,r,2,.7,c,f)
save(1)
start(2.75)
for i,(t,v) in enumerate([('甲持有','第一版'),('移交给乙','第二版'),('交还给甲','第三版')]):
    x=1.35+3.15*i;box(x,2.05,t+'\n'+v,2.32,.92)
    if i<2:arrow(x+1.22,2.05,x+1.94,2.05)
txt(1.35,.58,'签发旧票',grey);arrow(1.35,1.55,1.35,.87,grey);arrow(2.2,.58,5.56,.58,red)
box(7.22,.58,'姓名相同，版本已经改变',3.23,.7,red,peach,13);arrow(7.65,1.55,7.65,1,red)
save(2)
start(3.76)
box(1.19,3.05,'运维人员\n签署请求',2.2,.98)
box(4.45,3.05,'网关\n验签与执行',2.37,.98,teal,mint)
box(7.74,3.05,'只读文件\n按判决读取',2.25,.98)
arrow(2.34,3.05,3.2,3.05);arrow(5.7,3.05,6.55,3.05)
box(1.19,1.42,'属性权威\n签署属性',2.2,1)
arrow(2.33,1.5,3.44,2.51)
box(4.45,1.4,'策略判决点\n核对证据与版本',2.37,1.02)
arrow(4.16,2.53,4.16,1.97);arrow(4.74,1.97,4.74,2.53)
box(7.74,1.78,'工厂验证进程',2.25,.67)
box(7.74,.61,'服务商验证进程',2.25,.67)
arrow(6.55,1.78,5.69,1.66);arrow(6.55,.61,5.69,1.18)
txt(3.2,.34,'每次读取前核对两个副本的链头和状态',grey,13)
save(3)
start(3.7)
for x,t in zip([1,4.52,8.05],['请求者','工厂网关','属性权威']):
    box(x,3.31,t,1.74,.55)
    a.plot([x,x],[.08,3],ls='--',color=grey,lw=1)
for y,x,u,t in [(2.52,4.52,1,'下发一次性挑战'),(1.87,1,4.52,'本人签名与工单票据'),(1.24,8.05,4.52,'同一消息的属性签名'),(.45,4.52,1,'允许、拒绝或请求补证')]:
    arrow(x,y,u,y);txt((x+u)/2,y+.205,t,navy,13)
txt(6.68,2.37,'签名覆盖相同的挑战、主体、\n票据摘要、操作和属性',teal,13)
save(4)
start(2.36)
for i,name in enumerate(['第四块 · 交接','第五块 · 交还','第六块 · 暂停']):
    x=1.46+3.05*i;box(x,1.45,name+'交易\n前块摘要与双方背书',2.69,1.02,navy,lt,13)
    if i<2:arrow(x+1.37,1.45,x+1.68,1.45)
    txt(x,.42,['乙成为持有人','甲重新取得权限','甲暂时不能读取'][i],teal,13)
save(5)
start(3.1)
box(1.24,1.55,'逐条规则检查\n已知条件',2.25,1)
for y,l,r,c,f in [(2.55,'许可不可能或禁止已命中','拒绝',red,peach),(1.55,'仍有条件可能改变结论','补证',navy,lt),(.55,'许可成立且禁止均排除','允许',teal,mint)]:
    arrow(2.4,1.55,3.18,y,c);box(4.96,y,l,3.4,.69,c,f,13);arrow(6.72,y,7.44,y,c);box(8.19,y,r,1.3,.69,c,f)
save(6)
start(2.93)
for i,t in enumerate(['甲签署移交','乙确认接收','检查转移条件','检查乙的属性']):
    x=1.06+2.29*i;box(x,2.31,t,1.95,.75,navy,lt,13)
    if i<3:arrow(x+1.01,2.31,x+1.28,2.31)
arrow(7.93,1.88,7.93,1.12,teal);box(7.13,.65,'通过后双签提交，工单增版',3.48,.83,teal,mint,13)
arrow(5.64,1.88,3.36,1.11,red);box(2.49,.65,'任一条件不满足，保持原记录',4.39,.83,red,peach,13)
save(7)
def axes(h):
    fig,a=p.subplots(figsize=(8.8,h));a.grid(axis='y',alpha=.18);a.set_axisbelow(True);return a
a=axes(3.55)
data=rows('metrics')
for idx,(key,name,c) in enumerate([('permit','实际放行',navy),('unsafe_permit','放行依据不足',red),('safe_blocked','确定可放却拦截',teal)]):
    bars=a.bar([i+(idx-1)*.22 for i in range(3)],[int(r[key]) for r in data],.21,label=name,color=c)
    a.bar_label(bars,padding=2)
a.set_xticks(range(3),['论文合并逻辑','缺项全拦','按条件补证']);a.set_ylim(0,78);a.set_ylabel('输入组合数');a.legend(ncol=3,loc='upper right',frameon=False,fontsize=12);save(8)
a=axes(3.05)
data=rows('supplement')
for key,c,lab,mark in [('all_missing',navy,'补全部缺项','o'),('needed',teal,'按条件补证','s')]:
    a.plot(range(1,8),[sum(int(r[key]) for r in data if int(r['all_missing'])==i) for i in range(1,8)],color=c,lw=2.1,label=lab,marker=mark)
a.set_xticks(range(1,8));a.set_xlabel('每条输入缺少的字段数');a.set_ylabel('该组补取字段总数');a.legend(frameon=False,loc='upper right');save(9)
data=rows('versions');a=axes(2.95);keys=['flags','work','identity','both']
for j,(c,lab) in enumerate([(red,'工单变更后'),(navy,'人员复岗后')]):
    bars=a.bar([i+(j-.5)*.31 for i in range(4)],[sum((r[k]=='permit')!=(r['expected']=='True') and int(int(r['height'])>=9)==j for r in data) for k in keys],.30,color=c,label=lab)
    a.bar_label(bars)
a.set_xticks(range(4),['仅查当前状态','只查工单版本','只查人员版本','双版本']);a.set_ylabel('错误放行次数');a.set_yticks([0,1,2]);a.set_ylim(0,3);a.legend(ncol=2,loc='upper center',frameon=False);save(10)
a=axes(3.2)
for i,(run,c) in enumerate([('measured',navy),('rerun',teal)]):
    data=rows('timing',run);xs=[j+(i-.5)*.23 for j in range(4)]
    for x,k in zip(xs,keys):
        v=sorted(int(r['ns'])/1000 for r in data if r['mode']==k);med=statistics.median(v);hi=v[189]
        a.plot([x,x],[med,hi],color=c,lw=2)
        a.scatter([x],[med],s=52,color=c);a.scatter([x],[hi],s=46,color=c,marker='^')
    a.plot([],[],lw=3,color=c,label=['首轮','复跑'][i])
a.set_xticks(range(4),['仅查当前状态','只查工单版本','只查人员版本','双版本']);a.set_ylabel('网关读取耗时（微秒）');a.set_ylim(400,1280);a.legend(loc='lower center',ncol=2,frameon=False);save(11)
