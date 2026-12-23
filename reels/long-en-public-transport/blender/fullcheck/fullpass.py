# fullpass.py OUTDIR  : a worker. Claims chunks (OUTDIR/todo/<sid>_<f0>_<f1>) and measures EVERY frame once: errors, camera row, joints positions,
# hand / joint / clothes faults (printed by hum_en's own checks to the log). Any number of workers may run together.
import sys,os,json,math,time,traceback,pickle,glob
OUT=sys.argv[1]; HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B=os.path.abspath(HERE+'/../../..')+'/'
os.environ.update(HANDCHECK='1',JOINTCHECK='1',CAMPLAN='0',CAMLOG='/dev/null',EN_ACT_LOG='1',AFK_HUMANS='/tmp/hum/humans.blend')
sys.argv=['shots.py','--','still','25','8','c_five@1','look=1']
sys.path[:0]=[HERE,B+'pipeline3d/longform',B+'pipeline3d/blender',B+'pipeline3d/humans']
import lkit; cap={}
lkit.run_long=lambda b,p,r,w: cap.update(build=b,pose=p,renders=r)
g={'__file__':HERE+'/shots.py','__name__':'shots'}; exec(compile(open(HERE+'/shots.py').read(),HERE+'/shots.py','exec'),g)
import bpy,kit,hum_en,numpy as np
cap['build'](list(cap['renders']),False); lkit.preload(); sc=bpy.context.scene
BN=('head','hand_l','hand_r','lowerarm_l','lowerarm_r','foot_l','foot_r','calf_l','calf_r','pelvis')
print('READY',flush=True)
def one(sid,f):
    lkit.CUR['id']=sid; sc.frame_set(f); g['_pose'](sc)
while True:
    todo=sorted(glob.glob(OUT+'/todo/*'),key=os.path.getmtime)
    if not todo: break
    job=os.path.basename(todo[0])
    try: os.rename(todo[0],OUT+'/run/'+job)
    except OSError: continue
    sid,f0,f1=job.rsplit('_',2); f0,f1=int(f0),int(f1); t0=time.time(); R={'cam':{},'pos':{},'err':{}}
    print('CHUNK',job,flush=True); g['CAMLOG'].clear()
    try: one(sid,f0)
    except Exception: pass
    for f in range(f0,f1):
        g['CAMLOG'].clear()
        try:
            one(sid,f)
            for fc in lkit.FRAME_CHECKS: fc(sid,f/30)
        except Exception: R['err'][f]=traceback.format_exc()[-600:]; continue
        if g['CAMLOG']: R['cam'][f]=g['CAMLOG'][-1]
        dg=bpy.context.evaluated_depsgraph_get(); o={}
        for P in hum_en.HUM:
            if P['root'].scale.x<0.05 or P['root'].matrix_world.translation.z<-40: continue
            r=P['arm'].evaluated_get(dg); o[P['arm'].name]=np.array([list((r.matrix_world@r.pose.bones[n].matrix).translation) for n in BN])
        R['pos'][f]=o
    pickle.dump(R,open(OUT+'/done/'+job+'.pkl','wb')); os.remove(OUT+'/run/'+job); print('CHUNKDONE',job,'%.1fs err %d'%(time.time()-t0,len(R['err'])),flush=True)
print('ALLDONE',flush=True)
