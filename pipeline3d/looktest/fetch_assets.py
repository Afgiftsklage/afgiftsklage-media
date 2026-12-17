import json,urllib.request,os,sys
UA={'User-Agent':'afk-look-test/1.0'}
def op(u): return urllib.request.urlopen(urllib.request.Request(u,headers=UA))
def files(a): return json.load(op(f'https://api.polyhaven.com/files/{a}'))
def get(url,out):
    if not os.path.exists(out):
        d=op(url).read(); open(out,'wb').write(d)
    print(out, os.path.getsize(out))
def tex(t,res='2k'):
    f=files(t); os.makedirs(t,exist_ok=True)
    for key,name in [('Diffuse','diff'),('nor_gl','nor'),('Rough','rough'),('Displacement','disp'),('arm','arm')]:
        if key in f:
            fm=f[key][res]; ff=fm.get('jpg') or fm.get('png') or fm.get('exr')
            get(ff['url'], f'{t}/{name}.'+ff['url'].rsplit('.',1)[1])
def model(m,res='2k'):
    f=files(m); g=f['gltf'][res]['gltf']; os.makedirs(m,exist_ok=True)
    get(g['url'],f'{m}/{m}.gltf')
    for rel,v in g['include'].items():
        os.makedirs(os.path.dirname(f'{m}/{rel}') or m,exist_ok=True); get(v['url'],f'{m}/{rel}')
def hdri(h,res='4k'):
    f=files(h); get(f['hdri'][res]['hdr']['url'],f'{h}_{res}.hdr')
kind=sys.argv[1]
for a in sys.argv[2:]: {'tex':tex,'model':model,'hdri':hdri}[kind](a)
