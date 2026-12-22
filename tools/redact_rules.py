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
