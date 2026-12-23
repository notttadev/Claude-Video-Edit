# Strict text scan in parallel chunks: re-reads a frame whenever even a small patch of the screen changes.
import sys, json, subprocess, time, numpy as np
from multiprocessing import Pool
RAW, OUT = sys.argv[1:3]
USED = {'04': ('mp4', 4, 56), '03': ('MP4', 3, 52.6), '02': ('mp4', 0, 46.2), '08': ('MP4', 14, 201)}
FPS, SC, CH = 5, 0.6, 6.0
def size(f):
    return map(int, subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','csv=p=0',f],capture_output=True,text=True).stdout.strip().strip(',').split(','))
def init():
    global ocr
    from rapidocr_onnxruntime import RapidOCR
    ocr = RapidOCR(intra_op_num_threads=1, inter_op_num_threads=1, use_cls=False)
def work(j):
    n, f, a, b, w, h = j
    sw, sh = int(w*SC)//2*2, int(h*SC)//2*2
    raw = subprocess.run(['ffmpeg','-v','error','-threads','1','-ss',str(a),'-t',str(b-a),'-i',f,'-vf',f'fps={FPS},scale={sw}:{sh}','-f','rawvideo','-pix_fmt','bgr24','-'],capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, sh, sw, 3); out, prev, last, k = [], None, [], 0
    for i, im in enumerate(fr):
        s = im[int(sh*.04)::5, ::5].astype(np.int16)
        if prev is None or (np.abs(s-prev).max(axis=2) > 25).sum() >= 6:
            prev = s; k += 1; r, _ = ocr(im)
            last = [[round(min(q[0] for q in x)/SC), round(min(q[1] for q in x)/SC), round(max(q[0] for q in x)/SC), round(max(q[1] for q in x)/SC), t] for x, t, _ in r or []]
        out.append([round(a+i/FPS, 3), last])
    return n, out, k
if __name__ == '__main__':
    t0 = time.time(); jobs = []; res = {}
    for n, (e, a, b) in USED.items():
        f = f'{RAW}/raw_{n}.{e}'; w, h = size(f); res[n] = dict(w=w, h=h, fps=FPS, frames=[])
        while a < b: jobs.append((n, f, a, min(a+CH, b), w, h)); a += CH
    with Pool(4, init) as p:
        for c, (n, o, k) in enumerate(p.imap_unordered(work, jobs), 1):
            res[n]['frames'] += o; print(c, len(jobs), n, k, round(time.time()-t0), flush=True)
    for n, d in res.items():
        d['frames'].sort(key=lambda x: x[0]); json.dump(d, open(f'{OUT}/raw_{n}.json', 'w'), ensure_ascii=False)
    print('ALLDONE')
