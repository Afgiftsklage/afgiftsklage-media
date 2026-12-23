# report.py OUTDIR: reads what fullpass.py measured. Per shot: frames, errors, limb jumps (cm per frame squared, cuts left out),
# closest two people, bounce of walkers (cm); then the hand / joint / clothes faults from the worker logs (OUTDIR/w*.log)
import pickle,glob,sys,re,collections,numpy as np
from itertools import combinations
O=sys.argv[1]; S=collections.defaultdict(lambda:{'pos':{},'err':{},'cam':{}})
for fn in glob.glob(O+'/done/*.pkl'):
    sid=fn.split('/')[-1][:-4].rsplit('_',2)[0]; R=pickle.load(open(fn,'rb'))
    for k in ('pos','err','cam'): S[sid][k].update(R[k])
def cam(c):
    v=[]
    def w(x):
        if isinstance(x,(list,tuple)): [w(y) for y in x]
        elif isinstance(x,(int,float)): v.append(float(x))
    w(list(c.values()) if isinstance(c,dict) else c); return np.array(v)
def cut(C,f):
    for a in (f-2,f-1,f,f+1):
        if a in C and a+1 in C:
            p,q=cam(C[a]),cam(C[a+1])
            if len(p)==len(q) and np.abs(p-q)[1:].max()>CUT: return True
    return False
CUT=0.25
BN=('head','hand_l','hand_r','lowerarm_l','lowerarm_r','foot_l','foot_r','calf_l','calf_r','pelvis')
for sid in sorted(S,key=lambda s:min(S[s]['pos'] or [0])):
    D=S[sid]['pos']; out=[]; near={}
    for f in D:
        for a,b in combinations(sorted(D[f]),2):
            d=float(np.linalg.norm(D[f][a][9][:2]-D[f][b][9][:2]))
            if d<near.get((a,b),(9,))[0]: near[(a,b)]=(d,f/30)
        if all(f+k in D for k in(-2,-1,1,2)):
            for w in D[f]:
                if all(w in D[f+k] for k in(-2,-1,1,2)):
                    acc=np.linalg.norm(D[f+1][w]-2*D[f][w]+D[f-1][w],axis=1); jr=np.linalg.norm(D[f+2][w]-3*D[f+1][w]+3*D[f][w]-D[f-1][w],axis=1)
                    out+=[(round(float(x)*100,1),round(f/30,2),w,BN[i]) for i,(x,j) in enumerate(zip(acc,jr)) if x>(0.07 if 'foot' in BN[i] or 'calf' in BN[i] else 0.035) and j>0.05]
    bob=[]
    for w in {w for o in D.values() for w in o}:
        F=[f for f in sorted(D) if w in D[f]]
        if len(F)<20: continue
        p=np.array([D[f][w][9] for f in F]); v=np.linalg.norm(np.gradient(p[:,:2],axis=0),axis=1)*30; m=v>.8; z=p[:,2]
        r=[z[i:i+18].max()-z[i:i+18].min() for i in range(len(z)-18) if m[i:i+18].all()]
        if r: bob.append((w,round(100*float(np.median(r)),1)))
    C=S[sid]['cam']; loc=lambda f:np.array(__import__('json').loads(C[f]) if isinstance(C[f],str) else [x for x in C[f] if isinstance(x,(int,float))],float) if f in C else None
    out=[o for o in out if not cut(C,int(round(o[1]*30)))]
    out.sort(reverse=True); nr=sorted((round(v[0],2),round(v[1],1))+k for k,v in near.items())[:2]
    print(sid,len(D),'fr err',len(S[sid]['err']),'| jumps',len(out),out[:5],'| near',nr,'| bob',bob)
c=collections.Counter(); ex={}
for fn in glob.glob(O+'/w*.log'):
    for l in open(fn):
        k=l.split(' ')[0]
        if k in('HANDHIT','JOINTOVER','CLOTHES','LAYERPOKE','LIMIT') or 'HANDHIT' in l or 'JOINTOVER' in l or 'CLOTHES' in l: c[k]+=1; ex.setdefault(k,[]).append(l.strip()[:160])
print(dict(c)); [print(' ',x) for v in ex.values() for x in v[:6]]
