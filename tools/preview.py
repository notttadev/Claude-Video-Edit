import json, sys, subprocess, statistics as st, os
sys.path.insert(0, os.path.dirname(__file__))
from scenes import S, CAM_START, SCR_START, CAM_EXT, SCR_EXT
RAW, OUT, FACES = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3]))
TX = sys.argv[4]
def speech(cam, a, b, pad=0.15, gap=0.25):
    segs = json.load(open(f'{TX}/tx_raw_{cam}.MOV.json'))
    out = []
    for x, y, _ in segs:
        x, y = max(x - pad, a), min(y + pad, b)
        if y - x < 0.2: continue
        if out and x - out[-1][1] < gap: out[-1][1] = y
        else: out.append([x, y])
    return [[round(x - a, 2), round(y - a, 2)] for x, y in out] or [[0, b - a]]

os.makedirs(OUT + '/v', exist_ok=True)
H, W = 2800, 1576
def crop(cam, a, b):
    f = [r for r in FACES['r' + cam] if a <= r[0] <= b] or FACES['r' + cam]
    cx, cy, fh = (st.median(r[k] for r in f) for k in (1, 2, 3))
    h = int(min(max(fh / 0.26, 1900), 3300)) // 16 * 16; w = h * 9 // 16
    x = int(min(max(cx - w / 2, 0), 2160 - w)); y = int(min(max(cy - 0.36 * h, 0), 3840 - h))
    return f'crop={w}:{h}:{x}:{y}'
def run(cmd): subprocess.run(cmd, check=True, stderr=subprocess.DEVNULL)
meta = []
for i, s in enumerate(S, 1):
    keep = speech(s['cam'], s['a'], s['b'])
    sel = '+'.join(f'between(t,{x},{y})' for x, y in keep)
    d = round(sum(y - x for x, y in keep), 2)
    raw_d = round(s['b'] - s['a'], 2)
    cv = f'v/s{i:02d}_cam.mp4'
    run(['ffmpeg', '-y', '-ss', str(s['a']), '-t', str(raw_d), '-i', f"{RAW}/raw_{s['cam']}.{CAM_EXT[s['cam']]}",
         '-vf', crop(s['cam'], s['a'], s['b']) + f",scale=360:640,fps=30,select='{sel}',setpts=N/FRAME_RATE/TB", '-af', f"aselect='{sel}',asetpts=N/SR/TB", '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '30',
         '-c:a', 'aac', '-b:a', '64k', '-ac', '1', '-movflags', '+faststart', f'{OUT}/{cv}'])
    m = dict(s, i=i, d=d, raw_d=raw_d, cv=cv)
    src = None
    if s['k'] == 'screen' or s.get('pip') == 'sync':
        wall = CAM_START[s['cam']] + s['a']
        cands = [(k, wall - v) for k, v in SCR_START.items() if 0 <= wall - v]
        k, t = min(cands, key=lambda c: c[1]); src = (k, t)
    elif isinstance(s.get('pip'), tuple): src = s['pip']
    if src:
        sv = f'v/s{i:02d}_scr.mp4'
        run(['ffmpeg', '-y', '-ss', str(src[1]), '-t', str(raw_d), '-i', f"{RAW}/raw_{src[0]}.{SCR_EXT[src[0]]}",
             '-vf', f"scale=300:-2,fps=30,tpad=stop_mode=clone:stop_duration=30,select='{sel}',setpts=N/FRAME_RATE/TB", '-t', str(d), '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '30',
             '-movflags', '+faststart', f'{OUT}/{sv}'])
        m['sv'] = sv; m['ssrc'] = f'raw_{src[0]} {src[1]:.1f}s'
    m.pop('pip', None)
    meta.append(m); print(i, d, m.get('ssrc', ''), flush=True)
open(f'{OUT}/scenes.js', 'w').write('window.SCENES=' + json.dumps(meta, ensure_ascii=False) + ';')
print('total', round(sum(m['d'] for m in meta), 1))
