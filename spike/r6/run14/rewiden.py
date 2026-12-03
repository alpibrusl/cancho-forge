# R-18's four builds whose first attempt was item-not-shown: the same refusal again, from a stand-in reply (no model), with the builder before and after
import re,subprocess,os,json,sys
S='/Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch';C='/Users/alfonso/Workspace/alpibrusl/cancho-bin/cancho-d44389e2/bin/cancho'
print('case\tbuilder\tfirst selection\tfunctions sent back unseen\tsecond selection\tof them shown in the second bundle')
for c in ['r16-out3/tools-68','r16-out3/tools-69','r17-out1/tools-67','r17-out3/tools-69']:
    d=S+'/'+c; ev=S+'/r18-out/'+c.replace('/','_')+'/co/steps/chg-0001.fix/ev'
    ns=re.findall(r'item-not-shown\t(\S+)\t(\w+):',open(ev+'/build.log').read())
    D=json.load(open(ev+'/work/edges.json'))['declarations']
    reply=''
    for f in dict.fromkeys(f for f,_ in ns):
        reply+='=== FILE %s\n'%f
        for g,n in ns:
            if g==f:
                x=[x for x in D if x['file']==f and x['name']==n][0]; reply+=x['signature']+' {\n    // stand-in\n}\n'
    for name,b in [('before (ce300b8)',S+'/r18bin/tools/cancho-build'),('after',S+'/code-r13/build/cancho-build')]:
        w=S+'/r18/rw';subprocess.run(['rm','-rf',w]);os.makedirs(w+'/rc');open(w+'/rc/log','w');open(w+'/rc/reply.1','w').write(reply)
        r=subprocess.run([b,'--repo',d+'/checkout','--change',d+'/sel1/change.txt','--kind','bug','--checker',C,'--work',w+'/work','--agent','sh %s/code-r13/tests/repochange/agent.sh %s/rc %s/rc/log'%(S,w,w),'--provider','stand','--model','m1','--script-tests',d+'/sel1/script.tests','--attempts','2'],capture_output=True,text=True,env={**os.environ,'TMPDIR':S+'/tmp'})
        o=r.stdout+r.stderr; sel=re.findall(r'\[CHANGE_SELECTION\]\t([^\n]*)',o); got=re.findall(r'item-not-shown\t(\S+)\t(\w+):',o)
        b2=open(w+'/rc/bundle.2').read() if os.path.exists(w+'/rc/bundle.2') else ''
        shown=0
        for f,n in ns:
            x=[x for x in D if x['file']==f and x['name']==n][0]
            sec=b2.split('=== FILE %s\n'%f)[1].split('=== FILE ')[0] if '=== FILE %s\n'%f in b2 else ''
            i=sec.find(x['signature']); shown+= i>=0 and '// body not shown' not in sec[i+len(x['signature']):i+len(x['signature'])+40]
        print(c,name,sel[0].split('\t')[1],'%d (%s)'%(len(got),'same as R-18' if got==ns else 'DIFFERENT'),sel[1].replace('\t',' ') if len(sel)>1 else 'none',f'{shown} of {len(ns)}',sep='\t',flush=True)
