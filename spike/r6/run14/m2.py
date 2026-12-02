from rules import *
import truth
d13=S+'/r13-out/gateway-71'
try: g71=sorted(truth.changed(d13,d13+'/judge-tree'))
except Exception as e: print('r13 fail',e); g71=[]
# recompute with any gateway-71 work dir if the r13 one is absent
if not g71:
    r=R(S+'/r17-out3/gateway-71/sel1/work'); g71=sorted({(x['file'],x['name']) for i,x in enumerate(r.d) if r.text(i) not in (open(d13+'/judge-tree/'+x['file'],'rb').read() if os.path.exists(d13+'/judge-tree/'+x['file']) else b'')})
print('g71',g71); TR['gateway-71']=g71
def cov(r,s,c):
    T=[i for i,x in enumerate(r.d) if (x['file'],x['name']) in TR[c.split('/')[1]]]
    f={j for i in T for j in r.adj[i]}-set(T)
    callees=set()
    for i in T:
        rf={(y['module'],y['name']) for y in r.d[i]['refers']}
        callees|={j for j in f if (r.d[j]['module'],r.d[j]['name']) in rf and r.d[j]['kind']=='fn'}
    return len(set(T)&s),len(T),len(callees&s),len(callees)
def drop2(r,sd):
    full={r.d[i]['name'] for i in sd}
    while full:
        a={i for i in sd if r.d[i]['name'] in full}; z=r.size(a,r.near(a))
        if z<=L or len(full)==1:return a,r.near(a)
        full-= {min(sorted(full),key=lambda f:(lambda y:r.size(y,r.near(y)))({i for i in a if r.d[i]['name']!=f}))}
agg={}
def add(k,r,a,b,c):
    z=r.size(a,b); t,T,u,U=cov(r,a|b,c); v=agg.setdefault(k,[0]*6); v[0]+=1
    if z<=L: v[1]+=1;v[2]+=t==T;v[3]+=u==U;v[4]+=u;v[5]+=U
    return f'{k}:{z//1000}k T{t}/{T} C{u}/{U}'+('' if z<=L else '!')
for ref in(True,False):
    for c,d,t in cases(ref):
        if not os.path.exists(d+'/work/edges.json') or '[CHANGE_SELECTION]' not in t and not ref: continue
        r=R(d+'/work'); q,sc=load(d); sp=quoted(sc); sd=r.seeds(sp); g='refused ' if ref else 'fit '
        if not sd:
            w=words(sc); a={i for i,x in enumerate(r.d) if len(x['bname'])>=4 and x['bname'] in w}|{i for i,x in enumerate(r.d) if has_word(sc,x['bfile'])}
            dd=demote(r,a); fm={j for j in a if r.text(j)} 
            print('WBW',c,len(a),r.size(a,r.near(a)),'own bodies only',r.size(a,set()),cov(r,a,c)); continue
        o=[c,add(g+'today',r,sd,r.near(sd),c)]
        if ref:
            x=drop(r,sp);o.append(add('R drop',r,x[0],x[1],c)); x=demote(r,sd);o.append(add('R demote',r,x[0],x[1],c))
        ex=exact(r,sp) 
        if not ex: print('EMPTY exact',c); continue
        o.append(add(g+'exact',r,ex,r.near(ex),c))
        if ref:
            x=demote(r,ex);o.append(add('R exact+demote',r,x[0],x[1],c)); x=drop2(r,ex);o.append(add('R exact+drop',r,x[0],x[1],c))
            # stress: how much narrower an exact reading still is
        print(*o,sep=' | ')
print('rule cases fit targets-shown all-callees callees of')
for k,v in agg.items():print(k,v)
