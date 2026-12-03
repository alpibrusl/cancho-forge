import io,contextlib,re,sys
with contextlib.redirect_stdout(io.StringIO()):
    from out import *
for c in ['r16-out3/tools-68','r16-out3/tools-69','r17-out1/tools-67','r17-out3/tools-69']:
    d=S+'/'+c+'/sel1'; r=R(d+'/work'); q,sc=load(d); sp=quoted(sc); ex=exact(r,sp); a,z,dr=dropn(r,ex)
    log=open(S+'/r18-out/'+c.replace('/','_')+'/co/steps/chg-0001.fix/ev/build.log').read()
    ns=re.findall(r'item-not-shown\t(\S+)\t(\w+):',log)
    byname={i for i,x in enumerate(r.d) if x['name'] in {n for _,n in ns}}
    bypath={i for i,x in enumerate(r.d) if (x['file'],x['name']) in set(ns)}
    # the builder: touch kept, request names dropped while over
    def nar(t):
        full={r.d[i]['name'] for i in ex}
        while True:
            s=t|{i for i in ex if r.d[i]['name'] in full}; zz=r.size(s,r.near(s))
            if zz<=L or not full: return zz,len(full)
            b=min(sorted(full),key=lambda f:(lambda y:r.size(y,r.near(y)))(t|{i for i in ex if r.d[i]['name'] in full-{f}})); full-={b}
    s2=a|bypath
    print(c,'first',z,'| by name: decls',len(byname),'after narrowing',nar(byname),'| by path: decls',len(bypath),'as is',r.size(s2,r.near(s2)),'narrowed',nar(bypath),'| by path, no near step for them',r.size(s2,r.near(a)))
