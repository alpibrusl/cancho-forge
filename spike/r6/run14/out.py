import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from m2 import *
def dropn(r,ex):
    full={r.d[i]['name'] for i in ex};dr=[]
    while True:
        a={i for i in ex if r.d[i]['name'] in full}; z=r.size(a,r.near(a))
        if z<=L or len(full)==1:return a,z,dr
        b=min(sorted(full),key=lambda f:(lambda y:r.size(y,r.near(y)))({i for i in a if r.d[i]['name']!=f}));full-={b};dr.append(b)
print('case\ttoday bytes\tnames read as names: bytes\tafter dropping: bytes\tdropped\tchanged functions shown\twhat those call shown')
for c,d,t in cases(True):
    r=R(d+'/work');q,sc=load(d);sp=quoted(sc);sd=r.seeds(sp)
    if not sd: print(c,'read word by word','-','-','-','-','-',sep='\t');continue
    ex=exact(r,sp);a,z,dr=dropn(r,ex);k=cov(r,a|r.near(a),c)
    print(c,r.size(sd,r.near(sd)),r.size(ex,r.near(ex)),z,', '.join(dr) or '-','%d of %d'%k[:2],'%d of %d'%k[2:],sep='\t')
