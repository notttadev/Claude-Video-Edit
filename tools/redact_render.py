# Write a redacted copy of a screen recording: private text (see redact_rules) pixelated + blurred, 30 fps, full size.
import sys, json, bisect, subprocess, numpy as np, os
sys.path.insert(0, os.path.dirname(__file__))
import cv2
from redact_rules import boxes
src, det, dst = sys.argv[1:4]
D = json.load(open(det)); W, H = D['w'], D['h']; FPS = 30; HOLD = 0.45; PAD = 14
# Areas the text scanner can't read reliably (small, tilted or dense text), blurred by hand: (start s, end s, x0, y0, x1, y1)
MANUAL = {'raw_08': [(170.0, 187.5, 0, 230, 1320, 2740)]}   # Messages inbox, Orange Money SMS thread (balances, IDs) and app switcher
man = MANUAL.get(os.path.basename(det).rsplit('.', 1)[0], [])
times = [f[0] for f in D['frames']]; prv = [boxes(f[1]) for f in D['frames']]
def active(t):
    a, b = bisect.bisect_left(times, t - HOLD), bisect.bisect_right(times, t + HOLD)
    return [bx for k in range(a, b) for bx in prv[k]] + [[x0, y0, x1, y1, 'manual'] for t0, t1, x0, y0, x1, y1 in man if t0 <= t <= t1]
rd = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-vf', f'fps={FPS}', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                       '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', dst], stdin=subprocess.PIPE)
n = 0; hits = 0
while True:
    buf = rd.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    img = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy()
    for x0, y0, x1, y1, _ in active(n / FPS):
        x0, y0 = max(int(x0) - PAD, 0), max(int(y0) - PAD, 0); x1, y1 = min(int(x1) + PAD, W), min(int(y1) + PAD, H)
        if x1 - x0 < 4 or y1 - y0 < 4: continue
        roi = img[y0:y1, x0:x1]
        small = cv2.resize(roi, (max((x1 - x0) // 18, 1), max((y1 - y0) // 18, 1)), interpolation=cv2.INTER_AREA)
        img[y0:y1, x0:x1] = cv2.GaussianBlur(cv2.resize(small, (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR), (0, 0), 6)
        hits += 1
    wr.stdin.write(img.tobytes()); n += 1
wr.stdin.close(); wr.wait(); print('done', dst, n, 'frames', hits, 'blurs')
