import os,subprocess,glob
from port import *
def changed(d,tree):
    r=R(d+'/sel1/work'); out=set()
    for x in range(r.n):
        f=r.d[x]['file']; 
        p=os.path.join(tree,f)
        body=open(p,'rb').read() if os.path.exists(p) else b''
        if r.text(x) not in body: out.add((f,r.d[x]['name']))
    return out
if __name__=='__main__':
    T={}
    for O in ['r14-out','r15-out']:
        for l in open(f'{S}/{O}/results.tsv').read().split('\n')[1:]:
            print(O,l)
        for d in sorted(glob.glob(f'{S}/{O}/*/')):
            d=d.rstrip('/')
            for t in('hand-tree','judge-tree'):
                if os.path.isdir(d+'/'+t) and os.path.isdir(d+'/sel1/work'):
                    print(O,os.path.basename(d),t,sorted(changed(d,d+'/'+t)))
