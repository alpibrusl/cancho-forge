from port import *
L=400000
TR={'gateway-57':[('src/gateway.cho','admin_listening'),('src/gateway.cho','main')],'gateway-66':[('src/forward.cho','rewrite_response')],'gateway-67':[('src/problem.cho','response_challenge')],'gateway-68':[('src/problem.cho','response_challenge')],'tools-67':[('tools/list/list.cho','walk')],'tools-68':[('tools/peek/peek.cho','read_lines')],'tools-69':[('tools/replace/replace.cho','apply')],'tools-70':[('contract/limit.cho','too_long')]}
NAME=re.compile(rb'(?:[a-z_][0-9A-Za-z_]*\.)*([A-Za-z_][0-9A-Za-z_]*)(?:\(.*\))?')
def exact(r,spans):
    """a span that is a name: NAME, MOD.NAME (a module of the repo whose last part is MOD), either with (...)"""
    sd=set()
    for s in spans:
        s=re.sub(rb'^(pub )?fn ',b'',s.strip()); m=NAME.fullmatch(s)
        if not m: continue
        q=s.split(b'(')[0].split(b'.'); nm=q[-1].decode()
        if len(nm)<4: continue
        for i,x in enumerate(r.d):
            if x['name']!=nm: continue
            if len(q)>1 and x['module'].split('.')[-1]!=q[-2].decode(): continue
            sd.add(i)
    return sd
def qual(r,spans):
    """drop only by qualification: MOD.NAME spans keep other-module homonyms out; others as today"""
def drop(r,spans):
    sp=list(dict.fromkeys(spans)); dr=[]
    while True:
        sd=r.seeds(sp); z=r.size(sd,r.near(sd)) if sd else 0
        if not sd or z<=L: return sd,r.near(sd),dr,z
        best=min(((r.size(x,r.near(x)),i) for i in range(len(sp)) for x in [r.seeds(sp[:i]+sp[i+1:])] if x),default=None)
        if best is None or best[0]>=z: return sd,r.near(sd),dr,z
        dr.append(sp.pop(best[1]))
def demote(r,sd):
    """names stay shown; the neighbours of the name whose neighbourhood costs most are left out, until it fits"""
    full={r.d[i]['name'] for i in sd}; dr=[]
    def nr(f): return r.near({i for i in sd if r.d[i]['name'] in f})-sd
    while True:
        z=r.size(sd,nr(full))
        if z<=L or not full: return sd,nr(full),dr,z
        b=min(sorted(full),key=lambda f:r.size(sd,nr(full-{f}))); full=full-{b}; dr.append(b)
def wh(r,sd,nr,c):
    n=c.split('/')[1]
    if n not in TR: return '?'
    s={(r.d[i]['file'],r.d[i]['name']) for i in sd|nr}; return 'shown' if set(TR[n])<=s else 'HIDDEN'
if __name__=='__main__':
    tot={}
    for c,d,t in cases(True):
        r=R(d+'/work'); q,sc=load(d); sp=quoted(sc); sd=r.seeds(sp); row=[c]
        W=not sd
        res={}
        if sd:
            res['today']=(sd,r.near(sd),[],r.size(sd,r.near(sd)))
            res['drop']=drop(r,sp); res['demote']=demote(r,sd)
        ex=exact(r,sp)
        if ex:
            res['exact']=(ex,r.near(ex),[],r.size(ex,r.near(ex)))
            res['exact+demote']=demote(r,ex)
        for k,(a,b,dr,z) in res.items():
            w=wh(r,a,b,c); T=tot.setdefault(k,[0,0,0,0]); T[0]+=1;T[1]+=z<=L; T[2]+=(z<=L and w=='shown');T[3]+=(z<=L and w=='HIDDEN')
            row.append(f"{k}:{z//1000}k{'' if z<=L else '!'} s{len(a)}n{len(b)} {w} {','.join(x if isinstance(x,str) else x.decode() for x in dr)}")
        print(' | '.join(row),'WBW' if W else '')
    for k,v in tot.items(): print(k,'cases %d fit %d shown %d hidden %d'%tuple(v))
