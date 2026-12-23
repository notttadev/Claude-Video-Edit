# Writes a 3D colour table that turns iPhone HDR (HLG / BT.2020) into normal BT.709 colour. usage: hlg_lut.py out.cube
import sys, numpy as np
N = 33; g = np.linspace(0, 1, N); b, gr, r = np.meshgrid(g, g, g, indexing='ij'); e = np.stack([r, gr, b], -1).reshape(-1, 3)
a, bb, c = 0.17883277, 0.28466892, 0.55991073
lin = np.where(e <= .5, e**2/3, (np.exp((e-c)/a)+bb)/12)                      # HLG signal -> scene light
Y = lin @ [.2627, .6780, .0593]; lin = lin*np.maximum(Y, 1e-6)[:, None]**.2*1000/203*(float(sys.argv[2]) if len(sys.argv) > 2 else .35)   # display light, exposure set so skin keeps its real depth
M = np.array([[1.6605,-.5876,-.0728],[-.1246,1.1329,-.0083],[-.0182,-.1006,1.1187]]); lin = np.maximum(lin @ M.T, 0)
m = lin.max(1); k, pk = .6, 1000/203*(float(sys.argv[2]) if len(sys.argv) > 2 else .35); x = np.maximum((m-k)/(1-k), 0); xp = (pk-k)/(1-k)
t = np.where(m > k, k+(1-k)*x*(1+x/xp**2)/(1+x), m)                           # soft highlight roll-off, hue kept
lin = np.clip(lin*(t/np.maximum(m, 1e-6))[:, None], 0, 1)
Y = lin @ [.2126, .7152, .0722]; lin = Y[:, None]+(lin-Y[:, None])*.8                  # ease saturation
o = np.clip(lin, 0, 1)**(1/2.2)
with open(sys.argv[1], 'w') as f:
    f.write(f'LUT_3D_SIZE {N}\n'); f.writelines('%.5f %.5f %.5f\n' % tuple(v) for v in o)
