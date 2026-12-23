import json,sys,os,subprocess,time
L={ '_'.join(d['id'].split('-')[0:1]):d for d in map(json.loads,open('/tmp/cmu/metadata.jsonl'))}
for k in sys.argv[1:]:
    d=L.get(k)
    if not d: print('no',k); continue
    p=d['files']['skeleton']; out='/tmp/cmu/%s.glb'%k
    if os.path.exists(out) and os.path.getsize(out)>5000: continue
    r=subprocess.run(['curl','-sL','-m','60','-o',out,'-w','%{http_code}','https://huggingface.co/datasets/codepawl/cmu-mocap-glb/resolve/main/'+p],capture_output=True,text=True)
    print(k,r.stdout,os.path.getsize(out) if os.path.exists(out) else 0,d['description'][:60]); time.sleep(0.6)
