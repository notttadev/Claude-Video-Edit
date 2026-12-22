# Storyboard v3 previews: silent, ~80 s, idle screen time squeezed, gold palette (layout is in HTML).
import json, subprocess, sys, os, statistics as st
RAW, OUT, FACES, AN = sys.argv[1:5]
RED = os.path.join(os.path.dirname(RAW), 'redacted')   # screen recordings with private details blurred
os.makedirs(f'{OUT}/v', exist_ok=True)
EXT = {'02': 'mp4', '03': 'MP4', '04': 'mp4', '08': 'MP4', '09': 'MOV', '10': 'MOV', '11': 'MOV', '12': 'MOV', '13': 'MOV'}
F = json.load(open(FACES))
S = [
 dict(act='hook', k='cam', cam=('12', 9.6, 4.0), lbl='Dangote shares → Leones', pop='s_receipt', title='Show the result first',
      note='Chest-up shot, Orange Money receipt pops in at the right with a gold ring on “255 Le”.'),
 dict(act='hook', k='card', card='road', cam=('12', 2.0, 3.5), title='The 3-step route',
      note='Three steps pop in one by one.'),
 dict(act='s1', k='card', card='step', n=1, h='Sell your shares', sub='on NectarFi', cam=('12', 29.5, 1.5), title='Step 1 card', note=''),
 dict(act='s1', k='screen', scr=('04', 5.0, 54.5), target=12, cam=('12', 31.0), pill='Sell 29.5 DANGREF → $10.07',
      title='Sell the Dangote shares', note='Portfolio → Dangote Refinery → Sell all → Successful $10.07. Taps at normal pace, loading squeezed out.'),
 dict(act='s1', k='hold', scr=('04', 53.5), dur=1.6, cam=('10', 1.0), pill='$10.07 in digital dollars', title='Hold on the result', note='Freeze frame with a gold sparkle pop.'),
 dict(act='s2', k='card', card='step', n=2, h='Send USDT to Binance', sub='on the Solana network', cam=('09', 3.0, 1.5), title='Step 2 card', note=''),
 dict(act='s2', k='screen', scr=('03', 3.5, 52.0), target=10, cam=('09', 6.0), pill='Binance: deposit USDT on Solana',
      title='Get your Binance address', note='Pick USDT, pick Solana (warning pop: same network on both apps), copy address. Address blurred.'),
 dict(act='s2', k='screen', scr=('02', 0.0, 46.0), target=11, cam=('11', 1.0), pill='NectarFi: send $10 to Binance',
      title='Send it from NectarFi', note='Crypto transfer → paste address → $10 → press & hold. Pop: “$1 fee”.'),
 dict(act='s3', k='card', card='step', n=3, h='Sell for Leones', sub='peer-to-peer on Binance', cam=('13', 9.0, 1.5), title='Step 3 card', note=''),
 dict(act='s3', k='screen', scr=('08', 15.0, 108.0), target=14, cam=('13', 30.0), pill='P2P: sell 10 USDT for Le 254',
      title='Pick a buyer, get Leones', note='Rates (about Le 25.6 per dollar) → sell 10 USDT → Orange Money. Your number blurred.'),
 dict(act='s3', k='wait', scr=('08', 108.0, 150.0), dur=2.0, cam=('13', 110.0), pill='Waiting for the buyer…',
      title='The wait, in 2 seconds', note='40 s of waiting at 20× speed, with a ticking timer pop.'),
 dict(act='s3', k='screen', scr=('08', 150.0, 200.0), target=9, cam=('13', 160.0), pill='Check Orange Money, then release',
      title='Confirm and release', note='Gold warning pop: “Never release until the money is in your account”. Ends on the receipt.'),
 dict(act='end', k='card', card='recap', cam=('13', 219.0, 4.0), title='The full journey', note='Recap lines pop in. No call to action.'),
 dict(act='end', k='cam', cam=('13', 223.5, 2.5), lbl='Shares → Leones in minutes', title='Last look', note='Slow push-in to end.'),
]
def run(c): subprocess.run(c, check=True, stderr=subprocess.DEVNULL)
def crop(cam, a, b):
    f = [r for r in F['r' + cam] if a <= r[0] <= b] or F['r' + cam]
    cx, cy, fh = (st.median(r[k] for r in f) for k in (1, 2, 3))
    h = int(min(max(fh / 0.26, 1900), 3300)) // 16 * 16; w = h * 9 // 16
    return f'crop={w}:{h}:{int(min(max(cx-w/2,0),2160-w))}:{int(min(max(cy-0.36*h,0),3840-h))}'
def plan(clip, a, b, target, gap_out=0.25):
    d = json.load(open(f'{AN}/mo_{clip}.{EXT[clip]}.json')); act = []
    for i, x in enumerate(d):
        t = i / 5
        if a <= t <= b and x > 0.6:
            s, e = max(a, t - 0.35), min(b, t + 0.55)
            if act and s - act[-1][1] < 0.6: act[-1][1] = e
            else: act.append([s, e])
    segs, prev = [], a
    for s, e in act:
        if s > prev: segs.append([prev, s, 'gap'])
        segs.append([s, e, 'act']); prev = e
    if prev < b: segs.append([prev, b, 'gap'])
    ng = sum(1 for x in segs if x[2] == 'gap'); at = sum(e - s for s, e, k in segs if k == 'act')
    sp = max(1.5, at / max(target - ng * gap_out, 1))
    out = [(s, e, sp if k == 'act' else max((e - s) / gap_out, 1)) for s, e, k in segs]
    return out, sum((e - s) / v for s, e, v in out), sp
def remap(src, segs, dst):
    a0, b0 = segs[0][0], segs[-1][1]; tmp = dst + '.tmp.mp4'
    run(['ffmpeg', '-y', '-ss', str(a0), '-t', str(b0 - a0), '-i', src, '-vf', 'scale=300:-2', '-an', '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '20', tmp])
    src = tmp; segs = [(s - a0, e - a0, v) for s, e, v in segs]
    fc = ''.join(f'[0:v]trim={s}:{e},setpts=(PTS-STARTPTS)/{v}[p{i}];' for i, (s, e, v) in enumerate(segs))
    fc += ''.join(f'[p{i}]' for i in range(len(segs))) + f'concat=n={len(segs)}:v=1:a=0,fps=30[o]'
    run(['ffmpeg', '-y', '-i', src, '-filter_complex', fc, '-map', '[o]', '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '30', '-movflags', '+faststart', dst]); os.remove(tmp)
def camclip(cam, a, d, dst, w=360):
    run(['ffmpeg', '-y', '-ss', str(a), '-t', str(d), '-i', f'{RAW}/raw_{cam}.MOV', '-vf', crop(cam, a, a + d) + f',scale={w}:{w*16//9},fps=30',
         '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '30', '-movflags', '+faststart', dst])
meta, T = [], 0
for i, s in enumerate(S, 1):
    m = dict(s, i=i); src = None
    if s['k'] == 'screen':
        segs, d, sp = plan(s['scr'][0], s['scr'][1], s['scr'][2], s['target'])
        remap(f"{RED}/raw_{s['scr'][0]}.mp4", segs, f'{OUT}/v/s{i:02d}_scr.mp4')
        m['sv'] = f'v/s{i:02d}_scr.mp4'; m['speed'] = f'taps at {sp:.1f}×, {sum(1 for x in segs if x[2] > sp)} idle stretches squeezed'
        m['src_raw'] = sum(x[1] - x[0] for x in segs)
    elif s['k'] == 'wait':
        c, a, b = s['scr']; d = s['dur']
        remap(f'{RED}/raw_{c}.mp4', [(a, b, (b - a) / d)], f'{OUT}/v/s{i:02d}_scr.mp4'); m['sv'] = f'v/s{i:02d}_scr.mp4'
        m['speed'] = f'{(b-a)/d:.0f}× speed'; m['src_raw'] = b - a
    elif s['k'] == 'hold':
        c, a = s['scr']; d = s['dur']
        run(['ffmpeg', '-y', '-ss', str(a), '-i', f'{RED}/raw_{c}.mp4', '-frames:v', '1', '-vf', 'scale=300:-2', '-q:v', '4', f'{OUT}/v/s{i:02d}_still.jpg'])
        m['still'] = f'v/s{i:02d}_still.jpg'; m['src_raw'] = 0
    else:
        d = s['cam'][2]; m['src_raw'] = d
    cam = s['cam']; camclip(cam[0], cam[1], d, f'{OUT}/v/s{i:02d}_cam.mp4')
    m['cv'] = f'v/s{i:02d}_cam.mp4'; m['d'] = round(d, 2); m['t'] = round(T, 2); T += d
    if s.get('pop'): m['popimg'] = f'v/{s["pop"]}.jpg'
    for k in ('cam', 'scr'): m[k] = list(m[k]) if k in m else None
    meta.append(m); print(i, s['k'], round(d, 1), m.get('speed', ''), flush=True)
open(f'{OUT}/scenes.js', 'w').write('window.SCENES=' + json.dumps(meta, ensure_ascii=False) + ';')
print('total', round(T, 1))
