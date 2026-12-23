# Decide which OCR'd text on screen is private. Shared by the redaction preview and render.
import re
import os
# Names to always blur, one per line, kept out of git (media/ is ignored). Override with REDACT_NAMES=path.
_NF = os.environ.get('REDACT_NAMES', os.path.join(os.path.dirname(__file__), '..', 'media', 'redact', 'private_names.txt'))
NAMES = [l.strip().lower() for l in open(_NF)] if os.path.exists(_NF) else []
NAMES = [n for n in NAMES if n]
NAME_LABELS = {'fullname', "buyer'sname", 'buyersname', 'name', 'accountname', 'sellersname', "seller'sname"}
DATA_LABELS = {'accountnumber', 'phonenumber', 'reference', 'agentcode', 'hash', 'id', 'address', 'recipient',
               'senderaddress', 'ordernumber', 'orderno', 'transactionid'}
def norm(t): return re.sub(r'\s', '', t.lower())
def private(t):
    s = t.strip(); low = s.lower()
    if any(n in low for n in NAMES): return True
    if 'balance is' in low or 'new balance' in low: return True
    if low.startswith(('limit', 'available')): return False   # public ad limits and amounts
    flat = re.sub(r'\d[\d,]*\.\d+', '', s)                  # drop amounts like 0.000001 or 6,755.51
    flat = re.sub(r'[\s()+]', '', flat)                   # keep '-' so limits (100 - 636) and dates stay readable
    if re.search(r'\d{6,}', flat): return True             # phone numbers, IDs, references
    if re.search(r'[A-Za-z0-9]{4,}\.{2,3}[A-Za-z0-9]{3,}', s): return True   # shortened wallet address / hash
    if re.fullmatch(r'[A-Za-z0-9]{14,}', s) and re.search(r'\d', s) and re.search(r'[A-Z]', s) and re.search(r'[a-z]', s): return True   # full wallet address
    return False
def boxes(items):
    """items: [[x0,y0,x1,y1,text], ...] -> private boxes"""
    out = [b for b in items if private(b[4])]
    for x0, y0, x1, y1, t in items:
        k = norm(t)
        if k not in NAME_LABELS and k not in DATA_LABELS: continue
        for b in items:
            a0, b0, a1, b1, u = b
            if norm(u) in NAME_LABELS or norm(u) in DATA_LABELS: continue
            below = 0 < b0 - y1 < 120 and abs(a0 - x0) < 160
            right = abs((b0 + b1) / 2 - (y0 + y1) / 2) < 40 and a0 > x1
            if not (below or right): continue
            if k in NAME_LABELS or re.search(r'\d', u): out.append(b)
    return out

# Areas text recognition can't cover (QR codes, dissolves, dense SMS), blurred by hand: clip -> (start s, end s, x0, y0, x1, y1)
MANUAL = {
    '08': [(169.2, 187.6, 0, 180, 1320, 2868)],              # Messages inbox, SMS thread, app switcher
    '03': [(40.2, 60.0, 350, 690, 970, 1310),                # deposit QR code (holds the full wallet address)
           (40.2, 60.0, 40, 1465, 1040, 1640)],              # wallet address, also behind the "Copied" pop-up
}
class Redactor:
    """Blurs every private box on a full-size frame of a clip, using all available text scans."""
    HOLD, PAD = 0.45, 14
    def __init__(self, clip, scans):
        import json
        self.clip, self.scans = clip, []
        for s in scans:
            if os.path.exists(s):
                fr = json.load(open(s))['frames']
                self.scans.append(([f[0] for f in fr], [boxes(f[1]) for f in fr], [f[1] for f in fr]))
        self.moving = []                      # moments when a screen holding private text slides, opens or scrolls
        for T, B, I in self.scans:
            for k in range(len(T)-1):
                a, b = I[k], I[k+1]
                if a == b or not (B[k] or B[k+1]): continue
                a, b = [[x for x in v if x[1] > 180] for v in (a, b)]
                same = sum(any(abs(x[0]-y[0]) < 14 and abs(x[1]-y[1]) < 14 for y in b) for x in a)
                if same < .6*max(len(a), len(b)): self.moving.append((T[k]-.1, T[k+1]+.1))
    def at(self, t):
        import bisect
        if any(a <= t <= b for a, b in self.moving): return [[0, 180, 9999, 9999, 'moving']]
        out = [b for a in self.scans for k in range(bisect.bisect_left(a[0], t - self.HOLD), bisect.bisect_right(a[0], t + self.HOLD)) for b in a[1][k]]
        return out + [[*m[2:], 'manual'] for m in MANUAL.get(self.clip, []) if m[0] <= t <= m[1]]
    def text(self, t):
        import bisect
        a = self.scans[-1]; return a[2][max(bisect.bisect_right(a[0], t + 0.02) - 1, 0)]
    def blur(self, img, t):
        import cv2
        H, W = img.shape[:2]
        for x0, y0, x1, y1, _ in {tuple(b) for b in self.at(t)}:
            x0, y0, x1, y1 = max(x0-self.PAD, 0), max(y0-self.PAD, 0), min(x1+self.PAD, W), min(y1+self.PAD, H)
            if x1 - x0 < 4 or y1 - y0 < 4: continue
            sm = cv2.resize(img[y0:y1, x0:x1], (max((x1-x0)//34, 1), max((y1-y0)//34, 1)), interpolation=cv2.INTER_AREA)
            img[y0:y1, x0:x1] = cv2.resize(sm, (x1-x0, y1-y0), interpolation=cv2.INTER_CUBIC)
        return img
