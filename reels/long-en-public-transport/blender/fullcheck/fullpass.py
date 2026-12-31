# fullpass.py OUTDIR SHOT : a worker for one shot, loaded alone as the PC does (steady.json only fits that way). Claims its chunks (OUTDIR/todo/<sid>_<f0>_<f1>) and measures EVERY frame once: errors, camera row, joints positions,
# hand / joint / clothes faults (printed by hum_en's own checks to the log). Any number of workers may run together.
import sys,os,json,math,time,traceback,pickle,glob
OUT,SID=sys.argv[1:3]; HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B=os.path.abspath(HERE+'/../../..')+'/'
os.environ.update(HANDCHECK='1',JOINTCHECK='1',CAMLOG='/dev/null',EN_ACT_LOG='1',AFK_HUMANS='/tmp/hum/humans.blend')
sys.argv=['shots.py','--','still','25','8','c_five@1','look=1']
sys.path[:0]=[HERE,B+'pipeline3d/longform',B+'pipeline3d/blender',B+'pipeline3d/humans']
import lkit; cap={}
lkit.run_long=lambda b,p,r,w: cap.update(build=b,pose=p,renders=r)
g={'__file__':HERE+'/shots.py','__name__':'shots'}; exec(compile(open(HERE+'/shots.py').read(),HERE+'/shots.py','exec'),g)
import bpy,kit,hum_en,checks,numpy as np
from bpy_extras.object_utils import world_to_camera_view
THRU=int(os.environ.get('THRU','2'))      # every so many frames: do arms go through anything? (exact, on the clothes; 0 = off)
cap['build']([SID],False); lkit.preload(); sc=bpy.context.scene
BN=('head','hand_l','hand_r','lowerarm_l','lowerarm_r','foot_l','foot_r','calf_l','calf_r','pelvis')
print('READY',flush=True)
def through(sid,f):
    dg=bpy.context.evaluated_depsgraph_get(); Ps=[P for P in hum_en.HUM if P['root'].scale.x>=0.05 and P['root'].matrix_world.translation.z>-40 and not P['root'].hide_render]
    for P in Ps:
        r=P['arm'].evaluated_get(dg); v={}
        for s in 'lr':
            for b in ('hand_','lowerarm_'):
                q=world_to_camera_view(sc,sc.camera,(r.matrix_world@r.pose.bones[b+s].matrix).translation)
                if q.z>0.05 and -0.05<q.x<1.05 and -0.08<q.y<1.08: v[s]=960/(q.z*math.tan(sc.camera.data.angle_x/2)); break
        if not v: continue
        near=[Q for Q in Ps if Q is not P and (Q['root'].matrix_world.translation-P['root'].matrix_world.translation).length<1.3]
        for (s,w),mm in checks.arm_through(P,near,sides=tuple(v))['hits'].items():
            if mm>20: print('THROUGH %s@%.2f %s arm %s in %s %.0f mm, %.0f px'%(sid,f/30,P['arm'].name,s,w,mm,mm/1000*v[s]),flush=True)
def one(sid,f):
    lkit.CUR['id']=sid; sc.frame_set(f); n=len(kit.LOG.get('pose_err',{})); cap['pose'](sc); e=kit.LOG.get('pose_err',{})
    if len(e)>n: raise RuntimeError(e.pop(str(f),'pose_err'))
# SWAPS: an image or a thing that changes INSIDE the shutter shows two pictures in one frame (KF-22; the Danish video had 12 such frames)
SH=0.35
def sig():
    im={}
    for m in bpy.data.materials:
        if m.node_tree:
            for n in m.node_tree.nodes:
                if n.type=='TEX_IMAGE' and n.image: im[m.name+'/'+n.name]=n.image.name
    return im,{o.name for o in sc.objects if o.type in ('MESH','FONT','CURVE') and not o.hide_render and o.matrix_world.translation.z>-40}
def swaps(sid,f,a,b):
    """a, b: sig at f and f+1. Different and no cut: look at the end of the shutter of f"""
    if a==b: return
    one(sid,f)                      # as the renderer does: the whole frame first (shots.py keeps its screens to the end of the shutter)
    sc.frame_set(f,subframe=SH*0.96); cap['pose'](sc); bpy.context.view_layer.update(); c=sig()
    i=[k+': '+a[0].get(k,'-')+' > '+v for k,v in c[0].items() if a[0].get(k)!=v]; o=sorted(a[1]^c[1])
    if i or o: print('SWAP %s:%d (%.2f s) %s %s'%(sid,f,f/30,i[:4],o[:6]),flush=True)
while True:
    todo=sorted(glob.glob(OUT+'/todo/'+SID+'_[0-9]*'),key=os.path.getmtime)
    if not todo: break
    job=os.path.basename(todo[0])
    try: os.rename(todo[0],OUT+'/run/'+job)
    except OSError: continue
    sid,f0,f1=job.rsplit('_',2); f0,f1=int(f0),int(f1); t0=time.time(); R={'cam':{},'pos':{},'err':{}}
    print('CHUNK',job,flush=True); g['CAMLOG'].clear()
    try: one(sid,f0)
    except Exception: pass
    prev=None
    for f in range(f0,f1):
        g['CAMLOG'].clear()
        try:
            one(sid,f)
            for fc in lkit.FRAME_CHECKS: fc(sid,f/30)
            if THRU and (f-f0)%THRU==0: through(sid,f)
        except Exception: R['err'][f]=traceback.format_exc()[-600:]; continue
        if g['CAMLOG']: R['cam'][f]=g['CAMLOG'][-1]
        dg=bpy.context.evaluated_depsgraph_get(); o={}
        for P in hum_en.HUM:
            if P['root'].scale.x<0.05 or P['root'].matrix_world.translation.z<-40: continue
            r=P['arm'].evaluated_get(dg); o[P['arm'].name]=np.array([list((r.matrix_world@r.pose.bones[n].matrix).translation) for n in BN])
        R['pos'][f]=o; now=sig()
        if prev is not None and prev!=now: swaps(sid,f-1,prev,now); one(sid,f)
        prev=now
    pickle.dump(R,open(OUT+'/done/'+job+'.pkl','wb')); os.remove(OUT+'/run/'+job); print('CHUNKDONE',job,'%.1fs err %d'%(time.time()-t0,len(R['err'])),flush=True)
print('ALLDONE',flush=True)
