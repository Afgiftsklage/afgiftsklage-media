import json, math, numpy as np, sys
C = json.load(open(sys.argv[1]))['frames']; G = json.load(open(sys.argv[2]))
def roty(b):
    c, s = math.cos(b), math.sin(b); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def ang(a, b):
    a = a/np.linalg.norm(a); b = b/np.linalg.norm(b); return math.degrees(math.acos(max(-1,min(1,a@b))))
rows = {k: [] for k in ('bend','pitch','yaw','wl','wr','el','er','rl','rr','zl','zr','yl','yr')}
curl = {s: [] for s in 'lr'}
for c, g in zip(C, G):
    if 'bend' not in c: continue
    rows['bend'].append(math.degrees(c['bend'] - g['bend']))
    rows['pitch'].append(math.degrees(c['head'][0]) - math.degrees(g['head'][0])); rows['yaw'].append(math.degrees(c['head'][1] - g['head'][1]))
    Rb = roty(g['bend'])
    for s in 'lr':
        sh = np.array(g['shoulder_'+s]); el = np.array(g['elbow_'+s]); wr = np.array(g['wrist_'+s])
        L = np.linalg.norm(el-sh) + np.linalg.norm(wr-el)
        vw = Rb.T @ (wr - sh) / L; ve = Rb.T @ (el - sh) / L
        rows['w'+s].append(np.linalg.norm(np.array(c[s]['wrist']) - vw)*L*100)   # cm on this figure
        rows['e'+s].append(np.linalg.norm(np.array(c[s]['elbow']) - ve)*L*100)
        if c[s]['r3']:
            Rg = Rb.T @ np.array(g['hand_r3_'+s]); Rc = np.array(c[s]['r3'])
            rows['y'+s].append(ang(Rg[:,1], Rc[:,1])); rows['z'+s].append(ang(Rg[:,2], Rc[:,2]))
            curl[s].append([(c[s]['curl'][f][j], g['curl_'+s][f][j]) for f in ('index','middle','ring','pinky') for j in range(3)])
for k, v in rows.items():
    if v: v = np.array(v); print('%-5s mean %7.2f  |mean| %6.2f  max|%6.2f|' % (k, v.mean(), np.abs(v).mean(), np.abs(v).max()))
for s in 'lr':
    a = np.array(curl[s]);
    if len(a)==0: continue
    est = np.degrees(a[:,:,0]); gt = a[:,:,1]
    print(s, 'curl est-gt mean per joint', np.round((est-gt).mean(0),0)); print(s, 'corr', np.round([np.corrcoef(est[:,j], gt[:,j])[0,1] for j in range(12)],2))
print('--- wrist/elbow components (est vs gt, normalized) frames 0,12,24,36')
for i in (0, 12, 24, 36):
    c, g = C[i], G[i]; Rb = roty(g['bend'])
    for s in 'lr':
        sh = np.array(g['shoulder_'+s]); el = np.array(g['elbow_'+s]); wr = np.array(g['wrist_'+s]); L = np.linalg.norm(el-sh) + np.linalg.norm(wr-el)
        print(i, s, 'W est', np.round(c[s]['wrist'],2), 'gt', np.round(Rb.T @ (wr-sh)/L,2), ' E est', np.round(c[s]['elbow'],2), 'gt', np.round(Rb.T @ (el-sh)/L,2))
    print('   head est', np.round(np.degrees(c['head']),0), 'gt', np.round(np.degrees(g['head']),0), 'bend', round(math.degrees(c['bend']),1), round(math.degrees(g['bend']),1))
