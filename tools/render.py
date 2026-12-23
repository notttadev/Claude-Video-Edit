# Render the final 1080x1920 video. usage: render.py RAW FACES MOTION_DIR OUT_DIR scene-number
import sys, os, json, re, math, bisect, subprocess, statistics as st, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
from PIL import Image, ImageDraw, ImageFont
from redact_rules import Redactor
cv2.setNumThreads(1)
RAW, FACES, AN, OUT, WHICH = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3], sys.argv[4], int(sys.argv[5])
MED = os.path.dirname(RAW); W, H, FPS = 1080, 1920, 30
EXT = {'02': 'mp4', '03': 'MP4', '04': 'mp4', '08': 'MP4'}
GOLD, BEIGE, NIGHT, AMBER, INK = (205,129,24), (244,236,221), (18,18,18), (240,180,90), (23,20,15)
P = dict(k='screen')
S = [
 dict(k='cam', cam=('12', 9.6), d=4.0, lbl=['Dangote shares', 'to Leones'], receipt=True),
 dict(k='card', card='road', cam=('12', 2.0), d=3.5),
 dict(k='card', card='step', n=1, h='Sell your shares', sub='on NectarFi', cam=('12', 29.5), d=1.5),
 dict(k='screen', scr=('04', 5.0, 54.5), target=12, cam=('12', 31.0), pill='Sell 29.5 DANGREF',
      rings=[r'^Successful', r'^Sell DANGREF$', r'^29\.5 ?DANGREF', r'^DANGREF$'], call=[(9.5, 12, '$10.07', 'received')]),
 dict(k='screen', hold=53.5, scr=('04', 53.5, 53.5), d=1.6, cam=('10', 1.0), pill='Sold!', rings=[r'^\$10\.07'], call=[(0, 9, '$10.07', 'digital dollars')]),
 dict(k='card', card='step', n=2, h='Send USDT to Binance', sub='on the Solana network', cam=('09', 3.0), d=1.5),
 dict(k='screen', scr=('03', 3.5, 52.0), target=10, cam=('09', 6.0), pill='Binance: deposit USDT',
      rings=[r'^Copied', r'^SOL\b', r'^USDT$', r'^Add Funds'], call=[(5.2, 9.9, 'Solana', 'same network on both apps')]),
 dict(k='screen', scr=('02', 0.0, 46.0), target=11, cam=('11', 1.0), pill='NectarFi: send $10',
      rings=[r'^Press and hold', r'^Transferred', r'^Next$', r'^Continue$', r'^Crypto Transfer', r'^Send$'], call=[(6.5, 10.8, '$1 fee', 'pay $11, send $10')]),
 dict(k='card', card='step', n=3, h='Sell for Leones', sub='person to person, on Binance', cam=('13', 9.0), d=1.5),
 dict(k='screen', scr=('08', 15.0, 108.0), target=14, cam=('13', 30.0), pill='Binance P2P: sell 10 USDT',
      rings=[r'^254\.66', r'^Place Order', r'^P2P$'], call=[(9.2, 14, 'Le 254.66', 'to Orange Money')]),
 dict(k='screen', scr=('08', 108.0, 150.0), d=2.0, cam=('13', 110.0), pill='Waiting for the buyer', rings=[], timer=(108, 150)),
 dict(k='screen', scr=('08', 150.0, 200.0), target=9, cam=('13', 160.0), pill='Check Orange Money first',
      rings=[r'^255 ?Le', r'^Le ?254'], call=[(0.3, 9, 'Careful', 'release only when the money is in')]),
 dict(k='card', card='recap', cam=('13', 219.0), d=4.0),
 dict(k='cam', cam=('13', 223.5), d=2.5, lbl=['Shares to Leones', 'in minutes']),
]
def font(n, z): return ImageFont.truetype(f'{MED}/fonts/{n}.ttf', z)
XB, B, SB, SER = 'Poppins-ExtraBold', 'Poppins-Bold', 'Poppins-SemiBold', 'Caslon-Italic'
def fit(txt, name, z, maxw):
    while font(name, z).getlength(txt) > maxw: z -= 2
    return font(name, z)
def wrap(txt, f, maxw):
    out = ['']
    for w in txt.split():
        if f.getlength((out[-1] + ' ' + w).strip()) <= maxw: out[-1] = (out[-1] + ' ' + w).strip()
        else: out.append(w)
    return out
def sprite(w, h, pad=30): im = Image.new('RGBA', (int(w)+2*pad, int(h)+2*pad)); return im, ImageDraw.Draw(im), pad
def shadowed(im, r=12, a=80, dy=8):
    al = np.array(im)[..., 3]; sh = cv2.GaussianBlur(np.roll(al, dy, 0), (0, 0), r).astype(np.float32) * a / 255
    base = np.zeros((*al.shape, 4), np.uint8); base[..., 3] = sh; return Image.alpha_composite(Image.fromarray(base), im)
def pill(txt):
    f = fit(txt.upper(), XB, 42, 860); w = f.getlength(txt.upper()) + 76
    im, d, p = sprite(w, 88); d.rounded_rectangle((p, p, p+w, p+88), 44, NIGHT); d.text((p+w/2, p+45), txt.upper(), AMBER, f, 'mm'); return shadowed(im)
def callout(big, small, w=316):
    f1, f2 = fit(big, XB, 62, w-44), font(SB, 32); ls = wrap(small, f2, w-44); h = 118 + 40*len(ls)
    im, d, p = sprite(w, h); d.rounded_rectangle((p, p, p+w, p+h), 34, NIGHT); d.text((p+w/2, p+58), big, AMBER, f1, 'mm')
    for i, l in enumerate(ls): d.text((p+w/2, p+118+40*i), l, (244,236,221), f2, 'mm')
    return shadowed(im)
def label(lines):
    f = font(XB, 84); w = max(f.getlength(l.upper()) for l in lines)
    if w > 800: f = font(XB, int(84*800/w)); w = 800
    im, d, p = sprite(w, 96*len(lines)+30, 40)
    for i, l in enumerate(lines): d.text((p, p+96*i), l.upper(), (255,255,255), f)
    im = shadowed(im, 12, 210, 3); ImageDraw.Draw(im).rounded_rectangle((p, p+96*len(lines)+16, p+180, p+96*len(lines)+30), 7, GOLD); return im
def stepcard(n, h, sub):
    im, d, p = sprite(960, 620, 20); c = p+480
    d.text((c, 90), f'STEP {n}', GOLD, font(XB, 128), 'mm')
    for i in (1, 2, 3):
        x = c+(i-2)*104; on = i <= n
        d.ellipse((x-39, 200, x+39, 278), GOLD if on else None, GOLD, 7); d.text((x, 240), str(i), (255,255,255) if on else GOLD, font(B, 42), 'mm')
    d.text((c, 380), h.upper(), INK, fit(h.upper(), XB, 76, 940), 'mm'); d.text((c, 480), sub, (74,61,42), font(SER, 66), 'mm'); return im
def text(txt, name, z, col):
    f = font(name, z); im, d, p = sprite(f.getlength(txt), z*1.4, 20); d.text((p, p), txt, col, f); return im
def row(n, txt):
    im, d, p = sprite(900, 136); d.rounded_rectangle((p, p, p+900, p+136), 40, (255,255,255)); d.ellipse((p+30, p+26, p+114, p+110), GOLD)
    d.text((p+72, p+69), str(n), (255,255,255), font(XB, 44), 'mm'); d.text((p+144, p+69), txt, INK, fit(txt, B, 50, 725), 'lm'); return shadowed(im, 12, 45)
def arr(im): return np.array(im)
def rmask(w, h, r):
    m = Image.new('L', (w*2, h*2)); ImageDraw.Draw(m).rounded_rectangle((0, 0, w*2-1, h*2-1), r*2, 255); return np.array(m.resize((w, h), Image.LANCZOS))
def paste(dst, sp, cx, cy, sc=1.0, al=1.0):
    if al <= 0.01 or sc <= 0.05: return
    if abs(sc-1) > .002: sp = cv2.resize(sp, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA if sc < 1 else cv2.INTER_LINEAR)
    h, w = sp.shape[:2]; x, y = int(round(cx-w/2)), int(round(cy-h/2)); X0, Y0, X1, Y1 = max(x,0), max(y,0), min(x+w,W), min(y+h,H)
    if X1 <= X0 or Y1 <= Y0: return
    s = sp[Y0-y:Y1-y, X0-x:X1-x]; a = s[..., 3:].astype(np.float32)*al/255; d = dst[Y0:Y1, X0:X1]; d[:] = (d*(1-a)+s[..., :3]*a+.5).astype(np.uint8)
def pop(t, d=.36):
    if t <= 0: return 0, 0
    if t >= d: return 1, 1
    u = t/d-1; return 1+2.2*u**3+1.2*u**2, min(t/d*2.5, 1)
grid = np.full((H, W, 3), BEIGE, np.uint8)
for v in range(0, H, 65): grid[v:v+2] = (236,226,207)
for v in range(0, W, 65): grid[:, v:v+2] = (236,226,207)
def cam_frames(cam, a, d, w, h, tight=1.0):
    f = [r for r in FACES['r'+cam] if a-.5 <= r[0] <= a+d+.5] or FACES['r'+cam]
    cx, cy, fh = (st.median(r[k] for r in f) for k in (1, 2, 3)); ch = int(min(max(fh/(.27*tight), 1300), 3000)); cw = int(ch*w/h)
    if cw > 2160: cw, ch = 2160, int(2160*h/w)
    x, y = int(min(max(cx-cw/2, 0), 2160-cw)), int(min(max(cy-(.38 if tight == 1 else .46)*ch, 0), 3840-ch)); W2, H2 = int(w*1.08)//2*2, int(h*1.08)//2*2
    vf = f'fps={FPS},crop={cw//2*2}:{ch//2*2}:{x}:{y},scale={W2}:{H2}:flags=bicubic,scale=in_color_matrix=bt2020:in_range=tv:out_range=pc,format=gbrp10le,lut3d={MED}/hlg.cube:interp=trilinear,format=rgb24'
    p = subprocess.Popen(['ffmpeg','-v','error','-threads','2','-ss',str(a),'-t',str(d+.4),'-i',f'{RAW}/raw_{cam}.MOV','-an','-vf',vf,'-f','rawvideo','-'], stdout=subprocess.PIPE); last = None; n = 0
    while True:
        b = p.stdout.read(W2*H2*3)
        if len(b) == W2*H2*3: last = np.frombuffer(b, np.uint8).reshape(H2, W2, 3); n += 1
        elif n < d*FPS*.9: raise SystemExit(f'camera clip {cam} at {a}: only {n} frames')
        z = 1.08 - .07*min(n/(d*FPS), 1) if tight == 1 else 1.08; ww, hh = w*z, h*z
        yield cv2.warpAffine(last, np.float32([[W2/ww*w/W2, 0, -(W2-ww)/2/z], [0, 1/z, -(H2-hh)/2/z]]), (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
def plan(clip, a, b, target, gap=.25):
    d = json.load(open(f'{AN}/mo_{clip}.{EXT[clip]}.json')); act = []
    for i, x in enumerate(d):
        t = i/5
        if a <= t <= b and x > .6:
            s, e = max(a, t-.35), min(b, t+.55)
            if act and s-act[-1][1] < .6: act[-1][1] = e
            else: act.append([s, e])
    seg, prev = [], a
    for s, e in act:
        if s > prev: seg.append((prev, s, 0))
        seg.append((s, e, 1)); prev = e
    if prev < b: seg.append((prev, b, 0))
    sp = max(1.5, sum(e-s for s, e, k in seg if k)/max(target-gap*sum(1 for x in seg if not x[2]), 1)); out = []
    for s, e, k in seg: n = (e-s)/sp if k else min(gap, e-s); out.append((s, e, n))
    return out
def times(s):
    c, a, b = s['scr']
    if 'hold' in s: return [a]*int(s['d']*FPS)
    if 'd' in s: n = int(s['d']*FPS); return [a+(b-a)*i/n for i in range(n)]
    sg = plan(c, a, b, s['target']); tot = sum(x[2] for x in sg); out = []
    for i in range(int(round(tot*FPS))):
        t = i/FPS
        for x, e, n in sg:
            if t < n: out.append(x+(e-x)*t/n); break
            t -= n
        else: out.append(b)
    return out
def screen_frames(clip, ts, red, w, h):
    f = f'{RAW}/raw_{clip}.{EXT[clip]}'; SW, SH = map(int, subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','csv=p=0',f],capture_output=True,text=True).stdout.strip().strip(',').split(','))
    t0 = max(ts[0]-.02, 0); idx = [int(round((t-t0)*FPS)) for t in ts]; need = sorted(set(idx)); runs = []
    for i in need:
        if runs and i == runs[-1][1]+1: runs[-1][1] = i
        else: runs.append([i, i])
    ex = '+'.join(f'between(n,{a},{b})' for a, b in runs)
    p = subprocess.Popen(['ffmpeg','-v','error','-threads','2','-ss',str(t0),'-t',str(ts[-1]-t0+.3),'-i',f,'-an','-vf',f"fps={FPS},select='{ex}',format=rgb24",'-vsync','0','-f','rawvideo','-'], stdout=subprocess.PIPE); have, im = -1, None; k = 0
    for i in idx:
        while have < i and k < len(need):
            b = p.stdout.read(SW*SH*3)
            if len(b) < SW*SH*3:
                if i < idx[-1]-20: raise SystemExit(f'screen clip {clip}: ran out of frames')
                k = len(need); break
            have = need[k]; k += 1; im = cv2.resize(red.blur(np.frombuffer(b, np.uint8).reshape(SH, SW, 3).copy(), t0+have/FPS), (w, h), interpolation=cv2.INTER_AREA)
        yield im, SW/w
def boxed(img, border, r, col):
    h, w = img.shape[:2]; o = np.zeros((h+2*border, w+2*border, 4), np.uint8); o[..., :3] = col; o[..., 3] = rmask(w+2*border, h+2*border, r+border)
    m = rmask(w, h, r)[..., None].astype(np.float32)/255; c = o[border:border+h, border:border+w, :3]; c[:] = (c*(1-m)+img*m).astype(np.uint8); return o
def shadow(dst, x, y, w, h, r):
    m = np.zeros((h+160, w+160), np.uint8); m[80:80+h, 80:80+w] = rmask(w, h, r); m = cv2.GaussianBlur(m, (0, 0), 26); sp = np.zeros((*m.shape, 4), np.uint8); sp[..., 3] = (m*.34).astype(np.uint8); paste(dst, sp, x+w/2, y+h/2+14)
s = S[WHICH-1]; os.makedirs(OUT, exist_ok=True); red = lambda c: Redactor(c, [f'{MED}/redact/raw_{c}.json', f'{MED}/redact2/raw_{c}.json'])
def scene():
    if s['k'] == 'cam':
        c = cam_frames(*s['cam'], s['d'], W, H); lb = arr(label(s['lbl'])); rc = None
        if s.get('receipt'):
            im, _ = next(screen_frames('08', [165.5], red('08'), 1320, 2868)); im = cv2.resize(im[440:1580], (430, int(430*1140/1320)), interpolation=cv2.INTER_AREA)
            k = 430/1320; y = int((1235-440)*k); cv2.rectangle(im, (8, y-22), (422, y+22), GOLD, 5, cv2.LINE_AA); rc = boxed(im, 10, 26, (255,255,255)); rc = arr(shadowed(Image.fromarray(cv2.copyMakeBorder(rc, 40, 40, 40, 40, cv2.BORDER_CONSTANT)), 18, 110)); M = cv2.getRotationMatrix2D((rc.shape[1]/2, rc.shape[0]/2), -3, 1); rc = cv2.warpAffine(rc, M, rc.shape[1::-1], flags=cv2.INTER_LINEAR)
        for i in range(int(s['d']*FPS)):
            t = i/FPS; f = next(c).copy(); sc, al = pop(t-.15); paste(f, lb, 70+lb.shape[1]/2-40, 1380, .92+.08*sc, al)
            if rc is not None: sc, al = pop(t-.7); paste(f, rc, 745, 1085, sc, al)
            yield f
        return
    if s['k'] == 'card':
        cw, ch = 400, 520; c = cam_frames(*s['cam'], s['d'], cw, ch, 1.45); road = s['card'] != 'step'
        if road:
            rows = ['Sell shares on NectarFi', 'Send USDT to Binance', 'Sell P2P to Orange Money'] if s['card'] == 'road' else ['29.5 Dangote shares', '$10.07 in digital dollars', 'Le 254.66 in Orange Money']
            hd = arr(text('the whole route' if s['card'] == 'road' else 'what just happened', SER, 86, (74,61,42))); rs = [arr(row(i+1, r)) for i, r in enumerate(rows)]
        else: hd = arr(stepcard(s['n'], s['h'], s['sub']))
        for i in range(int(s['d']*FPS)):
            t = i/FPS; f = grid.copy()
            if road:
                paste(f, hd, 540, 330, *pop(t+.1))
                for j, r in enumerate(rs): paste(f, r, 540, 520+176*j, *pop(t-.3-.55*j))
            else: paste(f, hd, 540, 600, *pop(t+.12, .3))
            fy = 1060; shadow(f, 330, fy, 420, 540, 50) if t > .1 else None; paste(f, boxed(next(c), 10, 40, (255,255,255)), 540, fy+270, *pop(t+.15)); yield f
        return
    ts = times(s); clip = s['scr'][0]; R = red(clip); d = len(ts)/FPS; pw, ph = 640, 1390; px, py = 56, 262
    c = cam_frames(*s['cam'], d, 290, 380, 1.45); pl = arr(pill(s['pill'])); cl = [(a, b, arr(callout(x, y))) for a, b, x, y in s.get('call', [])]
    base = grid.copy(); shadow(base, px-14, py-14, pw+28, ph+28, 84); prev, t_on, dropped = None, 0, 0
    for i, (im, k) in enumerate(screen_frames(clip, ts, R, pw, ph)):
        t = i/FPS; f = base.copy(); paste(f, boxed(im, 14, 70, (17,17,17)), px+pw/2, py+ph/2); hit = None
        items = R.text(ts[i])
        for pat in s['rings']:
            m = [b for b in items if re.search(pat, b[4].strip(), re.I)]
            if m: hit = max(m, key=lambda b: b[1]) if 'Sell' in pat else m[0]; break
        key = hit and (hit[4], hit[1]//40)
        if key != prev: prev, t_on = key, t
        if hit and t-t_on > .06:
            q = min((t-t_on)/.25, 1); g = 14+20*(1-q); x0, y0, x1, y1 = [v/k for v in hit[:4]]
            p0, p1 = (max(int(px+x0-g), px+4), int(py+y0-g)), (min(int(px+x1+g), px+pw-4), int(py+y1+g)); o = f.copy(); ov = Image.fromarray(o); ImageDraw.Draw(ov).rounded_rectangle((*p0, *p1), 20, None, GOLD, 7); f = cv2.addWeighted(np.array(ov), q, f, 1-q, 0)
        paste(f, pl, 56+pl.shape[1]/2-30, 160, *pop(t+.05)); paste(f, boxed(next(c), 9, 40, (255,255,255)), 884, 262+190, *pop(t+.2))
        for a, b, sp in cl:
            if a <= t: paste(f, sp, 884, 790, *pop(t-a))
        if 'timer' in s:
            v = int(ts[i]-s['timer'][0]); paste(f, arr(callout(f'0:{v:02d}', 'fast-forward')), 884, 790, *pop(t+.1))
        yield f
o = f'{OUT}/s{WHICH:02d}.mp4'; n = 0
e = subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-threads','2','-preset','veryfast','-crf','18','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-video_track_timescale','15360',o], stdin=subprocess.PIPE)
for f in scene(): e.stdin.write(f.tobytes()); n += 1
e.stdin.close(); assert e.wait() == 0; print(WHICH, n, round(n/FPS, 2))
