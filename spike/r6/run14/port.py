# oracle: selection.cho ported, checked against the binary's sizes
import json,re,os,glob,sys
S=os.environ['SCRATCH']  # holds the runs' output directories
IB=set(b'0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_')
def words(t): return set(re.findall(rb'[0-9A-Za-z_]+',t))
def has_word(t,w): return bool(re.search(rb'(?<![0-9A-Za-z_])'+re.escape(w)+rb'(?![0-9A-Za-z_])',t)) if w else False
def proper(r):
    ls=r.split(b'\n');k=-1
    for i,l in enumerate(ls):
        if l.rstrip(b'\r')==b'=== REQUEST ===':k=i
    return b'\n'.join(ls[k+1:])
def ind(l): return len(l)-len(l.lstrip(b' \t'))
def hm(l,p):
    m=re.compile(rb'#{1,6} +').match(l,p); return m.end() if m and l[p:p+7]!=b'#######' else p
def head(l): return hm(l,0)>0
def item(l): return bool(re.match(rb'[ \t]*([-*+]|\d+[.)]) ',l))
def fen(l): return l[ind(l):].startswith((b'```',b'~~~'))
def oos(l):
    p=hm(l,ind(l)); p+=2 if l[p:p+2] in(b'**',b'__') else 0
    m=re.compile(rb'out[ -]of[ -]scope',re.I).match(l,p)
    if not m:return False
    r=l[m.end():]; return not r or r[:2] in(b'**',b'__') or r[0] not in IB
def qc(l):
    p=hm(l,ind(l))
    if item(l[p:]):
        while p<len(l) and l[p]!=32:p+=1
        while p<len(l) and l[p]==32:p+=1
    p+=2 if l[p:p+2] in(b'**',b'__') else 0
    return bool(re.compile(rb'(today|before)(?![0-9A-Za-z_])',re.I).match(l,p))
def in_scope(r):
    out=[];st=0;blank=fence=quo=False;para=near=b'';starts=True
    ls=r.split(b'\n'); ls=ls[:-1] if r.endswith(b'\n') else ls
    for l in ls:
        bare=not l.strip()
        if not fence:
            if st==2 and head(l):st=0
            elif st==1 and (head(l) or blank and not bare and not item(l)):st=0
            if st==0 and oos(l): st=2 if head(l) else 1; blank=False
        blank = (True if bare else False) if st==1 else blank
        if not fence and fen(l) and (qc(para) or qc(near)):quo=True
        if fen(l):fence=not fence
        if st==0 and not quo:out.append(l)
        if not fence:quo=False
        if fen(l):para=l;starts=True
        elif fence:pass
        elif bare:starts=True
        elif starts:para=l;starts=False
        if not bare:near=l
    return b'\n'.join(out)+b'\n'
def quoted(r):
    o=[]
    for l in r.split(b'\n'):
        p=l.split(b'`'); o+=[p[i] for i in range(1,len(p)-1,2)]
    return o
class R:
    def __init__(s,work):
        s.d=json.load(open(work+'/edges.json'))['declarations']
        s.n=len(s.d); D=s.d
        for x in D:
            for k in('name','file','module','signature'): x['b'+k]=x[k].encode()
        ix={}
        for i,x in enumerate(D): ix.setdefault((x['module'],x['name']),[]).append(i)
        s.adj=[set() for _ in D]
        for i,x in enumerate(D):
            for r in x['refers']:
                for j in ix.get((r['module'],r['name']),[]): s.adj[i].add(j);s.adj[j].add(i)
        b=open(work+'/bundle.all','rb').read()
        parts=re.split(rb'(?m)^=== FILE ([^\n]*)\n',b); s.secs=list(zip(parts[1::2],parts[2::2]))
        s.byf={}
        for i,x in enumerate(D): s.byf.setdefault(x['bfile'],[]).append(i)
        s.src={}
        for p,body in s.secs:
            if p in s.byf: s.src[p]=body.splitlines(True)
    def text(s,i):
        x=s.d[i]; return b''.join(s.src.get(x['bfile'],[])[x['line']-1:x['end_line']])
    def seeds(s,spans):   # reading 1,2 by spans; None: word by word
        j=b'\n'.join(spans)+b'\n'; w=words(j)
        a={i for i,x in enumerate(s.d) if len(x['bname'])>=4 and x['bname'] in w}
        if a:return a
        return {i for i,x in enumerate(s.d) if has_word(j,x['bfile']) or x['file'].startswith('src/') and has_word(j,x['bfile'][4:])}
    def near(s,sd): return set().union(*[s.adj[i] for i in sd])-set(sd) if sd else set()
    def size(s,sd,nr,level=1):
        d=sd|nr; tot=0; wf={s.d[i]['bfile'] for i in d}; tw={b'tests/'+f[4:-4]+b'_test.cho' for f in wf if f.startswith(b'src/')}
        names={s.d[i]['bname'] for i in sd}
        for p,body in s.secs:
            tot+=9+len(p)+1
            if not p.endswith(b'.cho'): tot+=len(body)
            elif p in s.byf:
                if level and p not in wf:
                    tot+=len(b"// NOT SHOWN: only the signatures of the public declarations of this file are below.\n")
                    tot+=sum(len(s.d[i]['bsignature'])+1 for i in s.byf[p] if s.d[i]['pub'])
                else:
                    tot+=len(body)
                    for i in s.byf[p]:
                        x=s.d[i]
                        if i in d or x['kind']!='fn':continue
                        n=x['end_line']-x['line']+1
                        tot+=len(x['bsignature'])+len(" {\n    // body not shown: %d lines\n}\n"%n)-len(s.text(i))
            elif p.startswith(b'tests/') and (p in tw or names & words(body)): tot+=len(body)
            else:
                tot+=len(b"// NOT SHOWN: only the first line of each function of this file is below.\n")
                for l in body.split(b'\n'):
                    if l.startswith((b'edition ',b'module ',b'import ')) or re.match(rb'(pub )?fn [0-9A-Za-z_]',l): tot+=len(l)+1
        return tot
def cases(refused=True):
    for O in ['r14-out','r15-out','r16-out1','r16-out2','r16-out3','r17-out1','r17-out2','r17-out3']:
        for f in sorted(glob.glob(f'{S}/{O}/*/sel1/out')):
            t=open(f).read()
            if ('bundle-too-large' in t)==refused:
                yield O+'/'+f.split('/')[-3],os.path.dirname(f),t
def load(d):
    q=proper(open(d+'/change.txt','rb').read()); return q,in_scope(q)
if __name__=='__main__':
    ok=bad=0
    for ref in(True,False):
        for c,d,t in cases(ref):
            m=re.search(r'max-bundle \((\d+) bytes' if ref else r'\[CHANGE_SELECTION\]\t\d+\t(\d+)\t(\d)',t)
            if not m: m2=re.search(r'\((\d+)',t); print('?',c,t[:150]);continue
            try: r=R(d+'/work')
            except Exception as e: print('E',c,e);continue
            q,sc=load(d); sd=r.seeds(quoted(sc))
            if not sd: print('wbw',c);continue
            lev=1 if ref else int(m[2]); z=r.size(sd,r.near(sd),lev)
            if z==int(m[1]):ok+=1
            else: bad+=1;print('DIFF',c,m[1],z)
    print('same',ok,'different',bad)
