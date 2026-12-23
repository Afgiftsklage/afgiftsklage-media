import sys,json,glob,math,os,time
# mkjobs.py OUTDIR all | ids...: makes the chunks for fullpass.py
out=sys.argv[1]; [os.makedirs(out+'/'+d,exist_ok=True) for d in ('todo','run','done')]; ids=sys.argv[2:]; step=60
S=json.load(open(glob.glob(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/**/timeline.json',recursive=True)[0]))['shots']
n=0
for i in (ids if ids!=['all'] else [s['id'] for s in S]):
    s=[x for x in S if x['id']==i][0]; a,b=int(round(s['start']*30)),int(round(s['end']*30))
    for f in range(a,b,step):
        p='%s/todo/%s_%d_%d'%(out,i,f,min(b,f+step))
        if not glob.glob(out+'/done/'+os.path.basename(p)+'.pkl'): open(p,'w').close(); n+=1; time.sleep(0.002)
print(n,'chunks')
