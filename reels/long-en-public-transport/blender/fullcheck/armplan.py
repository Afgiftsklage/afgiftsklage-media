# armplan.py OUTDIR shot [shot ...]: works out the turns that keep arms out of legs, bodies and heads (arms_en.py) for whole shots
# and writes OUTDIR/<shot>.json. Several can run together. Then: armplan.py --merge OUTDIR puts them into arms_en.json.
import sys,os,json,glob,time
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B=os.path.abspath(HERE+'/../../..')+'/'; HZ=15; DEEP=0.012
if sys.argv[1]=='--merge':
    f=HERE+'/arms_en.json'; T=json.load(open(f)) if os.path.exists(f) else {}
    for n in sorted(glob.glob(sys.argv[2]+'/*.json')):
        r=json.load(open(n)); s=os.path.basename(n)[:-5]
        if r['arms']: T[s]=r
        else: T.pop(s,None)
    open(f,'w').write('{\n'+',\n'.join('"%s": %s'%(k,json.dumps(T[k],separators=(',',':'))) for k in sorted(T))+'\n}\n'); print(len(T),'shots',os.path.getsize(f)//1024,'KB'); sys.exit()
OUT=sys.argv[1]; IDS=sys.argv[2:]; os.makedirs(OUT,exist_ok=True)
os.environ.update(EN_ARMS='0',CAMLOG='/dev/null'); os.environ.setdefault('AFK_HUMANS','/tmp/hum/humans.blend')
sys.argv=['shots.py','--','still','25','8','c_five@1','look=1']
sys.path[:0]=[HERE,B+'pipeline3d/longform',B+'pipeline3d/blender',B+'pipeline3d/humans']
import lkit; cap={}
lkit.run_long=lambda b,p,r,w: cap.update(build=b,pose=p,renders=r)
g={'__file__':HERE+'/shots.py','__name__':'shots'}; exec(compile(open(HERE+'/shots.py').read(),HERE+'/shots.py','exec'),g)
import bpy,hum_en,clear,numpy as np
cap['build'](list(cap['renders']),False); lkit.preload(); sc=bpy.context.scene; print('READY',flush=True)
S={s['id']:s for s in g['TLJ']['shots']}
for sid in IDS:
    t0=time.time(); a,b=S[sid]['start'],S[sid]['end']; n=int(np.ceil((b-a)*HZ))+1; rec={}; lkit.CUR['id']=sid
    for k in range(-1,n):                       # the first moment twice: whoever comes from the parking spot settles
        x=min(a+max(k,0)/HZ,b-1/30)*30; sc.frame_set(int(x),subframe=x-int(x)); g['_pose'](sc); bpy.context.view_layer.update()
        if k<0: continue
        for P in hum_en.HUM:
            here=P['root'].scale.x>=0.05 and P['root'].matrix_world.translation.z>-40 and not P['root'].hide_render
            rec.setdefault(P['arm'].name,[P,{}])[1][k]=clear._read(P,clear._profile(P)[0]) if here else None
    print(sid,'posed %.0fs'%(time.time()-t0),flush=True); arms={}
    for name,(P,r) in rec.items():
        ks=[k for k in range(n) if r[k] is not None]
        if len(ks)<2: continue
        near=lambda k: r[min(ks,key=lambda q:abs(q-k))]            # away (parked): as at the nearest moment that they are here
        R=[near(k) for k in range(n)]; pr=clear._profile(P)
        for s in 'lr':
            d0=clear.depth(R,s,*pr,np.zeros((n,5)))[ks]
            if d0.max()<DEEP: continue
            c=clear.solve(R,s,*pr)
            if c is None: continue
            d1=clear.depth(R,s,*pr,c)[ks]; arms[name+' '+s]=[[round(float(v),4) for v in q] for q in c]
            print('ARM',sid,name,s,'inside %.0f -> %.0f mm'%(d0.max()*1000,d1.max()*1000),'at %.1f'%(a+ks[int(np.argmax(d1))]/HZ),'turn max %.2f'%np.abs(c).max(),'step max %.3f'%np.abs(np.diff(c,axis=0)).max(),'pin %.1f'%max(m[s][4] for m in R),flush=True)
    json.dump({'t0':a,'hz':HZ,'arms':arms},open('%s/%s.json'%(OUT,sid),'w')); print('SHOT',sid,len(arms),'arms %.0fs'%(time.time()-t0),flush=True)
