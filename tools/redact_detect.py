# OCR a screen recording at a few frames per second (re-reading only when the screen changes) and save every text box.
import sys, json, re, subprocess, numpy as np
from rapidocr_onnxruntime import RapidOCR
src, out, fps = sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 3
SC = 0.7
w, h = map(int, subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', src],
                               capture_output=True, text=True).stdout.strip().split(','))
sw, sh = int(w * SC) // 2 * 2, int(h * SC) // 2 * 2
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-vf', f'fps={fps},scale={sw}:{sh}', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
ocr = RapidOCR(); res = []; i = 0; prev = None; last = []; n_ocr = 0
while True:
    buf = p.stdout.read(sw * sh * 3)
    if len(buf) < sw * sh * 3: break
    img = np.frombuffer(buf, np.uint8).reshape(sh, sw, 3)
    small = img[::6, ::6].astype(np.int16)
    if prev is not None and (np.abs(small - prev).max(axis=2) > 25).sum() < 6:
        res.append([round(i / fps, 3), last]); i += 1; continue
    prev = small; n_ocr += 1
    r, _ = ocr(img); r = r or []
    items = [([min(q[0] for q in b) / SC, min(q[1] for q in b) / SC, max(q[0] for q in b) / SC, max(q[1] for q in b) / SC], t) for b, t, _ in r]
    last = [[round(v) for v in b[0]] + [b[1]] for b in items]
    res.append([round(i / fps, 3), last])
    i += 1
    if i % 30 == 0: print(src, i, flush=True)
json.dump({'w': w, 'h': h, 'fps': fps, 'frames': res}, open(out, 'w'), ensure_ascii=False)
print('done', src, i, 'ocr', n_ocr, len(res))
