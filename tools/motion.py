# Per-0.2s activity score for a screen recording (mean abs pixel change), to find idle/loading stretches.
import sys, subprocess, numpy as np, json
f = sys.argv[1]; w, h = 59, 128
raw = subprocess.run(['ffmpeg','-v','error','-i',f,'-vf',f'fps=5,scale={w}:{h},format=gray','-f','rawvideo','-'],capture_output=True).stdout
a = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.int16)
d = np.abs(np.diff(a, axis=0)).mean(axis=(1, 2))
print(json.dumps([round(float(x), 2) for x in d]))
