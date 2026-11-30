import subprocess, numpy as np, sys
W,H=54,96
f=sys.argv[1]
raw=subprocess.run(['ffmpeg','-v','error','-i',f,'-vf',f'scale={W}:{H}','-f','rawvideo','-pix_fmt','gray','-'],capture_output=True).stdout
c=np.frombuffer(raw,np.uint8).reshape(-1,H,W).astype(float)
raw=subprocess.run(['ffmpeg','-v','error','-framerate','30','-i','public/plates/f%04d.jpg','-vf',f'scale={W}:{H}','-f','rawvideo','-pix_fmt','gray','-'],capture_output=True).stdout
p=np.frombuffer(raw,np.uint8).reshape(-1,H,W).astype(float)
print(c.shape)
def corr(a,b):
    a=a.ravel()-a.mean(); b=b.ravel()-b.mean(); return (a*b).sum()/(np.sqrt((a*a).sum()*(b*b).sum())+1e-9)
bad=[]
for i in range(len(c)):
    pov = 342<=i<=409   # s06, the phone POV (zoomed 1.18 in the composite)
    if pov:
        # composite is the plate zoomed 1.18 around (540,1500): compare the centre-cropped plate
        import math
        # sample plate at zoomed coords
        ys=np.clip(((np.arange(H)+0.5)/H*1920-1500)/1.18+1500,0,1919)/1920*H-0.5
        xs=np.clip(((np.arange(W)+0.5)/W*1080-540)/1.18+540,0,1079)/1080*W-0.5
        z=p[i][np.clip(np.round(ys).astype(int),0,H-1)][:,np.clip(np.round(xs).astype(int),0,W-1)]
        # ignore the phone UI area (middle), use the outer border only
        m=np.ones((H,W),bool); m[20:80,12:42]=False
        r=corr(c[i][m],z[m])
    else:
        r=corr(c[i],p[i])
    if r<0.3: bad.append((i,round(float(r),2)))
print('bad',len(bad),bad[:50])
